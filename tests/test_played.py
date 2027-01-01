"""The runner of the tests that play the game (tools/build/played.py, tools/build/menus.py), without the game: which files it refuses, how
it judges a run's log, and that what was not reached is no pass. The files of tests/play/ themselves are read too."""
from pathlib import Path
import os
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build import menus, played  # noqa: E402

AREAS = {"area": {"title": {"about": "", "kinds": ["menus"]}, "end": {"about": "", "kinds": ["fights", "whole"]}}, "fault": {"late": {"about": "", "kinds": ["fights"]}}}
STEP = '[[step]]\nscreen = "TitleScene"\npress = ["A"]\nto = "MainMenuScene"\n'
MENU = 'covers = ["title"]\n' + STEP + "[expect]\ncloses = true\n"
FIGHT = 'covers = ["end"]\n[match]\nfighters = ["mario", "fox"]\n[run]\nmatches = 3\n[expect]\nsame_fight = true\n'


def read(name, text):
    return played.read(name, text, AREAS)


class Files(unittest.TestCase):
    def refused(self, name, text, why):
        with self.assertRaisesRegex(played.Failed, why):
            read(name, text)

    def test_ours_are_right_and_none_is_empty(self):
        names = played.find([])
        self.assertTrue({n.split("/")[0] for n in names} >= {"menus", "fights", "whole"})
        for n in names:
            played.read(n)

    def test_what_skips_nothing_cannot_ask_for_a_shortcut(self):
        for kind in ("menus", "whole"):
            text = MENU.replace("title", "title" if kind == "menus" else "end", 1)
            read(f"{kind}/x", text)
            self.refused(f"{kind}/x", text + '[match]\nfighters = ["mario", "fox"]\n', "skips nothing")
            self.refused(f"{kind}/x", text + "[run]\nrollback = true\n", "tested in fights")
            self.refused(f"{kind}/x", text + "[run]\nmenus = false\n", "always goes through the menus")
            self.assertNotIn("SSBU_SHORTCUT", played.environment(read(f"{kind}/x", text), "."))

    def test_a_fight_goes_straight_there_unless_it_says_otherwise(self):
        with tempfile.TemporaryDirectory() as d:
            env = played.environment(read("fights/x", FIGHT), d)
            self.assertEqual((env["SSBU_SHORTCUT"], env["SSBU_SEQ"]), ("fight", "@over:1 60 @untilmark:match:2:A/60/6 @over:2 60 @untilmark:match:3:A/60/6 @over:3"))
            env = played.environment(read("fights/x", FIGHT.replace("[run]", "[run]\nmenus = true")), d)
            self.assertNotIn("SSBU_SHORTCUT", env)
            self.assertIn("screen:CharaSelectScene", env["SSBU_SEQ"])
        self.refused("fights/x", FIGHT.replace("same_fight", "same_as_shortcut"), "picked by hand")

    def test_a_fight_has_no_steps(self):
        read("fights/x", FIGHT)
        self.refused("fights/x", FIGHT + STEP, "has no steps")

    def test_mistakes_are_said(self):
        self.refused("other/x", MENU, "the folder is the kind")
        self.refused("menus/x", MENU.replace("closes", "closed"), "'closed' is not known")
        self.refused("menus/x", MENU.replace("true", "1"), "is to be a bool")
        self.refused("menus/x", MENU.replace('press = ["A"]\n', ""), "there is none")
        self.refused("menus/x", 'covers = ["title"]\n' + STEP, "could not fail")
        self.refused("menus/x", MENU.replace("title", "end", 1), "does not have for menus/")
        self.refused("menus/x", MENU.replace('covers = ["title"]\n', ""), "'covers' names")

    def test_gaps(self):
        have = [read("menus/x", MENU)]
        self.assertEqual([(n, k) for n, k, _ in played.gaps(have, AREAS)], [("end", "fights"), ("end", "whole"), ("late", "fights")])


