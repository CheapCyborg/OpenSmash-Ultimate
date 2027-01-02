"""Before and after a fight (engine/rollback/hle_rb_core.c): the frames from a set-up to GO! (BeforeFight), who is gone (LostPlayers), the
wait for a sudden death (TieHold), the results (AfterFight). Each begins whole in one place, with nothing left from the match before, and
is at rest where it is not used; who is gone is kept until the next fight, for those who read it after one. A state map asked for and
pages kept committed before a fight go to the fight, or are taken back. The four, what begins and ends them, and what reads them are built
alone on made-up memory. No game."""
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

PROGRAM = r'''
#include <windows.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "@@ENGINE@@/rollback/hle_rb_net.h"
typedef unsigned char u8; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t i32;
typedef struct Cpu { u64 x[31]; } Cpu;
static struct { long long fights; int in_fight; } S;
static int net_mode = 2, net_n = 3, net_local = 1, net_watching, net_armed = 1, net_online, drop_on = 1; static struct { int watch_host, watch_fight; } WA;
static volatile LONG net_countdown;
static u32 lf; static double clock_ms = 100000;
static double now_ms(void) { return clock_ms; }
#define LOGIC_FRAME 7
/* the made-up memory: the fighter manager at 1000 (mgr), the results' countdown at 5000 */
static u64 mgr = 2000, state_of = 1; static u32 count = 600, asked; static u8 counted;
#define CD_S1 1
#define CD_S2 2
#define CD_S3 3
#define CD_S4 4
#define CD_S5 5
static u64 ld64(u64 a) { return a == 1000 ? mgr : a == 5010 ? state_of : a == 5000 + 0x10 ? state_of : 9; }
static u32 ld32(u64 a) { return a == LOGIC_FRAME ? lf : a == 5000 + 0xf0 ? count : 0; }
static u8 ld8(u64 a) { return a == 5000 + 0xf4 ? counted : 0; }
static void st32(u64 a, u32 v) { if (a == 5000 + 0xf0) count = v; else asked = v; }
static u64 rt_symbol(const char *n) { (void)n; return 1000; }
static int looked, found_at = 1, mode;
static int cd_part_is(u64 o) { return o == 5000; }
static u64 results_countdown_find(void) { return ++looked >= found_at ? 5000 : 0; }
static int net_result_mode(Cpu *c, u64 m) { (void)c; (void)m; return mode; }
static u64 fm_ask(Cpu *c, u64 m, const char *s) { (void)c; (void)m; (void)s; return 2; }
static struct { u64 net_panel0; } MU;   /* (what a set-up leaves, and the two ends: test_rb_match_ends.py) */
static int peek(u64 a, void *b, size_t n) { (void)a; (void)b; (void)n; return 0; }
static u64 hfnv(u64 h, const void *b, size_t n) { (void)b; (void)n; return h; }
static void online_forget(const char *w) { (void)w; }
/* what the four ask of others, noted */
static int map_on, map_off_calls, pages_kept, at_go, sent, restored, cleared, dropped, hellos;
void rb_state_map_fight(int on) { map_on = on; map_off_calls += !on; }
void kernel_rb_defer_fight(int on) { pages_kept = on; }
static void online_restore(void) { restored++; }
static int fight_kept; static void fight_clear(void) { cleared++; fight_kept = 0; }
static void match_left(const char *w);
static void net_left_send(void) {}
static void tag_restore(const char *w) { (void)w; }
int rb_shadow_drop_on(void) { return drop_on; }
int rb_shadow_drop(void) { dropped += 1 + 100 * map_on; return 0; }
static void rbw_watch_begin(int h, u64 id, int n) { (void)h; (void)id; (void)n; }
static u64 watch_match_id(int f) { return (u64)f; }
static int net_wait_note_on(void) { return 0; }
static const char *cpu_brand(void) { return ""; }
static const char *game_code_made(void) { return ""; }
#undef _mm_getcsr
#define _mm_getcsr() 0u
static int dcd_pre_mode(void) { return 1; }
static int pre_hold_on(void) { return 1; }
static void net_hello(int now) { (void)now; hellos++; }
#define PRE_AT_GO 0xFFFFFFFFu
static u32 said_frames;
static void net_pre_send_n(u32 n) { if (n == PRE_AT_GO) at_go++; else said_frames = n; }
static int rbl_accept(int p) { (void)p; return 0; }
static void rbl_send_to(int k, const void *b, int n) { (void)k; (void)b; (void)n; }
static void rbl_send(const void *b, int n) { (void)b; (void)n; sent++; }
int rbn_left_parse(const uint8_t *b, size_t n, RbnLeft *l) { memcpy(l, b, sizeof *l); return n == sizeof *l; }
size_t rbn_left_build(uint8_t *b, size_t n, const RbnLeft *l) { (void)b; (void)n; (void)l; return 1; }
size_t rbn_menu_build(uint8_t *b, size_t n, const RbnMenu *m) { (void)b; (void)n; (void)m; return 1; }
int rbn_menu_parse(const uint8_t *b, size_t n, RbnMenu *m) { memcpy(m, b, sizeof *m); return n == sizeof *m; }
int rbn_gone_known(int p) { (void)p; return 1; }
uint32_t rbn_remote_newest(int p) { (void)p; return 50; }
static const char NET_LEFT_WHY[] = "left";
#define NET_GONE_MS 8000.0
#define NET_SILENT_MS 30000.0
#define SD_WAIT_LF 600
#define SD_WAIT_POINTS 3600
#define MENU_MAX_MS 180000.0
#define RESULTS_A_AFTER_MS 500.0
#define SM_PRE_RUNS 60
@@TIE@@
@@AFTER@@
@@LOST@@
static double net_gone_last_check;
@@BEFORE@@
static int sm_pre = 60;
@@SM@@
@@DCD@@
@@BEGIN_BEFORE@@
@@KEEPALIVE@@
static void net_gone_mark(int p, u32 after, const char *why) { LO.net_gone_after[p] = after; LO.net_gone_why[p] = why; printf(" mark %d after %u", p, after); }
static void net_all_gone(const char *why) { (void)why; LO.net_self_cut = 1; printf(" cut off"); }
static void net_left_for(int p, u32 after) { (void)p; (void)after; }
static void net_gone_show(int p) { LO.net_gone_shown[p] = 1; }
static void net_gone_reset(int same_match);
@@GONE_RESET@@
@@LEFT_TAKE@@
@@GONE_CHECK@@
@@HOLD@@
@@SKIP@@
@@RESULTS@@
@@MENU_TAKE@@
void (*gfx_wait_hook)(void);
static void match_left(const char *w) { (void)w; after_clear(); net_armed = 0; }
static void set_up(void) {
    match_left("a new match set-up"); net_armed = 1;
    {
@@SET_UP@@
    }
}
static int none(const void *at, size_t n) { for (size_t i = 0; i < n; i++) if (((const u8 *)at)[i]) return 0; return 1; }
#define REST(x) none((const void *)&(x), sizeof (x))
static int before_begun(void) {
    BeforeFight b; memcpy(&b, &BF, sizeof b);
    if (b.begun != 1) return 0;
    for (int p = 0; p < RBN_PLAYERS; p++) { if (b.pre_peer[p] != -1) return 0; b.pre_peer[p] = 0; }
    b.begun = 0;
    return none(&b, sizeof b);
}
static void before_used(void) {   /* (every field, and the two promises as their own functions make them) */
    memset(&BF, 0x11, sizeof BF);
    memset(BF.pre_left, 0, sizeof BF.pre_left);
    BF.begun = 1; BF.dcd_pre_on = 0; BF.sm_pre_armed = 0; BF.sm_pre_runs = 60; BF.sm_pre_logic = lf;
    dcd_pre_start(); sm_pre_step(9);
}
static void fight_starts(void) {   /* (safe_point) */
    int sudden_death = TH.sd_holding;
    if (sudden_death) sd_hold_fight();
    S.in_fight = 1; S.fights++; rb_state_map_fight(1); kernel_rb_defer_fight(1); dcd_pre_fight(1);
    at_go = 0; net_gone_reset(sudden_death); net_countdown = 0;
}
static void fight_ends(void) { S.in_fight = 0; rb_state_map_fight(0); kernel_rb_defer_fight(0); map_off_calls = 0; }
static int lost_begun(void) {
    LostPlayers l; memcpy(&l, (const void *)&LO, sizeof l);
    if (l.net_fight_t0 != clock_ms || l.net_pre_left_pending != 1) return 0;
    l.net_fight_t0 = 0; l.net_pre_left_pending = 0; memset(l.net_pre_left, 0, sizeof l.net_pre_left);
    return none(&l, sizeof l);
}
static void left(int p, u32 frame) { RbnLeft l; memset(&l, 0, sizeof l); l.player = p; l.frame = frame; net_left_take((u8 *)&l, sizeof l); }
static int after_begun(void) {   /* (after the results' first frame, which counts and says what it saw) */
    return AF.fight_seen == S.fights && AF.frames == 1 && AF.mgr0 == mgr && AF.t0 == clock_ms && !AF.ended && !AF.net_results && !AF.net_menu_mine && !AF.net_results_a &&
           none((const void *)AF.net_menu_remote, sizeof AF.net_menu_remote) && none(AF.menu_heard_ms, sizeof AF.menu_heard_ms) && !AF.mine_was && AF.net_results_t0 == 0 &&
           !AF.cnt0 && !AF.num0 && AF.t_end == 0 && !AF.next && !AF.done && !AF.tries && !AF.part;
}
static void after_used(void) { memset((void *)&AF, 0x11, sizeof AF); AF.fight_seen = S.fights; AF.ended = 1; AF.net_results = 0; }
static void press(int p) { RbnMenu m; memset(&m, 0, sizeof m); m.player = p; m.buttons = 1; net_menu_take((u8 *)&m, sizeof m); }
static Cpu cpu;

int main(void) {
    printf("at first: before %d gone %d tie %d after %d\n", REST(BF), REST(LO), REST(TH), REST(AF));

    /* a set-up, given up for another: nothing stays, and what was asked for is taken back */
    set_up(); printf("a set-up %d, countdown %ld", before_begun(), net_countdown);
    clock_ms += 5; net_load_keepalive(); printf(", says it is there at once %d\n", hellos);
    lf = 1; before_used(); printf("used: map %d pages %d", map_on, pages_kept);
    set_up(); printf("; another set-up %d: map %d pages %d\n", before_begun(), map_on, pages_kept);

    /* its fight: the counts are said, then gone; the map and the pages are the fight's; who gave up is handed over */
    before_used(); BF.pre_frames = 473; BF.pre_logic0 = 1; BF.pre_logic_last = 217; left(2, 1); left(0, 40); map_off_calls = 0;
    memset((void *)&LO, 0x11, sizeof LO);
    fight_starts(); printf("the fight: before at rest %d gone begun %d at GO! %d map %d (off %d times) pages %d", REST(BF), lost_begun(), at_go, map_on, map_off_calls, pages_kept);
    net_gone_check(5, 0); printf("; then"); net_gone_check(6, 0); printf(" nobody\n");
    LO.net_gone_after[2] = 60; LO.net_gone_shown[2] = 1; left(0, 900); fight_ends(); left(0, 901);
    printf("\nafter it: gone kept %u %d, LEFT heard at %u\n", LO.net_gone_after[2], LO.net_gone_shown[2], LO.net_left_heard_frame[0]);

    /* this game itself was given up on */
    set_up(); left(1, 1); fight_starts(); net_gone_check(1, 0); printf("; given up on by the host: after %u LEFT %d\n", LO.net_gone_after[2], LO.net_left_heard_frame[0] != 0); fight_ends();

    /* a fight with no set-up of its own */
    fight_starts(); net_gone_check(1, 0); printf("no set-up: at GO! %d gone begun %d\n", at_go, LO.net_pre_left_pending == 0 && !LO.net_self_cut); fight_ends();

    /* a tie and its sudden death */
    sd_hold_arm(3600); printf("a tie: held %d from %u left %d points %lld before %d\n", rb_sd_hold_now(), TH.sd_lf0, TH.sd_left, TH.sd_points, before_begun());
    lf = 3650; sd_hold_frame(&cpu); lf = 3800; before_used(); BF.pre_frames = 200; fight_starts();
    printf("the sudden death: tie at rest %d before at rest %d at GO! %d map %d\n", REST(TH), REST(BF), at_go, map_on); fight_ends();

    /* ... with a player lost before it, shown already, and one who left at its very end, not shown yet: both stay gone, the next match begins clean */
    LO.net_gone_after[0] = 60; LO.net_gone_why[0] = "quiet"; LO.net_gone_shown[0] = 1; LO.net_self_cut = 1; LO.net_left_heard_frame[0] = 60;
    LO.net_gone_after[2] = 3590; LO.net_gone_why[2] = "left"; LO.net_gone_dump_late[2] = 1;
    sd_hold_arm(3600); fight_starts(); clock_ms += 31000; net_gone_last_check = 0; net_gone_check(20, 0);
    printf("a sudden death alone: gone %u %u (%s %s) shown %d %d report owed %d %d cut off %d LEFT %u", LO.net_gone_after[0], LO.net_gone_after[2], LO.net_lost_before[0], LO.net_lost_before[2],
           LO.net_gone_shown[0], LO.net_gone_shown[2], LO.net_gone_dump_late[0], LO.net_gone_dump_late[2], LO.net_self_cut, LO.net_left_heard_frame[0]);
    net_gone_check(32, 0); printf(" then shown %d\n", LO.net_gone_shown[2]); fight_ends();
    fight_starts(); printf("the next match: gone begun %d\n", lost_begun()); fight_ends();

    /* ... and a tie with none: another game leaves; the wait runs out with the copy of memory not given back; a new set-up */
    sd_hold_arm(10); fight_kept = 1; before_used(); left(2, 700); printf("left %d", TH.sd_left); sd_hold_frame(&cpu);
    printf(": tie at rest %d before at rest %d map %d pages %d dropped %d countdown %ld\n", REST(TH), REST(BF), map_on, pages_kept, dropped, net_countdown);
    drop_on = 0; sd_hold_arm(10); fight_kept = 1; before_used(); lf = 609; sd_hold_frame(&cpu); printf("held %d", TH.sd_holding); lf = 610; sd_hold_frame(&cpu);
    printf(": tie at rest %d before at rest %d map %d\n", REST(TH), REST(BF), map_on);
    fight_starts(); printf("the fight after: at GO! %d\n", at_go); fight_ends();

    /* the results: begun with the first frame after a fight, whatever the last ones left */
    net_results_frame(&cpu); printf("results %d", after_begun());
    mode = 1; net_results_frame(&cpu); printf(" on %ld", AF.net_results);
    clock_ms += 600; AF.net_menu_mine = 1; net_results_frame(&cpu); press(0); press(2); printf(" A %lx", AF.net_results_a);
    found_at = 3; net_results_frame(&cpu); printf(" looked %d", looked); for (int i = 0; i < 130; i++) { press(0); press(2); net_results_frame(&cpu); } printf(" then %d: count %u asked %u done %d", looked, count, asked, AF.done);
    mode = 0; net_results_frame(&cpu); printf(" off %ld ended %d\n", AF.net_results, AF.ended);
    AF.net_results = 1; set_up(); printf("a set-up: after at rest %d\n", REST(AF)); fight_starts(); fight_ends();
    AF.net_menu_mine = 1; net_results_frame(&cpu); printf("the next results %d", after_begun());
    mode = 1; looked = 0; found_at = 1; count = 600; net_results_frame(&cpu); clock_ms += 600; AF.net_menu_mine = 1; net_results_frame(&cpu); press(0); press(2); net_results_frame(&cpu);
    printf(" count %u looked %d\n", count, looked);
    after_used(); mode = 0; fight_starts(); fight_ends(); net_results_frame(&cpu); printf("no set-up between: results %d\n", after_begun());

    /* what writes to one at rest is said as it begins */
    fprintf(stderr, "WRITTEN\n");
    BF.pre_waits = 1; set_up(); AF.cnt0 = 0x0101; fight_starts(); fight_ends(); net_results_frame(&cpu); TH.sd_points = 1; sd_hold_arm(5);
    printf("written: before %d after %d tie %lld\n", before_begun(), after_begun(), TH.sd_points);
    return 0;
}
'''

