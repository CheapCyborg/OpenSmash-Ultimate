"""tools/repo/exits.py: the engine ends by rt_exit, but for the known list, which only shrinks."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "repo"))
import exits  # noqa: E402


class TheEngine(unittest.TestCase):
    def test_it_ends_by_rt_exit(self):
        self.assertEqual(exits.check(), [])


class TheRule(unittest.TestCase):
    def problems(self, source, known=""):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "engine", "net").mkdir(parents=True)
            Path(folder, "engine", "net", "a.c").write_text(source, encoding="utf-8")
            Path(folder, "exits.txt").write_text(known, encoding="utf-8")
            return exits.check(str(Path(folder, "engine")), str(Path(folder, "exits.txt")))

    def test_every_way_out_is_seen(self):
        for call in ("exit(1)", "_exit(1)", "ExitProcess(0)", "TerminateProcess(GetCurrentProcess(), 1)", "abort()", "__fastfail(5)", "execv(p, a)",
                     "atexit(done)", "flags = POSIX_SPAWN_SETEXEC"):
            self.assertEqual(len(self.problems(f"void f(void) {{ if (x) {call}; }}\n")), 1, call)

    def test_what_is_no_way_out(self):
        for text in ('/* exit(1) */ puts("exit(1)"); // abort()', "rt_exit(0, why);", "TerminateProcess(child.hProcess, 4);", "ExitThread(0);",
                     "on_abort(6);", "b->exit(1);"):
            self.assertEqual(self.problems(f"void f(void) {{ {text}\n}}\n"), [], text)
        self.assertEqual(self.problems("__attribute__((noreturn)) void ExitProcess(UINT code);\n"), [])

    def test_the_list_only_shrinks(self):
        two = "void f(void) { abort(); }\nvoid g(void) { abort(); }\n"
        self.assertEqual(self.problems(two, "net/a.c: abort x2   # why\n"), [])
        self.assertEqual(len(self.problems(two, "net/a.c: abort   # why\n")), 1)
        self.assertIn("shorten", self.problems(two, "net/a.c: abort x3   # why\n")[0])
        self.assertIn("shorten", self.problems("", "net/a.c: abort   # why\n")[0])

    def test_a_place_has_a_reason(self):
        with self.assertRaises(ValueError):
            self.problems("", "net/a.c: abort\n")


if __name__ == "__main__":
    unittest.main()
