"""tools/source_inventory.py: the one list of the engine's sources, which every build takes: on the real tree,
that each source has a system, and that the game's functions keep their order; then its rules on a made-up tree: a
source in a subfolder, two of one name, a platform's own, a header in a subfolder. No game files."""
from pathlib import Path
import os
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import game_dll  # noqa: E402
import source_inventory as inv  # noqa: E402

ENGINE = inv.ENGINE


def text(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class TheRealTree(unittest.TestCase):
    def test_every_build_takes_its_list_from_here(self):
        for parts in (("tools", "recomp.py"), ("tools", "linux", "build_linux.py"), ("tools", "linux", "wintest.py"),
                      ("tools", "mac", "build_mac.py"), ("tools", "build", "engine.py")):
            self.assertIn("source_inventory.sources(", text(*parts), parts)

    def test_every_source_is_in_a_program_or_left_out_with_a_reason(self):
        every = inv.files(ENGINE, inv.SOURCES)
        built = {t: inv.sources(ENGINE, t) for t in inv.TARGETS}
        for rel in every:
            for target in inv.targets_of(rel):
                self.assertTrue(rel in built[target] or inv.LEFT_OUT[target].get(rel), (rel, target))
        for target, left_out in inv.LEFT_OUT.items():
            self.assertLessEqual(set(left_out), set(every), target)   # (none listed that is gone)
        self.assertLessEqual(set(inv.OWN_FLAGS), set(built["windows"]))

    def test_no_two_objects_of_one_name(self):
        # (tools/recomp.py's and build_linux.py's objects are all in one folder, until phase B4 removes them)
        for target in ("windows", "linux"):
            names = [os.path.splitext(os.path.basename(rel))[0] for rel in inv.sources(ENGINE, target)]
            self.assertEqual(sorted(names), sorted(set(names)), target)

    def test_the_games_functions(self):
        names, addresses, exported, exporting = inv.game_functions(ENGINE)
        self.assertEqual((names, addresses, exported), game_dll.runtime_functions(ENGINE))
        self.assertTrue(names and addresses and exported)
        # by the files' names, whatever their folders: the generated wraps are nested in this order
        self.assertEqual([os.path.basename(rel) for rel in exporting], sorted(os.path.basename(rel) for rel in exporting))

    def test_no_function_of_the_games_outside_the_shared_sources(self):
        # (a platform's own source or a test with an HLE would be in no table)
        shared = set(inv.shared_sources(ENGINE))
        for rel in inv.files(ENGINE, (".c",)):
            if rel not in shared:
                self.assertIsNone(re.search(r"^HLE(_WRAP|_WRAP_EXPORT)?\(", Path(ENGINE, *rel.split("/")).read_text(encoding="utf-8"), re.M), rel)


class TheRules(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.rt = Path(self.folder.name) / "runtime"
        for rel, body in {"host.c": "HLE(nnMain)\n", "._host.c": "HLE(junk)\n", "smoke.c": "HLE(test_only)\n",
                          "rollback/session.c": "HLE_WRAP(7100001000)\nHLE_WRAP_EXPORT(late)\n", "ranked/session.c": "HLE(ranked_one)\n",
                          "ranked/rule.h": "", "ranked/policy/verdict.c": "HLE_WRAP_EXPORT(early)\n  HLE(not_at_line_start)\n",
                          "gfx/linux/window.c": "HLE(platform_only)\n", "gfx/d3d11/linux/dxvk.c": "", "gfx/d3d11/draw.c": "", "posix/win32.c": "", "macos/fiber.c": "", "macos/fiber.S": "",
                          "posix/include/windows.h": "", "posix/include/x.c": "", "gfx/vulkan.cpp": ""}.items():
            (self.rt / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.rt / rel).write_text(body, encoding="utf-8")
        self.addCleanup(self.folder.cleanup)

    def test_a_source_in_a_subfolder_is_built(self):
        self.assertEqual(inv.sources(str(self.rt), "windows"),
                         ["host.c", "gfx/vulkan.cpp", "gfx/d3d11/draw.c", "ranked/session.c", "ranked/policy/verdict.c", "rollback/session.c"])

    def test_a_platforms_own_source_is_only_its_own(self):
        self.assertIn("gfx/linux/window.c", inv.sources(str(self.rt), "linux"))
        self.assertIn("posix/win32.c", inv.sources(str(self.rt), "macos"))
        self.assertNotIn("gfx/linux/window.c", inv.sources(str(self.rt), "windows"))
        self.assertEqual(inv.targets_of("gfx/d3d11/linux/dxvk.c"), ("linux",))   # (both folders' systems)
        self.assertEqual([r for r in inv.sources(str(self.rt), "macos") if r.startswith("macos/")], ["macos/fiber.S", "macos/fiber.c"])
        for target in inv.TARGETS:
            self.assertNotIn("posix/include/x.c", inv.sources(str(self.rt), target))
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
        self.assertEqual(exporting, ["rollback/session.c", "ranked/policy/verdict.c"])   # (by name, not by folder)

    def test_a_header_in_a_subfolder_is_a_header(self):
        self.assertEqual(inv.headers(str(self.rt), "windows"), ["ranked/rule.h"])
        self.assertEqual(inv.headers(str(self.rt), "linux"), ["posix/include/windows.h", "ranked/rule.h"])
        self.assertEqual(inv.include_folders(str(self.rt), "linux"), ["posix/include", "ranked"])

    def test_a_target_that_is_none(self):
        with self.assertRaises(ValueError):
            inv.sources(str(self.rt), "switch")


if __name__ == "__main__":
    unittest.main()