EXPECTED = '''at first: before 1 gone 1 tie 1 after 1
a set-up 1, countdown 1, says it is there at once 1
used: map 1 pages 1; another set-up 1: map 0 pages 0
the fight: before at rest 1 gone begun 1 at GO! 3 map 1 (off 0 times) pages 1 mark 2 after 1; then nobody
 mark 0 after 900
after it: gone kept 60 1, LEFT heard at 901
 cut off; given up on by the host: after 0 LEFT 0
no set-up: at GO! 0 gone begun 1
a tie: held 1 from 3600 left 0 points 0 before 1
the sudden death: tie at rest 1 before at rest 1 at GO! 3 map 1
a sudden death alone: gone 1 1 (quiet left) shown 1 0 report owed 0 1 cut off 1 LEFT 0 then shown 1
the next match: gone begun 1
left 1: tie at rest 1 before at rest 1 map 0 pages 0 dropped 1 countdown 0
held 1: tie at rest 1 before at rest 1 map 0
the fight after: at GO! 0
results 1 on 1 A 7 looked 1 then 3: count 60 asked 5 done 1 off 0 ended 1
a set-up: after at rest 1
the next results 1 count 60 looked 1
no set-up between: results 1
written: before 1 after 1 tie 0'''


def part(begin, end):
    """from the line that begins so through the line that does"""
    a = CORE.index('\n' + begin) + 1
    return CORE[a:CORE.index('\n', CORE.index('\n' + end, a) + 1) + 1]


