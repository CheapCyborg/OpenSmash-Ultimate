"""The runner of the tests that play the game (tools/build/played.py, tools/build/menus.py), without the game: which files it refuses, how
it judges a run's log, and that what was not reached is no pass. The files of tests/play/ themselves are read too."""
from pathlib import Path
import os
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build import menus, pair, played  # noqa: E402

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
        self.assertTrue({n.split("/")[0] for n in names} >= {"menus", "fights", "whole", "pairs"})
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

    def test_the_keyboard_s_handles_are_no_growth_and_a_leak_is(self):
        """Windows takes 21 handles when the game's window first gets the keyboard, whenever somebody clicks it (seen at match 16)."""
        def sizes(at, leak=0, **kinds):
            kinds = kinds or {"Event": 4, "Thread": 2, "ALPC Port": 4, "EtwRegistration": 4, "IoCompletionReserve": 1, "WaitCompletionPacket": 6}
            return [{"mb": 4700, "handles": 680 + leak * i + (i >= at) * sum(kinds.values()),
                     "kinds": {"Event": 200 + leak * i, **{k: 30 + (200 + leak * i - 30) * (k == "Event") + n * (i >= at) for k, n in kinds.items()}}} for i in range(20)]
        check = lambda s: played.CHECKS["growth_handles"][1](3, self.run_of(sizes=s))  # noqa: E731
        for at in range(21):
            self.assertIsNone(check(sizes(at)), at)
            for leak in (1, 2, 3):
                self.assertIn("grew by", check(sizes(at, leak)) or "", (at, leak))
        self.assertIn("grew by 20, more than 3 (+12 Event, +8 Thread; by match", check(sizes(15, Event=12, Thread=8)))   # (another step of that size)
        twice = sizes(13)
        for x in twice[16:]:
            x["handles"] += 21
            x["kinds"] = {**x["kinds"], "IoCompletionReserve": 32, "WaitCompletionPacket": 42}
        self.assertIn("grew by 21", check(twice))

    @unittest.skipUnless(os.name == "nt", "Windows says what a handle is of")
    def test_a_process_s_handles_by_kind(self):
        from build import seen
        before = seen.kinds(os.getpid()).get("Event", 0)
        kernel = seen.kernel
        made = [kernel.CreateEventW(None, 0, 0, None) for _ in range(30)]
        try:
            now = seen.kinds(os.getpid())
        finally:
            for h in made:
                kernel.CloseHandle(seen.ctypes.c_void_p(h))
        self.assertGreaterEqual(now["Event"] - before, 25)
        self.assertGreaterEqual(now["Thread"], 1)
        self.assertLess(abs(sum(now.values()) - seen.size(os.getpid())["handles"]), 45)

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


