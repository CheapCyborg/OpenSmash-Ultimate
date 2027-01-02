"""What the two games found of each other (engine/rollback/hle_rb_core.c, FightFound: the resync, the hashes compared, a desync's report)
begins clean with each fight and is gone after it, but for a tie: the match's report reads it once the sudden death is waited for no more.
The structure, its beginning, its two ends and the real events are built alone. No game."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
import rb_code  # noqa: E402

CORE = (ROOT / 'engine/rollback/hle_rb_core.c').read_text(encoding='utf-8')
OVER = 'ON_EVENT(EV_FIGHT_OVER, 20, fight_over)\n'

# (in one piece: the builder's Windows half looks in no folder of the engine's)
EVENTS = (ROOT / 'engine/core/events.h').read_text(encoding='utf-8').replace('#pragma once\n', '') + re.sub(
    r'#include "core/[^\n]*\n', '', (ROOT / 'engine/core/events.c').read_text(encoding='utf-8'))

PROGRAM = r'''
#include <windows.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "@@ENGINE@@/rollback/hle_rb_net.h"
typedef unsigned char u8; typedef uint32_t u32; typedef uint64_t u64;
static int net_mode = 2, net_n = 3, net_local = 1, net_countdown;
static struct { long long fights; } S;
static u64 *net_final; static u32 *net_peer_check[RBN_PLAYERS];
@@EVENTS@@
@@TIE@@
@@PLAY@@
@@FOUND@@
static void in_say(int start) { if (start) FF.in_upper0[0] = 7; }
/* what a match's end does beside: the match's report, which reads the fight's numbers, and the rest */
static long long reported;
static void online_restore(void) { reported = FF.net_desyncs; }
static void dcd_pre_drop(const char *why) { (void)why; }
static void net_left_send(void) {}
static void tag_restore(const char *why) { (void)why; }
int rb_shadow_drop_on(void) { return 0; }
int rb_shadow_drop(void) { return 0; }
static void before_over(void) {}
@@BEGIN@@
@@HOLD_END@@
static int clean(void) {
    static FightFound z;
    memcpy(&z, &FF, sizeof z);
    if (z.net_first_desync != -1) return 0;
    z.net_first_desync = 0;
    for (size_t i = 0; i < sizeof z; i++) if (((u8 *)&z)[i]) return 0;
    return 1;
}
static int begun(u32 key, u32 next) {   /* (clean, but for what a beginning sets; the hashes of the fight before gone) */
    for (int k = 0; k < 128; k++) if (FF.rg_at[k].key != ~0u) return 0;
    if (FF.net_checked != key || FF.gen_fight != 1 || FF.rg_next != next || FF.in_upper0[0] != 7) return 0;
    for (u32 i = 0; i < 1u << 20; i++) if (net_final[i] || net_peer_check[0][i] || net_peer_check[2][i]) return 0;
    if (net_peer_check[1]) return 0;   /* (this game's own) */
    memset(FF.rg_at, 0, sizeof FF.rg_at); FF.net_checked = FF.gen_fight = FF.rg_next = 0; FF.in_upper0[0] = 0;
    return clean();
}
static void fight(void) {
    memset(&FF, 0xff, sizeof FF); FF.net_desyncs = 5;
    net_final[3] = 9; net_peer_check[0][(1u << 20) - 1] = net_peer_check[2][4] = 9;
}
/* (safe_point, then savestates with the fight's own report, then the event) */
static void over(int tie) {
    TH.sd_holding = tie;
    if (!tie) match_decided("the fight is over");
    printf(" its report: %d", FF.net_desyncs == 5); event_raise(EV_FIGHT_OVER, NULL);
}
int main(void) {
    printf("at the start %d\n", clean());
    S.fights = 1; found_begin(601); printf("first %d", begun(601, 1200)); fight(); over(0); printf(" over %d hashes kept %d\n", clean(), net_final[3] == 9);
    memset(FF.in_boma, 1, 16);
    S.fights = 2; found_begin(1); printf("written between %d", begun(1, 600)); fight(); over(1); printf(" tie: kept %d\n", FF.net_desyncs == 5);
    TH.sd_holding = 0;   /* (sd_hold_fight) */
    S.fights = 3; found_begin(2000); printf("sudden death %d", begun(2000, 2400)); fight(); over(0); printf(" over %d\n", clean());
    S.fights = 4; found_begin(1); fight(); over(1); sd_hold_end("no fight came"); printf(" none came: reported %lld, then %d\n", reported, clean());
    S.fights = 5; found_begin(1); printf("next %d\n", begun(1, 600));
    return 0;
}
'''


def function(source, head):
    at = source.index(head)
    return source[at:source.index('\n}\n', at) + 3]


def program():
    a = CORE.index('#define AP_KEEP 512')
    parts = {'ENGINE': (ROOT / 'engine').as_posix(), 'EVENTS': EVENTS, 'TIE': rb_code.tie_hold(), 'PLAY': rb_code.fight_play(), 'FOUND': CORE[a:CORE.index(OVER) + len(OVER)],
             'BEGIN': function(CORE, 'static void found_begin(u32 key) {'), 'HOLD_END': function(CORE, 'static void match_decided(const char *why) {\n') + function(CORE, 'static void sd_hold_end(const char *why) {\n')}
    return re.sub(r'@@(\w+)@@', lambda m: parts[m[1]], PROGRAM)


class FightFound(unittest.TestCase):
    @unittest.skipUnless(rb_code.HAVE, rb_code.NEEDS)
    def test_a_fights_lifetime(self):
        with tempfile.TemporaryDirectory() as folder:
            built, exe = rb_code.build(program(), folder, 'found')
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.stdout.splitlines(), [
            'at the start 1', 'first 1 its report: 1 over 1 hashes kept 1', 'written between 1 its report: 1 tie: kept 1', 'sudden death 1 its report: 1 over 1',
            ' its report: 1 none came: reported 5, then 1', 'next 1'], ran.stderr)
        # what wrote between two fights is said once: not for the first fight, nor for a sudden death, whose first fight is still there
        self.assertEqual(re.findall(r'fight (\d+): (\d+) bytes of what the games find', ran.stderr), [('2', '16')])

    def test_begun_once_at_the_nets_first_step(self):
        """With the fight's first frame, before anything of that step is compared, and by nothing but found_begin."""
        self.assertEqual(len(re.findall(r'(?<!static void )found_begin\(', CORE)), 1)
        start = CORE[CORE.index('if (net_fight != S.fights || !net_got) {'):CORE.index('LOG_I(rb, "loop mode: fight starts at logic frame %u"')]
        self.assertIn('found_begin(key);', start)
        self.assertNotRegex(start, r'\bFF\.|&FF\b|net_final|net_peer_check')   # (one cleared by hand is one that somebody could forget)

    def test_cleared_in_place(self):
        """A copy of it would be on a guest thread's stack."""
        self.assertEqual(len(re.findall(r'memset\(&FF,', CORE)), 1)
        self.assertEqual(re.findall(r'(?<!static FightFound )\bFF\s*=[^=]', CORE), [])
        self.assertEqual(re.findall(r'\bFightFound (?!FF\b)\w+', CORE.replace('typedef struct FightFound {', '')), [])

    def test_the_ends(self):
        # (the report without a tie is written in the safe point, and net_report in savestates: both before EV_FIGHT_OVER, test_rb_fight_counts.py)
        self.assertEqual(len(re.findall(r'(?<!static void )\bfound_clear\(\)', CORE)), 2)   # (the beginning, and fight_clear)
        self.assertEqual(len(re.findall(r'(?<!static void )\bfight_clear\(\)', CORE)), 2)   # (the end, and match_decided after a tie)
        point = function(CORE, 'static void safe_point(Cpu *c, uintptr_t sp) {\n    S.points++;')
        self.assertLess(point.index('if (!hold) match_decided('), point.index('if (hold) sd_hold_arm(over_at);'))


if __name__ == '__main__':
    unittest.main()