def f(head):
    return function(CORE, '\n' + head)[1:]


def set_up():
    a = CORE.index('        net_countdown = 1;\n        net_pre_reset();')
    return CORE[a:CORE.index('\n    }\n', a) + 1]


def program():
    parts = {'ENGINE': (ROOT / 'engine').as_posix(), 'TIE': f('static void rest_look(') + rb_code.tie_hold(),
             'AFTER': part('typedef struct AfterFight {', 'static AfterFight AF;') + f('static void after_clear('),
             'LOST': part('typedef struct LostPlayers {', 'static LostPlayers LO;'), 'BEFORE': part('typedef struct BeforeFight {', 'static BeforeFight BF;'),
             'SM': f('static void sm_pre_count(') + f('static void sm_pre_reset(') + f('static void sm_pre_step('),
             'DCD': f('static void dcd_pre_start(void) {') + f('static void dcd_pre_fight(int deferred) {') + f('static void dcd_pre_drop(const char *why) {'),
             'BEGIN_BEFORE': f('static void before_over(') + f('static void net_pre_reset('), 'KEEPALIVE': f('static void net_load_keepalive('),
             'GONE_RESET': f('static void net_gone_reset(int same_match) {'), 'LEFT_TAKE': f('static int net_left_take(const u8 *buf, int len) {'), 'GONE_CHECK': f('static void net_gone_check(u32 key, double waited_ms) {'),
             'HOLD': 'int rb_sd_hold_now(void) { return TH.sd_holding; }\n' + f('static void sd_hold_arm(u32 over_at) {') + f('static void match_decided(const char *why) {') + f('static void sd_hold_end(const char *why) {')
             + f('static void sd_hold_frame(Cpu *c) {') + f('static void sd_hold_fight(void) {'),
             'SKIP': f('static void results_skip('), 'RESULTS': f('static void after_begin(') + f('static void net_results_frame('), 'MENU_TAKE': f('static int net_menu_take(const u8 *buf, int len) {'),
             'SET_UP': set_up()}
    return re.sub(r'@@(\w+)@@', lambda m: parts[m[1]], PROGRAM)