class Presses(unittest.TestCase):
    def test_a_step_waits_for_its_screen_and_repeats_its_last_press(self):
        s = played.sequence([{"screen": "StageSelectScene", "ready": True, "wait": 5, "press": ["SRIGHT/25", "A"], "to": "CharaSelectScene"}])
        self.assertEqual(s, "@screen:StageSelectScene @draws:300-450/30 5 30:SRIGHT/25!screen:CharaSelectScene 30 @untilmark:screen:CharaSelectScene:A/90/8")
        self.assertIn("@untilmark:over:1:SRIGHT/260/200", played.sequence([{"mark": "fight:1", "press": ["SRIGHT/200"], "to": "over:1", "again": 260}]))

    def test_no_press_on_the_way_to_a_match_outlives_its_set_up(self):
        one, two = menus.to_fights(3, True)
        for seq in (one, two):
            for step in seq.split():
                if ":" in step and step[0] != "@":
                    self.assertRegex(step, r"!match:\d$")
            self.assertTrue(all(len(s) < 64 for s in seq.split()))
        self.assertIsNone(menus.to_fights(3)[1])
        self.assertLess(len(menus.to_fights(20, True)[0].split()), 2048)


class Judging(unittest.TestCase):
    LOG = ["[seq] screen TitleScene", "[seq] screen MainMenuScene", "[seq] screen CharaSelectScene",
           "[fight] match 1 set up: stage 154b5c4392 form 0", "[fight] match 1 set up: player 1 mario 0edaf3c863 colour 0 human",
           "[fight] match 1 set up: player 2 fox 0c00000000 colour 0 cpu", "[seq] mark over:1"]

    def run_of(self, **more):
        return {"log": self.LOG, "folder": "", "sizes": [], "closed": 0, "test": {}, **more}

    def test_screens_in_their_order(self):
        self.assertIsNone(played.check_screens(["TitleScene", "CharaSelectScene"], self.run_of()))
        self.assertIn("did not come", played.check_screens(["CharaSelectScene", "TitleScene"], self.run_of()))

    def test_who_fought_is_what_the_game_set_up(self):
        self.assertIsNone(played.check_fighters(["mario", "fox"], self.run_of()))
        self.assertIsNone(played.check_fighters(["mario", "*"], self.run_of()))
        self.assertIn("not", played.check_fighters(["fox", "mario"], self.run_of()))
        self.assertIn("no match", played.check_fighters(["mario", "fox"], self.run_of(log=[])))
        self.assertIsNone(played.check_stage("battle_field", self.run_of()))
        self.assertIn("another stage", played.check_stage("end", self.run_of()))

    def fight_log(self, *fights):
        out = []
        for f in fights:
            out += [f"F {n} e {e} st {st} dmg 0 H {len(out):x}\n" for n, st in enumerate(f, 1) for e in (0, 1)]
        return "".join(out)

    def same(self, *fights, matches=2):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "fight.txt"), "w") as f:
                f.write(self.fight_log(*fights))
            return played.check_same_fight(True, self.run_of(folder=d, test={"match": {}, "run": {"matches": matches}}))

    def test_the_same_fight(self):
        self.assertIsNone(self.same("1234", "1234"))
        self.assertIn("match 2 differs from the first at frame 3", self.same("1234", "1254"))
        self.assertIn("lines", self.same("1234", "123"))
        self.assertIn("1 fights to compare", self.same("1234"))
        self.assertIn("2 fights to compare, not 3", self.same("1234", "1234", matches=3))

    def test_growth_leaves_out_what_the_first_matches_load(self):
        sizes = [{"mb": mb, "handles": 700} for mb in (3000, 3900, 4400, 4600, 4700, 4700, 4700, 4750, 4700, 4700)]
        self.assertIsNone(played.CHECKS["growth_mb"][1](20, self.run_of(sizes=sizes)))
        leak = [{"mb": 3000 + 40 * i, "handles": 700 + 2 * i} for i in range(20)]
        self.assertIn("grew by", played.CHECKS["growth_mb"][1](60, self.run_of(sizes=leak)))
        self.assertIn("grew by", played.CHECKS["growth_handles"][1](3, self.run_of(sizes=leak)))
        self.assertIn("too few", played.CHECKS["growth_mb"][1](60, self.run_of(sizes=leak[:3])))

    def test_rollback_that_did_nothing_is_no_pass(self):
        self.assertIn("was not tested", played.check_rolled_back(1, self.run_of()))
        self.assertIn("refused", played.check_refused(0, self.run_of(log=["[rb] net mode: ROLLBACK IMPOSSIBLE: a wrong guess"])))

    def test_not_reached_is_neither_passed_nor_failed(self):
        test = {"expect": {"closes": True}}
        self.assertEqual(played.judge(test, self.run_of(), True, None, False)["result"], played.PASSED)
        r = played.judge(test, self.run_of(), False, "nothing new for 60 s", False)
        self.assertEqual((r["result"], r["why"]), (played.NOT_THERE, ["nothing new for 60 s, on CharaSelectScene"]))
        self.assertEqual(played.judge(test, self.run_of(), False, "the game ended", True)["result"], played.FAILED)
        self.assertEqual(played.judge(test, self.run_of(closed=None), True, None, False)["result"], played.FAILED)

    def test_a_game_that_died_after_the_last_press_is_no_pass(self):
        self.assertEqual(played.judge({"expect": {"fighters": ["mario", "fox"]}}, self.run_of(closed=None), True, None, True)["result"], played.FAILED)

    def test_a_fight_file_s_own_fighters_are_looked_at(self):
        test = {"match": {"fighters": ["mario", "fox"]}, "expect": {"matches": 1}}
        self.assertEqual(played.judge(test, self.run_of(), True, None, False)["result"], played.PASSED)
        for other in ({"fighters": ["mario", "donkey"]}, {"fighters": ["mario", "fox"], "stage": "end"}):
            self.assertEqual(played.judge({**test, "match": other}, self.run_of(), True, None, False)["result"], played.FAILED)


