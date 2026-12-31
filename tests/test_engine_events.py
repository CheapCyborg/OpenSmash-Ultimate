"""The engine's events (engine/core/events.h): through tools/dev/eventtest.c, and tools/repo/events.py, by which no file outside
engine/game/ names what a feature defines, subscribers of an event have orders of their own, and no event is without a use."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "repo"))
import events  # noqa: E402
import test_frame_hooks as c_test  # noqa: E402   (the compiler, and how a C test is built)


class TheEngine(unittest.TestCase):
    def test_core_systems_name_no_feature(self):
        self.assertEqual(events.check(), [])


@unittest.skipUnless(c_test.HAVE, c_test.WHY)
class TheEvents(unittest.TestCase):
    def test_checks(self):
        with tempfile.TemporaryDirectory() as out:
            cmd, exe = c_test.build(out)
            cmd = [part.replace("framehooktest", "eventtest") for part in cmd]
            exe = exe.replace("framehooktest", "eventtest")
            if os.name != "nt":   # (its threads: the platform layer, as the game's own build has)
                layer = ["engine/platform/posix/win32.c"]
                layer += ["engine/platform/macos/memory.c", "engine/platform/macos/platform.c"] if sys.platform == "darwin" else []
                cmd = [part for part in cmd if part not in ("-Wall", "-Werror")]   # (the layer is built with -w elsewhere)
                cmd[-2:-2] = ["-w", *(str(ROOT / file) for file in layer), "-lpthread", "-lm"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, "eventtest.c did not build:\n" + r.stdout + r.stderr)
            r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertRegex(r.stdout, r"^\d+ checks, 0 failed\n$")


class TheRule(unittest.TestCase):
    """On a made-up engine: one feature, and one system."""
    FEATURE = ("int ranked_on;\nvoid ranked_start(void) {\n    ranked_on = 1;\n}\nstatic int own(void) { return 1; }\n"
               "static void begin(const void *none) { ranked_start(); }\nON_EVENT(EV_START, 10, begin)\n")
    LIST = "typedef enum Event {\n    EV_START,   /* EV_OLD is no more */\n    EVENTS\n} Event;\n"

    def problems(self, system, feature=FEATURE, listed=LIST):
        with tempfile.TemporaryDirectory() as folder:
            for rel, text in {"core/events.h": listed, "core/host.c": system, "game/ranked.c": feature}.items():
                Path(folder, rel).parent.mkdir(exist_ok=True)
                Path(folder, rel).write_text(text, encoding="utf-8")
            return events.check(folder)

    def test_an_event_names_nobody(self):
        self.assertEqual(self.problems("void go(void) { event_raise(EV_START, 0); }   /* ranked_start() listens */\n"), [])

    def test_a_call_or_a_variable_declared_by_hand_is_seen(self):
        for line in ("void ranked_start(void); void f(void) { ranked_start(); }", "extern int ranked_on; int f(void) { return ranked_on; }"):
            found = self.problems(f"void go(void) {{ event_raise(EV_START, 0); }}\n{line}\n")
            self.assertEqual(len(found), 1, line)
            self.assertIn("engine/core/host.c:2: names ranked_", found[0])

    def test_what_is_no_feature_s_name(self):
        for line in ("static int own(void) { return 2; }", 'const char *s = "ranked_start";', "int f(S *s) { return s->ranked_on + s->x.ranked_on; }",
                     "void ranked_start(void) {\n}"):   # (the last: this file's own, for another system)
            self.assertEqual(self.problems(f"void go(void) {{ event_raise(EV_START, 0); }}\n{line}\n"), [], line)

    def test_two_of_the_same_order(self):
        twice = self.FEATURE + "static void more(const void *none) { }\nON_EVENT(EV_START, 10, more)\n"
        self.assertIn("the same order, 10", self.problems("void go(void) { event_raise(EV_START, 0); }\n", twice)[0])

    def test_an_event_without_a_use(self):
        self.assertEqual(self.problems(""), ["EV_START: nothing raises it"])
        more = self.LIST.replace("    EVENTS", "    EV_LOST,\n    EVENTS")
        self.assertEqual(self.problems("void go(void) { event_raise(EV_START, 0); }\n", listed=more), ["EV_LOST: nothing raises it", "EV_LOST: nothing subscribes to it"])


if __name__ == "__main__":
    unittest.main()