class AroundFight(unittest.TestCase):
    @unittest.skipUnless(rb_code.HAVE, rb_code.NEEDS)
    def test_their_lifetimes(self):
        self.maxDiff = None
        with tempfile.TemporaryDirectory() as folder:
            built, exe = rb_code.build(program(), folder, 'around')
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(ran.stdout.splitlines(), EXPECTED.splitlines(), ran.stderr)
        before, written = ran.stderr.split('WRITTEN\n')
        self.assertNotIn('while it was at rest', before)   # (never said where nothing wrote)
        self.assertEqual(re.findall(r'(\d+) bytes of (.*?) were written while it was at rest', written),
                         [('1', 'the frames before a fight'), ('2', 'what follows a fight'), ('1', 'the wait for a sudden death')])
        self.assertEqual(re.findall(r'GO! at frame (\d+) since the set-up \(logic frames (\d+)\)', before), [('473', '216'), ('200', '0')])   # (the two that had one)
        self.assertEqual(re.findall(r'a fight again at logic frame (\d+) \((\d+) after the last one.s end, (\d+) frames\)', before), [('3800', '200', '1'), ('3800', '200', '0')])

    def test_each_ends_in_one_place(self):
        """One cleared by hand elsewhere is one that somebody could forget."""
        for v, kind in (('BF', 'BeforeFight'), ('LO', 'LostPlayers'), ('TH', 'TieHold')):
            self.assertEqual(len(re.findall(r'memset\((?:\(void \*\))?&%s,' % v, CORE)), 1, v)
            self.assertEqual(re.findall(r'(?<!static %s )\b%s\s*=[^=]' % (kind, v), CORE), [], v)
        calls = {'tie_clear': 3, 'after_clear': 2, 'after_begin': 1, 'before_over': 3, 'net_pre_reset': 2, 'net_gone_reset': 1}
        for name, n in calls.items():
            self.assertEqual(len(re.findall(r'(?<!static void )\b%s\((?!void\))' % name, re.sub(r'/\*.*?\*/', '', CORE, flags=re.S))), n, name)

    def test_the_fight_takes_over_first(self):
        """The state map and the pages kept are the fight's before the frames before it end."""
        point = function(CORE, 'static void safe_point(Cpu *c, uintptr_t sp) {\n    S.points++;')
        self.assertLess(point.index('rb_state_map_fight(1);'), point.index('net_gone_reset(sudden_death);'))
        self.assertLess(point.index('dcd_pre_fight(1);'), point.index('net_gone_reset(sudden_death);'))
        self.assertLess(point.index('int sudden_death = TH.sd_holding;\n        if (sudden_death) sd_hold_fight();'), point.index('net_gone_reset(sudden_death);'))

    def test_rollback_is_told_who_was_gone(self):
        """rb_net's own record begins anew with each fight: a sudden death's is told at once, before anything waits for a pad."""
        reset = CORE.index('        rbn_reset(net_mode == 2 ? net_n : 2')
        told = CORE.index('if (LO.net_lost_before[p]) rbn_gone(p, 0, 0);', reset)
        self.assertNotIn(';', re.sub(r'/\*.*?\*/|for \([^)]*\)', '', CORE[CORE.index('\n', reset):told], flags=re.S))
        self.assertIn('|| LO.net_lost_before[p]) return;', f('static void net_gone_mark('))   # (and nobody calls them gone again)

    def test_what_the_pad_threads_read(self):
        """Written with Interlocked, all through the file; the results off before the presses go."""
        code = re.sub(r'/\*.*?\*/', '', CORE, flags=re.S)
        self.assertEqual(re.findall(r'AF\.net_(?:results|menu_mine|menu_remote\[\w+\]|results_a)\s*(?:[|&+-]?=[^=]|\+\+|--)', code), [])
        clear = f('static void after_clear(')
        self.assertLess(clear.index('&AF.net_results, 0'), clear.index('&AF.net_menu_mine, 0'))
        first = part('typedef struct AfterFight {', 'static AfterFight AF;')
        for name in ('net_results;', 'net_menu_mine;', 'net_menu_remote[8];', 'net_results_a;'):   # (the plain clear begins after them)
            self.assertLess(first.index(name), first.index('LONG mine_was;'))


if __name__ == '__main__':
    unittest.main()
