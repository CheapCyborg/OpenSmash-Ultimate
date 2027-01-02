"""The fight as it is played (engine/rollback/hle_rb_core.c, FightPlay: the pads and who has them, the wait for a player, the pace, the
catch-up under way) begins clean with each fight and is at rest after it, but for a tie: the match's report reads where the fight began.
At rest is not all zeros, and every fight writes its report once. The structure, its beginning, its ends, what savestates does as a fight
ends and the real events are built alone. No game."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
import rb_code  # noqa: E402
from test_rb_fight_found import EVENTS, OVER, function  # noqa: E402

CORE = (ROOT / 'engine/rollback/hle_rb_core.c').read_text(encoding='utf-8')

PROGRAM = r'''
#include <windows.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "@@ENGINE@@/rollback/hle_rb_net.h"
typedef unsigned char u8; typedef uint32_t u32; typedef uint64_t u64;
static int sd_holding, net_mode = 2, net_countdown;
static struct { long long fights; int in_fight; } S;
static struct { long long net_rollbacks, net_rerun, net_waits, net_sync_waits; double net_catch_ms, net_wait_ms; } FC;
static u8 *net_got;
static double clock_ms = 1000;
static double now_ms(void) { return clock_ms; }
@@EVENTS@@
@@PLAY@@
@@FOUND@@
@@FILL@@
@@BEGIN@@
/* the match's report, which reads where the fight began */
static u32 match_from;
static void online_restore(void) { match_from = PL.net_key0; }
static void dcd_pre_drop(const char *why) { (void)why; }
static void net_left_send(void) {}
static void tag_restore(const char *why) { (void)why; }
int rb_shadow_drop_on(void) { return 0; }
int rb_shadow_drop(void) { return 0; }
static void sm_pre_reset(void) {}
@@HOLD_END@@
/* savestates, as a fight ends: its verdict and its report */
static int verdicts, reports, ch_have_mine, ch_have_peer[2], rules_have, rules_id, rules_chunks; static u32 report_from; static double lasted;
static void pace_verdict(void) { verdicts++; PL.pace_behind = 0; pace_fill(&PL.pace_now); }
static void rb_io_summary(void) {}
static void perf_summary(double seconds, u32 frames) { lasted = seconds; (void)frames; }
static void net_report(void) { reports++; report_from = PL.net_key0; }
static void frame_outside(void) {
@@ENDING@@
}
static int at_rest(void) {   /* (said here field by field, not taken from play_rest) */
    static FightPlay z;
    memcpy(&z, &PL, sizeof z);
    if (z.net_done != 1 || z.lw_p != -1) return 0;
    z.net_done = z.lw_p = 0;
    for (size_t i = 0; i < sizeof z; i++) if (((u8 *)&z)[i]) return 0;
    return 1;
}
static int begun(u32 key) {   /* (at rest, but for what a beginning sets) */
    if (PL.net_key0 != key || PL.net_low != key || PL.net_t0 != clock_ms || PL.net_done || PL.pace_excused != 1 || PL.pace_pending != 1) return 0;
    if (PL.pace_now.key != key || PL.pace_now.t != clock_ms || PL.pace_now.rollbacks != FC.net_rollbacks || memcmp(&PL.pace_now, &PL.pace_win, sizeof PL.pace_now)) return 0;
    for (int p = 0; p < RBN_PLAYERS; p++) if (PL.pace_now.heard[p]) return 0;
    FightPlay *z = &PL;
    u32 low = z->net_low; PaceCount now = z->pace_now; double t0 = z->net_t0;
    z->net_key0 = z->net_low = 0; z->net_t0 = 0; z->net_done = 1; z->pace_excused = z->pace_pending = 0;
    memset(&z->pace_now, 0, sizeof now); memset(&z->pace_win, 0, sizeof now);
    int good = at_rest();
    z->net_key0 = z->net_low = low; z->net_t0 = t0; z->net_done = 0; z->pace_excused = z->pace_pending = 1; z->pace_now = z->pace_win = now;
    return good;
}
static int begin(u32 key) {   /* (the net's first step of a fight, and what it does first) */
    S.fights++; S.in_fight = 1; sd_holding = 0; clock_ms += 500;
    if (!net_got) net_got = calloc(1, 1);
    play_begin(key);
    return begun(key);
}
static void fight(u32 key) {   /* (every field written) */
    memset(&PL, 0x7f, sizeof PL);
    PL.net_key0 = key; PL.net_t0 = clock_ms; PL.net_done = 0; PL.pace_pending = 1; clock_ms += 2000; PL.pace_end_ms = clock_ms;
}
static void over(int tie) {   /* (the frame it ends in: safe_point, savestates, the event) */
    verdicts = reports = 0; report_from = 0; lasted = 0;
    S.in_fight = 0; if (tie) sd_holding = 1;
    frame_outside();
    event_raise(EV_FIGHT_OVER, NULL);
}
static void menus(void) { for (int i = 0; i < 100; i++) frame_outside(); }
static void said(const char *what) { printf("%s: %d verdict, %d report from %u, %.0f s\n", what, verdicts, reports, report_from, lasted); }
int main(void) {
    printf("before any fight %d\n", at_rest()); menus();
    printf("first %d\n", begin(61)); fight(61); over(0); printf("at rest %d\n", at_rest()); menus(); said("its end");
    PL.net_last_key[1] = 0x01010101; PL.net_done = 1;
    printf("next, with something written between %d\n", begin(7)); fight(7); over(1); printf("a tie: kept %d\n", PL.net_key0 == 7 && PL.net_done == 1 && PL.net_heard[1] == 0x7f7f7f7f);
    menus(); said("its end");
    printf("the sudden death %d\n", begin(300)); fight(300); over(0); printf("at rest %d\n", at_rest()); menus(); said("its end");
    begin(9); fight(9); over(1); menus(); sd_hold_end("no fight came"); printf("none came: the match's report from %u, then at rest %d\n", match_from, at_rest()); menus(); said("its end");
    printf("the one after %d\n", begin(1));
    return 0;
}
'''


def program():
    a = CORE.index('#define AP_KEEP 512')
    ending = CORE.index('    if (net_mode == 2 && !S.in_fight && net_got && PL.pace_pending)')
    parts = {'ENGINE': (ROOT / 'engine').as_posix(), 'EVENTS': EVENTS, 'PLAY': rb_code.fight_play(), 'FOUND': CORE[a:CORE.index(OVER) + len(OVER)],
             'FILL': function(CORE, 'static void pace_fill(PaceCount *c) {'), 'BEGIN': function(CORE, 'static void play_begin(u32 key) {'),
             'HOLD_END': function(CORE, 'static void sd_hold_end(const char *why) {\n'), 'ENDING': CORE[ending:CORE.index('\n    }\n', ending) + 7]}
    return re.sub(r'@@(\w+)@@', lambda m: parts[m[1]], PROGRAM)


def block():
    return CORE[CORE.index('if (net_fight != S.fights || !net_got) {'):CORE.index('LOG_I(rb, "loop mode: fight starts at logic frame %u"')]


class FightPlay(unittest.TestCase):
    @unittest.skipUnless(rb_code.HAVE, rb_code.NEEDS)
    def test_a_fights_lifetime(self):
        with tempfile.TemporaryDirectory() as folder:
            built, exe = rb_code.build(program(), folder, 'play')
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.stdout.splitlines(), [
            'before any fight 1', 'first 1', 'at rest 1', 'its end: 1 verdict, 1 report from 61, 2 s',
            'next, with something written between 1', 'a tie: kept 1', 'its end: 1 verdict, 1 report from 7, 2 s',
            'the sudden death 1', 'at rest 1', 'its end: 1 verdict, 1 report from 300, 2 s',
            "none came: the match's report from 9, then at rest 1", 'its end: 1 verdict, 1 report from 9, 2 s', 'the one after 1'], ran.stderr)
        # what wrote between two fights is said once: not for the first fight, nor for a sudden death, whose first fight is still there
        self.assertEqual(re.findall(r'fight (\d+): (\d+) bytes of the fight as it is played', ran.stderr), [('2', '4')])

    def test_begun_once_at_the_nets_first_step(self):
        self.assertEqual(len(re.findall(r'(?<!static void )play_begin\(', CORE)), 1)
        self.assertIn('play_begin(key);\n        found_begin(key);', block())
        self.assertNotRegex(block(), r'\bPL\b')   # (one cleared by hand is one that somebody could forget)

    def test_the_ends(self):
        """The verdict, the pads' report and the match's are written before it goes."""
        self.assertEqual(len(re.findall(r'(?<!static void )\bplay_clear\(\)', CORE)), 2)   # (the beginning, and fight_clear)
        self.assertLess(CORE.index('        savestates(c, frame);'), CORE.index('if (S.over) { S.over = 0; event_raise(EV_FIGHT_OVER'))
        hold = function(CORE, 'static void sd_hold_end(const char *why) {\n')
        self.assertLess(hold.index('online_restore();'), hold.index('fight_clear();'))

    def test_cleared_in_place(self):
        """A copy of it would be on a guest thread's stack."""
        self.assertEqual(len(re.findall(r'mem(?:set|cpy)\(&PL,', CORE)), 1)
        self.assertEqual(re.findall(r'(?<!static FightPlay )\bPL\s*=[^=]', CORE), [])
        self.assertEqual(re.findall(r'\bFightPlay (?!PL\b|play_rest\b)\w+', re.sub(r'/\*.*?\*/', '', CORE, flags=re.S)), [])


if __name__ == '__main__':
    unittest.main()