class Pairs(unittest.TestCase):
    """Two games: what a pair's file may say, that it speaks to this PC alone, and that two games which went apart are no pass."""
    FILE = 'covers = ["net"]\n[match]\nfighters = ["mario", "fox"]\n[run]\nmatches = 2\nlag = 40\ndelay = 1\n[expect]\nin_step = true\n'
    HAVE = {"area": {"net": {"about": "", "kinds": ["pairs"]}, "end": {"about": "", "kinds": ["fights"]}}}
    REPORT = "[rb] net mode (player 1): 3590 hashes compared with the peer's, 0 DIFFERENT (in sync); messages 4051 sent"
    FOUGHT = ["[rb] link: UDP port 1, the host (player 1) at 127.0.0.1:2 (127.0.0.1)", "[fight] match 1 set up: stage 154b5c4392 form 0",
              "[fight] match 1 set up: player 1 mario 0edaf3c863 colour 0 human", "[fight] match 1 set up: player 2 fox 0c6eacd0fa colour 0 human",
              "[seq] mark fight:1", "[rb] net mode: the match seed was agreed (1)", "[seq] mark over:1", REPORT]

    def refused(self, text, why, name="pairs/x"):
        with self.assertRaisesRegex(played.Failed, why):
            played.read(name, text, self.HAVE)

    def test_what_a_file_may_say(self):
        played.read("pairs/x", self.FILE, self.HAVE)
        for line in ("rollback = true", "menus = true", "speed = 4"):
            self.refused(self.FILE.replace("lag = 40", line), "is not for a pair")
        self.refused(self.FILE.replace("in_step", "same_fight"), "in_step the two games")
        played.read("pairs/x", self.FILE.replace("in_step = true", "resyncs = 1").replace("lag = 40", "split = 600"), self.HAVE)
        one = self.FILE.replace('"net"', '"end"')
        self.refused(one, "for two games", "fights/x")
        self.refused(one.replace("lag = 40\ndelay = 1\n", ""), "for two games", "fights/x")

    def test_the_two_games_switches(self):
        with tempfile.TemporaryDirectory() as d:
            one, two = played.environments(played.read("pairs/x", self.FILE, self.HAVE), d)
        a, b = (e["SSBU_RB_NET"].split(",") for e in (one, two))
        self.assertEqual((a[:2], a[6], b[:2], b[6]), (["net", "0"], "*", ["net", "1"], "127.0.0.1"))
        self.assertEqual((a[2], a[3]), (b[3], b[2]))
        self.assertNotEqual(a[2], a[3])
        for e in (one, two):
            self.assertEqual((e["SSBU_RB_BIND"], e["SSBU_RB_UPNP"], e["SSBU_NET_UPNP"], e["SSBU_NET_SIM"]), ("127.0.0.1", "0", "0", "40"))
            self.assertFalse({"SSBU_SHORTCUT", "SSBU_NET_RELAY", "SSBU_OFFICIAL_LOBBY", "SSBU_SPEED"} & set(e))

    def judged(self, a, b, logs=None, closed=(0, 0), crashed=(False, False), there=True, expect=None, matches=1, run=None, closed_at=(None, None), boxes=((), ())):
        with tempfile.TemporaryDirectory() as d:
            runs = []
            test = {"kind": "pairs", "match": {"fighters": ["mario", "fox"]}, "run": {"matches": matches, **(run or {})},
                    "expect": expect or {"in_step": True, "desyncs": 0, "reports": True, "closes": True}}
            for i, fights in enumerate((a, b)):
                files = []
                for n, hashes in enumerate(fights):
                    files.append(os.path.join(d, f"{i}-{n}"))
                    with open(files[-1], "w") as f:
                        f.writelines(f"{k} {h:016x}\n" for k, h in hashes.items())
                runs.append({"log": logs[i] if logs else self.FOUGHT, "sizes": [], "closed": closed[i], "test": test, "finals": files,
                             "player": i, "boxes": boxes[i], "closed_at": closed_at})
            return played.judge_pair(test, runs, there, None if there else "game 2: nothing new for 120 s", crashed)

    def test_the_same_in_both(self):
        full = {k: k * 7 + 1 for k in range(3600)}
        self.assertEqual(self.judged([full], [full]), {"result": played.PASSED, "why": []})
        self.assertEqual(self.judged([full], [{k: h for k, h in full.items() if k % 50}])["result"], played.PASSED)   # (frames only one has)
        apart = self.judged([full], [{**full, 700: 1, 701: 2}])
        self.assertEqual((apart["result"], apart["why"]), (played.FAILED, ["fight 1: the games differ from frame 700 on, in 2 of 3600 frames"]))
        self.assertIn("only 100 frames", self.judged([full], [{k: full[k] for k in range(100)}])["why"][0])
        self.assertIn("1 and 0 fights", self.judged([full], [])["why"][0])
        self.assertIn("not 2 in each", self.judged([full], [full], matches=2)["why"][0])

    def test_each_game_is_judged_and_named(self):
        full = {k: k + 1 for k in range(3600)}
        other = self.FOUGHT[:-1] + ["[rb] net mode: DESYNC with player 2 at logic frame 9 (ours 1, theirs 2)", self.REPORT.replace(", 0 DIFF", ", 5 DIFF")]
        why = self.judged([full], [full], [self.FOUGHT, other], closed=(0, None))["why"]
        self.assertEqual(len(why), 2)
        self.assertTrue(all(w.startswith("game 2: ") for w in why), why)
        self.assertIn("0 fights' reports for 1 fights", self.judged([full], [full], [self.FOUGHT, self.FOUGHT[:-1]])["why"][0])
        away = self.FOUGHT + ["[net] the lobby at 203.0.113.7:39420"]
        self.assertIn("not this PC", self.judged([full], [full], [away, self.FOUGHT])["why"][0])

    def test_not_there_and_gone(self):
        self.assertEqual(self.judged([], [], there=False)["result"], played.NOT_THERE)
        self.assertEqual(self.judged([], [], there=False, crashed=(False, True))["result"], played.FAILED)

    def test_each_fight_s_report_counts_its_own_resyncs(self):
        def report(resyncs, late, different):
            return [f"[rb] resyncs: {resyncs} ({late} DESYNCs at frames 30 or more after the last one's rollback), rollbacks impossible: 0",
                    f"[rb] net mode (player 1): 2000 hashes compared with the peer's, {different} DIFFERENT; messages 1 sent"]
        good = report(1, 0, 4)
        self.assertEqual(pair.fight_reports(good * 2), [{"resyncs": 1, "late": 0, "compared": 2000, "different": 4}] * 2)
        self.assertIsNone(pair.check_resyncs(1, {"log": good * 2}))
        for other, why in ((report(0, 0, 4), "fight 2: 0 resyncs"), (report(1, 0, 0), "nothing to join"), (report(1, 1700, 1747), "1700 frames still different")):
            self.assertIn(why, pair.check_resyncs(1, {"log": good + other}))
        self.assertIn("no fight", pair.check_resyncs(1, {"log": []}))

    def test_a_tie_without_its_sudden_death_is_no_pass(self):
        log = ["[rb] the fight is over at logic frame 3600: 2 players at the top of the ranking: a tie - the match is held for a sudden death (x)",
               "[rb] sudden death: a fight again at logic frame 61: rollback plays it, the same match"]
        self.assertIsNone(pair.check_sudden_deaths(1, {"log": log}))
        self.assertIn("1 ties and 0 sudden deaths", pair.check_sudden_deaths(1, {"log": log[:1]}))
        self.assertIn("not 1", pair.check_sudden_deaths(1, {"log": []}))

    LEAVES = FILE.replace("matches = 2", "leaves = 1200").replace("in_step = true", "gone = 1")
    HELD = FILE.replace("matches = 2", "held = 7").replace("in_step = true", "in_step = true\nwaited = true\ngone = 0")

    def test_what_a_file_may_say_of_one_game_alone(self):
        played.read("pairs/x", self.LEAVES, self.HAVE)
        played.read("pairs/x", self.HELD, self.HAVE)
        for text, why in ((self.LEAVES.replace("gone = 1", "gone = 0"), "go together"), (self.LEAVES.replace("leaves = 1200", "lag = 1").replace("lag = 40\n", ""), "go together"),
                          (self.LEAVES + "in_step = true\n", "nothing to compare"), (self.LEAVES.replace("1200", "3600"), "before its clock"),
                          (self.LEAVES.replace("leaves", "matches = 2\nleaves"), "nothing is played after"), (self.LEAVES.replace("gone = 1", "gone = 2"), "one game stays"),
                          (self.HELD.replace("waited = true\n", ""), "waited for"), (self.HELD.replace("held = 7\n", ""), "waited for"), (self.HELD.replace("7", "0"), "number of seconds")):
            self.refused(text, why)
        for key, text in (("leaves", self.LEAVES), ("held", self.HELD)):
            self.refused(text.replace('"net"', '"end"').replace("lag = 40\ndelay = 1\n", ""), f"{key} is for two games", "fights/x")

    def test_one_game_alone_gets_its_switch(self):
        with tempfile.TemporaryDirectory() as d:
            one, two = played.environments(played.read("pairs/x", self.HELD, self.HAVE), d)
        self.assertEqual((one.get("SSBU_RB_TEST_PRE_STALL"), two.get("SSBU_RB_TEST_PRE_STALL")), (None, "7"))
        for e in (one, two):   # (either keeps the engine's message boxes off the desktop: net_gone_box)
            self.assertTrue(e["SSBU_SEQ"] and e["SSBU_ERROR_DIALOG"] == "0")

    def test_one_game_is_closed_at_its_frame_and_the_other_read_on(self):
        from unittest import mock
        process = mock.Mock(pid=7, returncode=None, poll=mock.Mock(return_value=None))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(played.seen, "close", return_value=True) as close:
            log = os.path.join(d, "log.txt")

            def said(text):
                with open(log, "a", encoding="utf-8") as f:
                    f.write(text)
            said("[seq] mark fight:1\n[rb] net sync, fight frame 1900 (logic 1194): x\n")
            stays, leaves = (played.Reader(process, log, {"kind": "pairs"}, n, leaves=at) for n, at in (("game 1: ", None), ("game 2: ", 1200)))
            self.assertEqual((leaves.step(0), leaves.done), (None, False))
            close.assert_not_called()
            said("[rb] net sync, fight frame 1950 (logic 1216): x\n[rb] net sync, fight frame 2000 (logic 1250): x\n")
            self.assertEqual((leaves.step(0), leaves.done, leaves.closed_at), (None, True, 1216))
            self.assertEqual((stays.step(0), stays.done, stays.closed_at), (None, False, None))
            close.assert_called_once_with(7)
            process.poll.return_value = process.returncode = 0   # (its end is what was asked for; the other's would be none)
            self.assertIsNone(leaves.step(0))
            self.assertIn("ended by itself", stays.step(0))
        ended = mock.Mock(pid=7, wait=mock.Mock(return_value=0))
        with mock.patch.object(played.seen, "close", return_value=False):
            self.assertEqual((played.close(ended, True), played.close(ended)), (0, None))

    GONE = ["[rb] net mode: player 2 is gone from this fight (nothing came from their game for 8 seconds) after logic frame 1213; this game is at 1221",
            "[rb] net mode: this fight went on past player 2's end: the box shown", "[rb] the fight is over at logic frame 3600: 1 player at the top of the ranking"]

    def test_who_is_gone(self):
        def check(log, wanted=1, closed=(None, 1216)):
            return pair.check_gone(wanted, {"log": log, "closed_at": closed}) or ""
        self.assertEqual((check(self.GONE), check([], 0)), ("", ""))
        self.assertIn("0 players called gone", check([]))
        self.assertIn("nothing came from", check(self.GONE, 0))
        self.assertIn("0 players", check([self.GONE[0].replace("(nothing came from their game for 8 seconds)", "()")] + self.GONE[1:]))
        self.assertIn("was closed at 2400", check(self.GONE, closed=(None, 2400)))
        self.assertIn("was closed at None", check(self.GONE, closed=(1216, None)))
        self.assertIn("did not go on", check(self.GONE[:1] + self.GONE[2:]))
        self.assertIn("not played to its end", check(self.GONE[:2]))

    def test_a_sudden_death_knows_who_was_gone(self):
        def check(*after):
            return pair.check_gone(1, {"log": [*self.GONE, "[rb] sudden death: a fight again at logic frame 61 (x)", *after], "closed_at": (None, 1216)}) or ""
        known, over = "[rb] sudden death: player 2 was lost in the fight before it (x): not waited for", "[rb] the fight is over at logic frame 900: 1 player"
        self.assertEqual(check(known, over), "")
        self.assertIn("does not say", check(over))
        self.assertIn("not played to its end", check(known))
        for line in (self.GONE[0], "[rb] report: reports/x.txt written (player 2 lost: their game never started this fight)",
                     "[rb] net mode: this fight went on past player 2's end: the box shown", "[rb] long wait 1: 29999 ms at logic frame 61 for player 2 (gone): x"):
            self.assertIn("did not know", check(known, line, over))

    def test_of_the_game_that_left_only_its_end_is_asked(self):
        expect = {"gone": 1, "matches": 1, "reports": True, "closes": True}
        left = self.FOUGHT[:6]
        def judged(**more):  # noqa: E306
            return self.judged([], [], **{"logs": [self.FOUGHT[:-1] + self.GONE + self.FOUGHT[-1:], left], "expect": expect, "run": {"leaves": 1200}, "closed_at": (None, 1216), **more})
        self.assertEqual(judged(), {"result": played.PASSED, "why": []})
        self.assertEqual(judged(closed=(0, 5))["why"], ["game 2: the window was closed and the game did not end well (exit 5)"])
        self.assertEqual(judged(closed=(None, 0))["why"], ["game 1: the window was closed and the game did not end well (exit None)"])
        self.assertEqual(judged(boxes=(["Smash Bros multiplayer"], []))["why"], ["game 1: a message box is open: Smash Bros multiplayer"])
        self.assertEqual(len(judged(closed_at=(None, None))["why"]), 4)   # (not closed by the runner: all is asked of both)

    def test_the_one_game_waits_for_the_other_that_is_held(self):
        go = "[rb] before the fight: GO! at frame 700 since the set-up (logic frames 216); waited 1 ms in all"
        waits, held = "[rb] before the fight: waiting for the other game's loading (logic frames 4 here, 0 there)", "[rb] TEST: this game's thread held 7 s before the fight (saying it is there)"
        def check(player, log, matches=1):  # noqa: E306
            return pair.check_waited(True, {"log": log, "player": player, "test": {"run": {"matches": matches}}}) or ""
        self.assertEqual((check(0, [waits, go]), check(1, [held, go]), check(0, [waits, go] * 2, 2)), ("", "", ""))
        self.assertIn("fight 1: it did not wait", check(0, [go, waits]))
        self.assertIn("fight 2: it did not wait", check(0, [waits, go, go], 2))
        self.assertIn("it was not held", check(1, [waits, go]))
        self.assertIn("0 fights came to GO!", check(0, [waits]))

    @unittest.skipUnless(os.name == "nt", "Windows")
    def test_a_message_box_is_seen(self):
        """(a window of a message box's class, far off the screen and without the keyboard)"""
        from build import seen
        make = seen.user.CreateWindowExW
        make.restype = seen.ctypes.c_void_p
        self.assertEqual(seen.boxes(os.getpid()), [])
        box = seen.ctypes.c_void_p(make(0x08000080, "#32770", "Smash Bros multiplayer", 0x90000000, -32000, -32000, 50, 50, None, None, None, None))
        try:
            self.assertEqual(seen.boxes(os.getpid()), ["Smash Bros multiplayer"])
        finally:
            seen.user.DestroyWindow(box)

    def test_another_game_is_seen_and_a_launcher_is_not(self):
        from unittest import mock
        for said, there in (('"ssbu.exe","1"\n', ["ssbu.exe"]), ('"ssbu_native.exe","1"\n', ["ssbu_native.exe"]), ('"SSBU-Arena.exe","1"\n"x.exe","2"\n', [])):
            with mock.patch.object(pair.subprocess, "run", return_value=mock.Mock(stdout=said)):
                self.assertEqual(pair.games_running(), there)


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
