"""tools/source_inventory.py: the one list of the runtime's sources. Held to what each build does today
(tools/recomp.py, tools/linux/build_linux.py, tools/mac/build_mac.py, tools/linux/wintest.py, read as
text: their own rules, applied here to the real runtime/), to tools/dev/runtime_compile_check.py's
table and to tools/game_dll.py's functions; then what the builds cannot do yet, on a made-up tree: a
source in a subfolder, two of one name, a platform's own, a header in a subfolder. No game files."""
from pathlib import Path
import ast
import os
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "dev"))
import game_dll  # noqa: E402
import runtime_compile_check as check  # noqa: E402
import source_inventory as inv  # noqa: E402

RUNTIME = str(ROOT / "runtime")
WINDOWS_RULE = r"(host|kernel|gpu\w*|hle\w*|ipc\w*|debug\w*|net\w*)\.c"
POSIX_RULE = r"(host|kernel|gpu\w*|hle\w*|ipc\w*|net\w*|debug_watchdog|debug_perf_session)\.c"


def text(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def top(kinds=(".c",)):
    return sorted(n for n in os.listdir(RUNTIME) if n.endswith(kinds) and not n.startswith("._"))


def assigned(source, name):
    """The value a script gives name at its top level (a literal)."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(name)


class AsTheBuildsDoToday(unittest.TestCase):
    def test_windows(self):
        # (the rule is still theirs: were it changed there, this comparison would be with an old rule)
        self.assertIn(f're.fullmatch(r"{WINDOWS_RULE}", n)', text("tools", "recomp.py"))
        self.assertIn(f're.fullmatch(r"{WINDOWS_RULE}", n)', text("tools", "linux", "wintest.py"))
        self.assertIn('os.path.join(cc.RUNTIME, "cpu_check.c")', text("tools", "recomp.py"))
        theirs = sorted([n for n in top() if re.fullmatch(WINDOWS_RULE, n)] + ["cpu_check.c"])
        self.assertEqual(sorted(inv.sources(RUNTIME, "windows")), theirs)

    def test_linux(self):
        build = text("tools", "linux", "build_linux.py")
        self.assertIn(f're.fullmatch(r"{POSIX_RULE}", n)', build)
        self.assertIn('if n.endswith((".c", ".cpp"))]', build)
        self.assertIn('os.path.join(RUNTIME, "cpu_check.c")', build)
        own = sorted(n for n in os.listdir(os.path.join(RUNTIME, "linux")) if n.endswith((".c", ".cpp")))
        theirs = sorted([n for n in top() if re.fullmatch(POSIX_RULE, n)] + ["cpu_check.c"] + [f"linux/{n}" for n in own])
        self.assertEqual(sorted(inv.sources(RUNTIME, "linux")), theirs)

    def test_macos(self):
        build = text("tools", "mac", "build_mac.py")
        self.assertEqual(assigned(build, "RUNTIME_PATTERN"), POSIX_RULE)
        left_out, linux, kinds = (assigned(build, n) for n in ("RUNTIME_LEFT_OUT", "LINUX_PARTS", "MAC_SOURCES"))
        own = sorted(n for n in os.listdir(os.path.join(RUNTIME, "macos")) if n.endswith(tuple(kinds)) and not n.startswith("._"))
        theirs = sorted([n for n in top() if re.fullmatch(POSIX_RULE, n) and n not in left_out]
                        + [f"linux/{n}" for n in linux] + [f"macos/{n}" for n in own])
        self.assertEqual(sorted(inv.sources(RUNTIME, "macos")), theirs)

    def test_the_checks_table(self):
        self.assertEqual(inv.LEFT_OUT, check.LEFT_OUT)
        self.assertEqual(inv.TESTS, check.TESTS)
        self.assertEqual(inv.SOURCES, check.SOURCES)
        self.assertEqual(inv.files(RUNTIME, inv.SOURCES), check.runtime_sources(RUNTIME))
        self.assertEqual({t: tuple(f for f in folders if f != "windows") for t, folders in inv.TARGET_FOLDERS.items()}, check.PLATFORMS)

    def test_every_source_is_in_a_program_or_left_out_with_a_reason(self):
        every = set(inv.files(RUNTIME, inv.SOURCES))
        for target in inv.TARGETS:
            mine = set(inv.sources(RUNTIME, target))
            others = {rel for rel in every if inv.platform_of(rel) not in (None,) + inv.TARGET_FOLDERS[target]}
            self.assertEqual(every - mine - others, set(inv.LEFT_OUT[target]), target)
            self.assertLessEqual(set(inv.LEFT_OUT[target]), every, target)   # (none listed that is gone)

    def test_the_games_functions(self):
        names, addresses, exported, exporting = inv.game_functions(RUNTIME)
        self.assertEqual((names, addresses, exported), game_dll.runtime_functions(RUNTIME))
        self.assertTrue(names and addresses and exported)
        # the order tools/recomp.py runtime_wraps numbers the exported wraps in: its files' names'
        theirs = [n for n in top() if inv.HLE_WRAP_EXPORT.search(text("runtime", n))]
        self.assertEqual(exporting, theirs)

    def test_no_function_of_the_games_outside_the_shared_sources(self):
        # (a platform's own source or a test with an HLE would be in no table today, and in ours neither)
        shared = set(inv.shared_sources(RUNTIME))
        for rel in inv.files(RUNTIME, (".c",)):
            if rel not in shared:
                self.assertIsNone(re.search(r"^HLE(_WRAP|_WRAP_EXPORT)?\(", text("runtime", *rel.split("/")), re.M), rel)

    def test_headers(self):
        mine = inv.headers(RUNTIME)
        self.assertLessEqual({n for n in top((".h",))}, set(mine))   # (all the builds' digests cover today, and more)
        for rel in ("linux/include/windows.h", "linux/dxvk_cache.h", "hde/hde64.h"):
            self.assertIn(rel, mine)   # (a change to these compiles nothing again today: tools/recomp.py's digest is the top's)
        self.assertNotIn("macos/gpu_metal.h", inv.headers(RUNTIME, "linux"))
        self.assertIn("", inv.include_folders(RUNTIME, "windows"))


class WhatTheBuildsCannotDoYet(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.rt = Path(self.folder.name) / "runtime"
        for rel, body in {"host.c": "HLE(nnMain)\n", "._host.c": "HLE(junk)\n", "smoke.c": "HLE(test_only)\n",
                          "rollback/session.c": "HLE_WRAP(7100001000)\nHLE_WRAP_EXPORT(late)\n", "ranked/session.c": "HLE(ranked_one)\n",
                          "ranked/rule.h": "", "ranked/policy/verdict.c": "HLE_WRAP_EXPORT(early)\n  HLE(not_at_line_start)\n",
                          "gfx/linux/window.c": "HLE(platform_only)\n", "macos/fiber.c": "", "macos/fiber.S": "",
                          "linux/include/windows.h": "", "linux/include/x.c": "", "gfx/vulkan.cpp": ""}.items():
            (self.rt / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.rt / rel).write_text(body, encoding="utf-8")
        self.addCleanup(self.folder.cleanup)

    def test_a_source_in_a_subfolder_is_built(self):
        self.assertEqual(inv.sources(str(self.rt), "windows"),
                         ["host.c", "gfx/vulkan.cpp", "ranked/session.c", "ranked/policy/verdict.c", "rollback/session.c"])

    def test_a_platforms_own_source_is_only_its_own(self):
        self.assertIn("gfx/linux/window.c", inv.sources(str(self.rt), "linux"))
        self.assertIn("gfx/linux/window.c", inv.sources(str(self.rt), "macos"))   # (macOS takes the linux folders: TARGET_FOLDERS)
        self.assertNotIn("gfx/linux/window.c", inv.sources(str(self.rt), "windows"))
        self.assertEqual([r for r in inv.sources(str(self.rt), "macos") if r.startswith("macos/")], ["macos/fiber.S", "macos/fiber.c"])
        for target in inv.TARGETS:
            self.assertNotIn("linux/include/x.c", inv.sources(str(self.rt), target))
            self.assertNotIn("smoke.c", inv.sources(str(self.rt), target))

    def test_two_sources_of_one_name_have_two_objects(self):
        objects = inv.objects(inv.sources(str(self.rt), "macos"))
        self.assertEqual(objects["ranked/session.c"], "ranked/session.o")
        self.assertEqual(objects["rollback/session.c"], "rollback/session.o")
        self.assertEqual((objects["macos/fiber.c"], objects["macos/fiber.S"]), ("macos/fiber_c.o", "macos/fiber_S.o"))
        self.assertEqual(len(set(objects.values())), len(objects))
        self.assertEqual(inv.objects(["host.c"], ".obj"), {"host.c": "host.obj"})

    def test_a_function_in_a_subfolder_is_the_games(self):
        names, addresses, exported, exporting = inv.game_functions(str(self.rt))
        self.assertEqual(names, ["nnMain", "ranked_one"])   # (not the test's, the platform's own, ._*'s or one not at a line's start)
        self.assertEqual(addresses, [0x7100001000])
        self.assertEqual(exported, ["early", "late"])
        self.assertEqual(exporting, ["ranked/policy/verdict.c", "rollback/session.c"])

    def test_a_header_in_a_subfolder_is_a_header(self):
        self.assertEqual(inv.headers(str(self.rt), "windows"), ["ranked/rule.h"])
        self.assertEqual(inv.headers(str(self.rt), "linux"), ["linux/include/windows.h", "ranked/rule.h"])
        self.assertEqual(inv.include_folders(str(self.rt), "linux"), ["linux/include", "ranked"])

    def test_a_target_that_is_none(self):
        with self.assertRaises(ValueError):
            inv.sources(str(self.rt), "switch")


if __name__ == "__main__":
    unittest.main()
