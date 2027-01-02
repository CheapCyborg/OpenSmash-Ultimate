"""Where a match ends (engine/rollback/hle_rb_core.c), which it does twice: it is decided (match_decided: its last fight is over and no sudden
death follows), and it is left (match_left: an Online match's results are over or its scene is gone, a fight comes that is not its own, or the
next match is set up). What a set-up left for its match (MatchSetUp) begins whole at player 1's record and is gone with the second; what the
other games said of their next set-up is not touched. All of it is built alone on made-up memory. No game."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
import rb_code  # noqa: E402
from test_rb_fight_found import function  # noqa: E402

CORE = (ROOT / 'engine/rollback/hle_rb_core.c').read_text(encoding='utf-8')
SETUP = '0x710178f3b8ull'

PROGRAM = r'''
#include <windows.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "@@ENGINE@@/rollback/hle_rb_net.h"
typedef unsigned char u8; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t i32;
typedef struct Cpu { u64 x[31]; } Cpu;
static struct { long long fights; int in_fight; } S;
static int net_mode = 2, net_n = 2, net_local = 1, net_watching, net_online, online_match, drop_on = 1; static struct { int watch_host, watch_fight; } WA;
static int net_armed; static long long net_armed_at = -1;
static volatile LONG net_countdown;
static double clock_ms = 100000;
static double now_ms(void) { return clock_ms; }
/* each step of an end as it is done, in order */
static void did(const char *f, ...) { va_list a; va_start(a, f); printf(" "); vprintf(f, a); va_end(a); }
#define MATCH_SETUP_CALLER @@CALLER@@
#define ENTRIES 1
/* the made-up memory: the save's tags from 0 on, the fighter manager at 3000000 */
#define TAG_STRIDE 0xF7D8ull
static u8 mem[4 * 0xF7D8];
static u8 *G2W(u64 a, u64 n) { (void)n; return mem + a; }
static int readable(u64 a, u64 n) { return a + n <= sizeof mem; }
static u64 mgr = 3100000; static int mode; static u32 entries = 2;
static u64 ld64(u64 a) { return a == 3000000 ? mgr : 9; }
static u32 ld32(u64 a) { (void)a; return 0; }
static u64 rt_symbol(const char *n) { (void)n; return 3000000; }
static int net_result_mode(Cpu *c, u64 m) { (void)c; (void)m; return mode; }
static u64 fm_ask(Cpu *c, u64 m, const char *s) { (void)c; (void)m; return strstr(s, "entry_count") ? entries : 2; }
static int peek(u64 a, void *b, size_t n) { (void)a; (void)b; (void)n; return 0; }
static u64 hfnv(u64 h, const void *b, size_t n) { (void)b; (void)n; return h; }
static int rbl_accept(int p) { (void)p; return 0; }
static void rbl_send(const void *b, int n) { (void)b; (void)n; }
size_t rbn_menu_build(uint8_t *b, size_t n, const RbnMenu *m) { (void)b; (void)n; (void)m; return 1; }
static void results_skip(long long f) { (void)f; }
static void rbw_watch_begin(int h, u64 id, int n) { (void)h; (void)id; (void)n; }
static u64 watch_match_id(int f) { return (u64)f; }
static void watchdog_note(const char *w) { (void)w; }
static void web_modes_online(Cpu *c);
enum { EV_MATCH_SETUP };
static void event_raise(int e, const void *d) { (void)e; (void)d; did("event"); }
void gfx_match_setup(void) {} void gfx_match_refused(void) { did("refused"); }
static int net_match_on(void) { return 1; }
static void ring_record(Cpu *c, int i) { (void)c; (void)i; } static void ms_record(int i, u64 s, u64 r) { (void)i; (void)s; (void)r; }
static int flag; static int fight_flag(void) { return flag; }
#define MENU_MAX_MS 180000.0
#define RESULTS_A_AFTER_MS 500.0
#define MELEE_INFO 0
#define ONLINE_HDR 4
#define P(t, a) ((t *)(mem + (a)))
static struct { int ring_on; u8 online_hdr_rb[4]; int online_hdr_rb_have; } OM;
/* what the other games said of their set-up */
static RbnChoice ch_peer[RBN_PLAYERS]; static int ch_have_peer[RBN_PLAYERS], rules_have;
@@TIE@@
static void tag_restore(const char *why); static void after_clear(void);
@@SET_UP_STATE@@
@@AFTER@@
@@BEFORE@@
/* what an end asks of others: each says what it still found */
void rb_state_map_fight(int on) { did("map %s", on ? "on" : "off"); }
static void dcd_pre_drop(const char *w) { if (strstr(w, "hold")) did("pages"); }
static void sm_pre_reset(void) { if (BF.sm_pre_armed) rb_state_map_fight(0); BF.sm_pre_armed = 0; }
@@BEFORE_OVER@@
@@PRE_RESET@@
static int fight_kept, fight = 7;
static void fight_clear(void) { did("fight gone"); fight = 0; fight_kept = 0; }
static void online_restore(void) { did("report %d", fight); if (online_match) { did("set-up back"); online_match = 0; } }
static void net_left_send(void) { did("LEFT"); }
static void online_forget(const char *w) { if (!net_online) return; did("forgotten(%s)", w); online_match = 0; net_local = -1; ch_have_peer[0] = rules_have = 0; }
int rb_shadow_drop_on(void) { return drop_on; }
int rb_shadow_drop(void) { did("copy back"); return 0; }
static int none(const void *at, size_t n) { for (size_t i = 0; i < n; i++) if (((const u8 *)at)[i]) return 0; return 1; }
#define REST(x) none((const void *)&(x), sizeof (x))
static int begun(u64 panel) { MatchSetUp m; memcpy(&m, &MU, sizeof m); if (m.begun != 1 || m.net_panel0 != panel) return 0; m.begun = 0; m.net_panel0 = 0; return none(&m, sizeof m); }
@@TAG_RESTORE@@
@@ENDS@@
@@HOLD@@
@@AFTER_BEGIN@@
@@RESULTS@@
@@FIGHT_ON@@
static int agreed = 1;
static int online_setup(u64 st) { (void)st; did("asks(set-up at rest %d armed %d)", REST(MU), net_armed); if (agreed) { online_match = 1; net_local = 0; ch_have_peer[0] = rules_have = 1; } return agreed; }
static void (*gfx_wait_hook_)(void);
static void net_load_keepalive(void) {}
void (*gfx_wait_hook)(void);
static u64 panel_now;
static void net_hello_wait(void) { did("waits(begun %d heard %d%d)", begun(panel_now), ch_have_peer[0], rules_have); }
static void net_seed_global(const char *w) { (void)w; }
static void net_rules_setup(u64 st) { (void)st; }
static void web_modes_online(Cpu *c) { (void)c; }
static void record(u64 caller, u64 st) {   /* (player 1's: the piece of record_before_steps that is about the match) */
    static Cpu cpu; Cpu *c = &cpu; int idx = 0;
    cpu.x[30] = caller; panel_now = st;
    {
@@RECORD@@
}
static void tag_out(int i, u64 at) { MU.tag_kept[i].at = at; MU.tag_kept[i].was = malloc(TAG_STRIDE); memcpy(MU.tag_kept[i].was, mem + at, TAG_STRIDE); MU.tag_nkept = i + 1; memset(mem + at, 0xEE, TAG_STRIDE); }
static int friends(void) { int n = 0; for (int i = 0; i < 4; i++) n += mem[i * TAG_STRIDE] == 0xEE && mem[(i + 1) * TAG_STRIDE - 1] == 0xEE; return n; }
static void used(void) {   /* (every field of what a set-up leaves, and a friend's tag in both copies of the list) */
    MU.net_leftover = 0; MU.ch_have_mine = 1; memset(&MU.ch_mine, 0x11, sizeof MU.ch_mine); memset(MU.rules_note, 'x', sizeof MU.rules_note - 1);
    memset(&MU.su_own, 0x11, sizeof MU.su_own); memset(&MU.su_peer, 0x11, sizeof MU.su_peer); memset(MU.su_entry, 0x11, sizeof MU.su_entry); MU.su_colours[0] = 'x';
    memset(MU.tag_given, 0x11, sizeof MU.tag_given); MU.tag_mine_slot = 3; tag_out(0, 0); tag_out(1, 2 * TAG_STRIDE);
}
static void now_(const char *w) { printf("\n  %s: armed %d set-up at rest %d results at rest %d before at rest %d friends %d heard %d%d\n", w, net_armed, REST(MU), REST(AF), REST(BF), friends(), ch_have_peer[0], rules_have); }
static Cpu cpu;
static void a_fight(void) { S.fights++; before_over(); net_countdown = 0; fight = 7; }
static void results(int frames) { for (int i = 0; i < frames; i++) net_results_frame(&cpu); }
#define SETUP_AT 500

int main(void) {
    memset(mem, 1, sizeof mem);
    printf("directly: a set-up, its rules and choice heard before it:");
    ch_have_peer[0] = rules_have = 1; record(MATCH_SETUP_CALLER, SETUP_AT); now_("set up");
    used(); a_fight(); BF.pre_waits = 5; printf("decided:"); match_decided("the fight is over"); printf("\n  the fight's own %d, before a fight untouched %lld", fight, BF.pre_waits); BF.pre_waits = 0; now_("then");
    printf("its results:"); results(1); mode = 1; results(1); printf(" on %ld", AF.net_results); clock_ms += 121000; results(1); printf(" still %ld", AF.net_results);
    mode = 0; results(1); printf(" off %ld ended %d", AF.net_results, AF.ended); now_("not left");
    flag = 1; printf("a fight with no set-up of its own: %d\n", fight_on()); flag = 0;
    mode = 0; AF.net_results = 1; printf("the next set-up:"); ch_have_peer[0] = rules_have = 1; record(MATCH_SETUP_CALLER, SETUP_AT + 1); now_("set up");

    printf("given up for another, its tags still in the list:"); used(); printf(" friends %d", friends()); record(MATCH_SETUP_CALLER, SETUP_AT + 2); now_("set up");
    printf("the controls screen's record:"); used(); record(1, SETUP_AT + 3); now_("no match's"); flag = 1; printf("  its fight: %d\n", fight_on());
    printf("a set-up with the fight's flag left on:"); record(MATCH_SETUP_CALLER, SETUP_AT); now_("set up");
    printf("  left over: %d", fight_on()); printf(" %d", MU.net_leftover); flag = 0; printf(" off: %d", fight_on()); printf(" %d", MU.net_leftover); flag = 1; printf(" on: %d\n", fight_on()); flag = 0;

    printf("a tie and no sudden death:"); used(); a_fight(); results(0); sd_hold_arm(10); fight_kept = 1; BF.sm_pre_armed = 1; BF.pre_waits = 3;
    sd_hold_end("no fight came"); printf("\n  tie at rest %d kept %d countdown %ld", REST(TH), fight_kept, net_countdown); now_("decided");
    printf("... with the copy kept:"); used(); a_fight(); sd_hold_arm(10); fight_kept = 1; BF.sm_pre_armed = 1; drop_on = 0; sd_hold_end("no fight came"); drop_on = 1; now_("decided");
    printf("... ended by the next set-up:"); used(); a_fight(); sd_hold_arm(10); fight_kept = 1; record(MATCH_SETUP_CALLER, SETUP_AT); now_("set up");

    net_online = 1;
    printf("Online: a set-up:"); record(MATCH_SETUP_CALLER, SETUP_AT); now_("set up");
    used(); a_fight(); printf("decided:"); match_decided("the fight is over"); now_("then");
    printf("its results:"); results(1); mode = 1; results(1); printf(" on %ld", AF.net_results); entries = 3; results(1); now_("left");
    printf("an early word at rest:"); ch_have_peer[0] = 1; entries = 2; mode = 0; record(MATCH_SETUP_CALLER, SETUP_AT); now_("set up");
    a_fight(); match_decided("the fight is over"); results(1); mode = 1; results(1); printf("\nthe scene gone:"); mgr++; results(1); now_("left"); mgr--; mode = 0;
    record(MATCH_SETUP_CALLER, SETUP_AT); a_fight(); match_decided("the fight is over"); results(1); printf("\n2 minutes on:"); clock_ms += 121000; results(1); now_("left");
    record(MATCH_SETUP_CALLER, SETUP_AT); used(); a_fight(); match_decided("the fight is over"); printf("\na rematch with no set-up:"); flag = 1; printf(" %d", fight_on()); printf(" %d", fight_on()); flag = 0; now_("left");
    printf("the other side has no rollback:"); agreed = 0; record(MATCH_SETUP_CALLER, SETUP_AT); now_("not set up"); agreed = 1;

    net_mode = 1; net_online = 0; printf("loop mode:"); match_decided("the fight is over"); net_mode = 2; printf("\n");
    fprintf(stderr, "WRITTEN\n");
    MU.su_entry[3] = 1; MU.tag_mine_slot = 0x0101; printf("written at rest:"); record(MATCH_SETUP_CALLER, SETUP_AT); printf("\n");
    return 0;
}
'''

EXPECTED = '''directly: a set-up, its rules and choice heard before it: event waits(begun 1 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
decided: report 7 LEFT
  the fight's own 7, before a fight untouched 5
  then: armed 1 set-up at rest 0 results at rest 1 before at rest 1 friends 0 heard 11
its results: on 1 still 1 off 0 ended 1
  not left: armed 1 set-up at rest 0 results at rest 0 before at rest 1 friends 0 heard 11
a fight with no set-up of its own: 1
the next set-up: event waits(begun 1 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
given up for another, its tags still in the list: friends 2 event waits(begun 1 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
the controls screen's record: refused
  no match's: armed 0 set-up at rest 0 results at rest 1 before at rest 0 friends 2 heard 11
  its fight: 0
a set-up with the fight's flag left on: event waits(begun 0 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
  left over: 0 1 off: 0 0 on: 1
a tie and no sudden death: pages report 7 LEFT fight gone map off copy back
  tie at rest 1 kept 0 countdown 0
  decided: armed 1 set-up at rest 0 results at rest 1 before at rest 1 friends 0 heard 11
... with the copy kept: pages report 7 LEFT fight gone map off
  decided: armed 1 set-up at rest 0 results at rest 1 before at rest 1 friends 0 heard 11
... ended by the next set-up: pages report 7 LEFT fight gone copy back event waits(begun 1 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
Online: a set-up: event forgotten(a new match set-up) asks(set-up at rest 1 armed 1) waits(begun 1 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
decided: report 7 set-up back LEFT
  then: armed 1 set-up at rest 0 results at rest 1 before at rest 1 friends 0 heard 11
its results: on 1 forgotten(the results are over)
  left: armed 0 set-up at rest 1 results at rest 1 before at rest 1 friends 0 heard 00
an early word at rest: event forgotten(a new match set-up) asks(set-up at rest 1 armed 1) waits(begun 1 heard 11)
  set up: armed 1 set-up at rest 0 results at rest 1 before at rest 0 friends 0 heard 11
 report 7 set-up back LEFT
the scene gone: forgotten(the fight's scene is gone)
  left: armed 0 set-up at rest 1 results at rest 1 before at rest 1 friends 0 heard 00
 event forgotten(a new match set-up) asks(set-up at rest 1 armed 1) waits(begun 1 heard 11) report 7 set-up back LEFT
2 minutes on: forgotten(2 minutes after the fight)
  left: armed 0 set-up at rest 1 results at rest 1 before at rest 1 friends 0 heard 00
 event forgotten(a new match set-up) asks(set-up at rest 1 armed 1) waits(begun 1 heard 11) report 7 set-up back LEFT
a rematch with no set-up: forgotten(a fight with no set-up of its own (a rematch): the game's own netcode plays it) 0 0
  left: armed 0 set-up at rest 1 results at rest 1 before at rest 1 friends 0 heard 00
the other side has no rollback: event forgotten(a new match set-up) asks(set-up at rest 1 armed 1) refused
  not set up: armed 0 set-up at rest 1 results at rest 1 before at rest 1 friends 0 heard 00
loop mode: report 7
written at rest: event waits(begun 1 heard 00)'''


def part(begin, end):
    """from the line that begins so through the line that does"""
    a = CORE.index('\n' + begin) + 1
    return CORE[a:CORE.index('\n', CORE.index('\n' + end, a) + 1) + 1]


def f(head):
    return function(CORE, '\n' + head)[1:]


def record():
    a = CORE.index('        if (net_mode == 2) {\n            if (TH.sd_holding && c->x[30] == MATCH_SETUP_CALLER)')
    return CORE[a:CORE.index('    if (net_mode == 2 && net_armed && idx >= 0 && idx < net_n && readable(st, 0x460)) {', a)]


def program():
    parts = {'ENGINE': (ROOT / 'engine').as_posix(), 'CALLER': SETUP, 'TIE': f('static void rest_look(') + rb_code.tie_hold(),
             'SET_UP_STATE': part('typedef struct SetUp {', 'static MatchSetUp MU;') + 'static void match_left(const char *why);\n',
             'AFTER': part('typedef struct AfterFight {', 'static AfterFight AF;') + f('static void after_clear('),
             'BEFORE': part('typedef struct BeforeFight {', 'static BeforeFight BF;'),
             'BEFORE_OVER': f('static void before_over('), 'PRE_RESET': f('static void net_pre_reset('), 'TAG_RESTORE': f('static void tag_restore(const char *why) {'),
             'ENDS': f('static void match_decided(const char *why) {') + f('static void set_up_over(') + f('static void set_up_begin(') + f('static void match_left(const char *why) {'),
             'HOLD': f('static void sd_hold_arm(u32 over_at) {') + f('static void sd_hold_end(const char *why) {'),
             'AFTER_BEGIN': f('static void after_begin('), 'RESULTS': f('static void net_results_frame('), 'FIGHT_ON': f('static int fight_on('), 'RECORD': record()}
    return re.sub(r'@@(\w+)@@', lambda m: parts[m[1]], PROGRAM)


def code():
    return re.sub(r'/\*.*?\*/', '', CORE, flags=re.S)


class MatchEnds(unittest.TestCase):
    @unittest.skipUnless(rb_code.HAVE, rb_code.NEEDS)
    def test_the_two_ends(self):
        self.maxDiff = None
        with tempfile.TemporaryDirectory() as folder:
            built, exe = rb_code.build(program(), folder, 'ends')
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(ran.stdout.splitlines(), EXPECTED.splitlines(), ran.stderr)
        before, written = ran.stderr.split('WRITTEN\n')
        self.assertNotIn('while it was at rest', before)   # (a set-up given up is no writing at rest, nor is what the others said early)
        self.assertEqual(re.findall(r'(\d+) bytes of (.*?) were written while it was at rest', written), [('3', "what a match's set-up leaves")])

    def test_each_end_in_one_place(self):
        """A step of an end written by hand elsewhere is one that the next way a match ends forgets."""
        text = code()
        calls = {'match_decided': 2, 'match_left': 4, 'set_up_begin': 1, 'set_up_over': 2, 'online_restore': 1, 'net_left_send': 1, 'tag_restore': 2, 'after_clear': 2, 'fight_clear': 2}
        for name, n in calls.items():
            self.assertEqual(len(re.findall(r'(?<!static void )\b%s\((?!void\))' % name, text)), n, name)
        self.assertEqual(len(re.findall(r'memset\(&MU,', text)), 1)
        self.assertEqual(re.findall(r'(?<!static MatchSetUp )\bMU\s*=[^=]', text), [])
        armed = re.findall(r'(?<!static int )\bnet_armed = ([^;]*);', text)   # (armed by a record of a match's set-up, and by nothing else)
        self.assertEqual(armed, ['0', 'c->x[30] == MATCH_SETUP_CALLER', 'net_armed && online_setup(st)'])

    def test_the_safe_point(self):
        """A fight's end: decided in one step, where an Online match's report always was, ahead of the state map's end; before a hold begins, and not with one."""
        point = re.sub(r'/\*.*?\*/', '', function(CORE, 'static void safe_point(Cpu *c, uintptr_t sp) {\n    S.points++;'), flags=re.S)
        order = ['ms_fight_end();', 'sd_hold_begin(c, &over_at);', 'S.in_fight = 0;', 'if (!hold) match_decided("the fight is over");', 'rb_state_map_fight(0);', 'ra_fight_over();', 'rb_catchup = 0;', 'if (hold) sd_hold_arm(over_at);']
        at = [point.find(x) for x in order]
        self.assertNotIn(-1, at)
        self.assertEqual(at, sorted(at))

    def test_what_stays_outside(self):
        """What other threads read, and what the other games say before this game's own set-up, is not cleared with it."""
        mu = part('typedef struct MatchSetUp {', 'static MatchSetUp MU;')
        mu = re.sub(r'/\*.*?\*/', '', mu, flags=re.S)
        for name in ('net_armed', 'ch_peer', 'ch_have_peer', 'rules_have', 'rules_blob', 'record_caller'):
            self.assertNotRegex(mu, r'\b%s\b' % name)
        for end in ('static void set_up_over(', 'static void match_left(const char *why) {'):
            self.assertNotRegex(re.sub(r'/\*.*?\*/', '', f(end), flags=re.S), r'\b(?:ch_|rules_)')


if __name__ == '__main__':
    unittest.main()
