"""What a fight counted for its report (engine/rollback/hle_rb_core.c, FightCounts) begins at zero with each fight and is gone after it,
by the events of engine/core/events.h: the structure and its two subscribers are built alone with the real events. Before, each count was
cleared by a line of its own, and those without one (the pad reads) added up over every fight since the start. No game."""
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
STATE = (ROOT / 'engine/rollback/hle_rb_state.c').read_text(encoding='utf-8')
BEGIN, END = 'typedef struct FightCounts {', 'ON_EVENT(EV_FIGHT_OVER, 10, counts_over)\n'
COUNTS = CORE[CORE.index(BEGIN):CORE.index(END) + len(END)]

# (in one piece: the builder's Windows half looks in no folder of the engine's)
EVENTS = (ROOT / 'engine/core/events.h').read_text(encoding='utf-8').replace('#pragma once\n', '') + re.sub(
    r'#include "core/[^\n]*\n', '', (ROOT / 'engine/core/events.c').read_text(encoding='utf-8'))

PROGRAM = r'''
#include <windows.h>
#include <stdio.h>
#include <string.h>
typedef unsigned int u32;
@@EVENTS@@
@@COUNTS@@
static int clean(void) {   /* (every byte zero, but for the shortest round trip, which begins high) */
    FightCounts z;
    if (FC.net_rtt_min_s != 1e9) return 0;
    memcpy(&z, &FC, sizeof z); z.net_rtt_min_s = 0;
    for (size_t i = 0; i < sizeof z; i++) if (((unsigned char *)&z)[i]) return 0;
    return 1;
}
int main(void) {
    for (int fight = 1; fight <= 3; fight++) {
        memset(&FC, 0x5a, sizeof FC);   /* (whatever the menus counted) */
        event_raise(EV_FIGHT_START, NULL);
        printf("%d", clean());
        memset(&FC, 0xff, sizeof FC);   /* (the fight) */
        event_raise(EV_FIGHT_OVER, NULL);
        printf("%d", clean());
    }
    printf("\n");
    return 0;
}
'''


def function(source, head):
    at = source.index(head)
    return source[at:source.index('\n}\n', at)]


class FightCounts(unittest.TestCase):
    @unittest.skipUnless(rb_code.HAVE, rb_code.NEEDS)
    def test_each_fight_begins_and_ends_at_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            built, exe = rb_code.build(PROGRAM.replace('@@EVENTS@@', EVENTS).replace('@@COUNTS@@', COUNTS), folder, 'counts')
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            self.assertEqual(subprocess.run([exe], capture_output=True, text=True).stdout.strip(), '111111')

    def test_raised_once_around_the_fight(self):
        self.assertEqual(CORE.count('event_raise(EV_FIGHT_START'), 1)
        self.assertEqual(CORE.count('event_raise(EV_FIGHT_OVER'), 1)
        point = function(CORE, 'static void safe_point(Cpu *c, uintptr_t sp) {\n    S.points++;')
        # the counts are at zero before anything of the fight runs
        self.assertLess(point.index('S.in_fight = 1;'), point.index('event_raise(EV_FIGHT_START'))
        for after in ('online_fight_start();', 'ms_fight_start();', 'S.frames++;'):
            self.assertLess(point.index('event_raise(EV_FIGHT_START'), point.index(after), after)
        self.assertIn('S.in_fight = 0; S.over = 1;', point)
        # and the report (net_report, in savestates) is written before they go
        self.assertLess(CORE.index('        savestates(c, frame);'), CORE.index('if (S.over) { S.over = 0; event_raise(EV_FIGHT_OVER'))

    def test_none_is_cleared_elsewhere(self):
        """One cleared by hand as the fight starts is one that somebody could forget. Once a second the lines of that second are."""
        start = CORE[CORE.index('if (net_fight != S.fights || !net_got) {'):CORE.index('LOG_I(rb, "loop mode: fight starts at logic frame %u"')]
        self.assertNotRegex(start, r'\bFC\.\w+(\[\w+\])*\s*=[^=]|memset\(FC')
        self.assertEqual(len(re.findall(r'(?<!static FightCounts )\bFC\s*=[^=]', CORE)), 1)

    def test_what_the_report_takes_from_the_states(self):
        held = function(STATE, 'static void held_up_begin(const void *none) {')
        for name in ('rb_fiber_refused', 'rb_fiber_retried_ok', 'rb_save_away_waits', 'rb_save_away_refused'):
            self.assertIn(name, held)
        self.assertIn('ON_EVENT(EV_FIGHT_START, 20, held_up_begin)', STATE)


if __name__ == '__main__':
    unittest.main()
