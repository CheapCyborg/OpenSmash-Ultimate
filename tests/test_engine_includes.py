"""tools/repo/includes.py: the engine's folders include only what is below them, but for the known list, which only shrinks."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "repo"))
import includes  # noqa: E402


class TheEngine(unittest.TestCase):
    def test_its_includes_go_the_allowed_way(self):
        self.assertEqual(includes.check(), [])


class TheRule(unittest.TestCase):
    """On a made-up engine, each case with one more file."""
    def problems(self, files, breaks=""):
        with tempfile.TemporaryDirectory() as folder:
            tree = {"core/host.h": "", "kernel/kernel.h": '#include "core/host.h"\n', "game/ranked/rule.h": "", "include/engine/recomp.h": "",
                    "rollback/session.c": '#include "core/host.h"\n#include "include/engine/recomp.h"\n#include <windows.h>\n#include "overlay_font.h"\n', **files}
            for rel, text in tree.items():
                path = Path(folder, "engine", rel)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            Path(folder, "breaks.txt").write_text(breaks, encoding="utf-8")
            return includes.check(str(Path(folder, "engine")), str(Path(folder, "breaks.txt")))

    def test_down_is_allowed_through_the_folders_between(self):
        self.assertEqual(self.problems({"game/ranked/queue.c": '#include "game/ranked/rule.h"\n#include "kernel/kernel.h"\n#include "core/host.h"\n'}), [])

    def test_up_and_sideways_are_not(self):
        for file, what in (("rollback/net.c", "game/ranked/rule.h"), ("core/log.c", "kernel/kernel.h"), ("audio/mix.c", "kernel/kernel.h")):
            found = self.problems({file: f'  #  include "{what}"\n'})
            self.assertEqual(len(found), 1, file)
            self.assertIn(f'engine/{file} includes "{what}": {file.split("/")[0]}/ may not use {what.split("/")[0]}/', found[0])

    def test_a_known_one_passes_until_it_is_gone(self):
        known = "# why\n[game: phase D]\nrollback/net.c -> game/ranked/rule.h\n"
        self.assertEqual(self.problems({"rollback/net.c": '#include "game/ranked/rule.h"\n'}, known), [])
        self.assertEqual(len(self.problems({"rollback/net.c": '#include "game/ranked/rule.h"\n', "rollback/more.c": '#include "game/ranked/rule.h"\n'}, known)), 1)
        self.assertIn("take the line off", self.problems({"rollback/net.c": '#include "core/host.h"\n'}, known)[0])

    def test_no_way_round_by_spelling(self):
        for what in ("../game/ranked/rule.h", "rule.h", "core/gone.h", "../../tools/x.c"):
            self.assertIn("not a path from engine/", self.problems({"rollback/net.c": f'#include "{what}"\n'})[0], what)

    def test_a_folder_without_a_rule(self):
        self.assertIn("has no rule for", self.problems({"extras/x.c": ""})[0])


if __name__ == "__main__":
    unittest.main()