class ByHandAndByShortcut(unittest.TestCase):
    """What whole/by-hand-or-shortcut compares: it is no pass when the second game played something else, or less."""
    LOG = Judging.LOG[:3] + ["[fight] match 1 set up: stage 154b5c4392 form 0", "[fight] match 1 set up: player 1 diddy 0e4b869623 colour 3 human",
                             "[fight] match 1 set up: player 2 ken 0c684f1e72 colour 0 cpu"]

    def test_the_picked_match_as_a_line(self):
        self.assertEqual(played.by_hand({"log": self.LOG}), "stage=battle_field,p1=diddy,p1=human,c1=3,p2=ken,p2=cpu,c2=0\n")

    def compare(self, a, b, log=None):
        with tempfile.TemporaryDirectory() as d:
            runs = []
            for name, frames in (("a", a), ("b", b)):
                os.makedirs(os.path.join(d, name))
                with open(os.path.join(d, name, "fight.txt"), "w") as f:
                    f.writelines(f"F {n} e {e} st {st} dmg 0 H {n:x}\n" for n, st in enumerate(frames, 1) for e in (0, 1))
                runs.append({"folder": os.path.join(d, name), "log": self.LOG})
            runs[1]["log"] = log or self.LOG
            return played.check_as_by_hand(*runs)

    def test_compared(self):
        full = [1] * 9000
        self.assertIsNone(self.compare(full, full))
        self.assertIn("from frame 7000", self.compare(full, full[:6999] + [2] + full[7000:]))
        self.assertIn("lines to compare", self.compare(full, full[:5000]))
        self.assertIn("lines to compare", self.compare(full[:100], full[:100]))
        self.assertIn("missing", self.compare(full, []))
        self.assertIn("another match", self.compare(full, full, [line.replace("ken 0c684f1e72", "fox 0c6eacd0fa") for line in self.LOG]))


class Shared(unittest.TestCase):
    def test_the_tools_take_the_shared_presses(self):
        """(a shared piece used without its import shows only when the game is started)"""
        import ast
        for path in ("tools/build/play.py", "tools/build/bench.py", "tools/build/played.py", "tools/dev/rb_bench.py", "tools/dev/stutter_run.py",
                     "tools/dev/relay_pair.py", "tools/dev/pipeline_sweep.py", "tools/dev/occ_linux_check.py"):
            tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
            used = any(isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "menus" for n in ast.walk(tree))
            there = any(isinstance(n, ast.ImportFrom) and any(a.name == "menus" for a in n.names) for n in ast.walk(tree))
            self.assertTrue(used and there, path)


if __name__ == "__main__":
    unittest.main()
