"""The local ranked referee (tools/dev/ranked_referee.py): each verdict, and the ladder's points. No game."""
import copy
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "dev"))
import ranked_referee as rr  # noqa: E402

A, B = "a" * 16, "b" * 16


def report(side, winner=0, end="normal", left=-1, stocks=(2, 0), mid="1" * 16, **more):
    places = [1, 2] if winner == 0 else [2, 1] if winner == 1 else [0, 0]
    return {"player": (A, B)[side], "rule": rr.RULE, "stage": "end", "desyncs": 0, "resyncs": 0, "checks": [5, 0, 7],
            "match": {"id": mid, "mastery": {"me": side, "end": end, "left": left, "stock_start": 3, "players": [
                {"slot": i, "fighter": ("mario", "fox")[i], "stocks": stocks[i], "place": places[i]} for i in (0, 1)]}}, **more}


class Judge(unittest.TestCase):
    def setUp(self):
        self.t = 0.0
        self.ref = rr.Referee(now=lambda: self.t)

    def both(self, a, b):
        self.assertEqual(self.ref.report(a)[0], "wait")
        second = self.ref.report(b)
        return self.ref.report(a), second

    def test_agreed(self):
        a, b = self.both(report(0), report(1))
        self.assertEqual((a[0], b[0]), ("recorded", "recorded"))
        self.assertIn("1500 -> 1516 (+16)", a[1])
        self.assertIn("1500 -> 1484 (-16)", b[1])

    def test_counted_once(self):
        self.both(report(0), report(1))
        for _ in range(3):
            self.ref.report(report(0))
        self.assertEqual(self.ref.entry(A, "mario")["wins"], 1)

    def test_points_follow_the_ratings(self):
        self.ref.entry(A, "mario")["rating"] = 1900
        self.assertIn("(+3)", self.both(report(0), report(1))[0][1])
        self.assertIn("(+29)", self.both(report(0, 1, stocks=(0, 1), mid="2" * 16), report(1, 1, stocks=(0, 1), mid="2" * 16))[1][1])

    def test_not_rated(self):
        def but(side, **k):
            r = copy.deepcopy(report(side))
            r.update(k)
            return r
        cases = [("another rule", report(0), but(1, rule="edc75c77"), "void"),
                 ("another stage", but(0, stage="wario"), but(1, stage="wario"), "void"),
                 ("two stages", report(0), but(1, stage="animal_city"), "void"),
                 ("two winners", report(0, 0), report(1, 1), "void"),
                 ("other stocks", report(0), report(1, stocks=(1, 0)), "void"),
                 ("other hashes", report(0), but(1, checks=[5, 0, 8]), "nocontest"),
                 ("a desync said", report(0), but(1, desyncs=1), "nocontest"),
                 ("a tie", report(0, None), report(1, None), "nocontest")]
        for i, (name, a, b, want) in enumerate(cases):
            with self.subTest(name):
                a["match"]["id"] = b["match"]["id"] = f"{i:016x}"
                got = self.both(a, b)
                self.assertEqual([g[0] for g in got], [want, want])
        self.assertEqual(self.ref.ladder, {})

    def test_hash_not_taken_on_one_side(self):
        self.assertEqual(self.both(report(0), report(1, checks=[0, 0, 7, 9]))[0][0], "recorded")

    def test_a_healed_desync_counts(self):
        self.assertEqual(self.both(report(0, desyncs=1, resyncs=1), report(1, desyncs=1, resyncs=1))[0][0], "recorded")

    def test_left(self):
        one = report(0, None, "left", 1, (3, 3))
        self.assertEqual(self.ref.report(one)[0], "wait")
        self.t = rr.WAIT + 1
        self.assertEqual(self.ref.report(one)[0], "forfeit")
        self.assertEqual(self.ref.entry(A, "mario")["wins"], 1)

    def test_one_report_alone_wins_nothing(self):
        for i, r in enumerate((report(0), report(0, None, "left", 0), report(0, None, "left", -1))):
            r["match"]["id"] = f"{i:016x}"
            self.assertEqual(self.ref.report(r)[0], "wait")
            self.t += rr.WAIT + 1
            self.assertEqual(self.ref.report(r)[0], "nocontest")
        self.assertEqual(self.ref.ladder, {})

    def test_one_player_cannot_be_both(self):
        self.ref.report(report(0))
        self.assertEqual(self.ref.report(dict(report(1), player=A))[0], "void")


class Served(unittest.TestCase):
    def test_http_and_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "ladder.json")
            srv = ThreadingHTTPServer(("127.0.0.1", 0), rr.handler(rr.Referee(path), lambda s: None))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            at = f"http://127.0.0.1:{srv.server_port}/ranked/"
            try:
                def post(r):
                    with urllib.request.urlopen(at + "result", json.dumps(r).encode()) as a:
                        return a.read().decode()
                self.assertEqual(post(report(0)), "wait\n")
                self.assertTrue(post(report(1)).startswith("recorded\nRanked: Defeat"))
                self.assertTrue(post(report(0)).startswith("recorded\nRanked: Victory"))
                with self.assertRaises(urllib.error.HTTPError) as e:
                    post({"player": A})
                self.assertEqual(e.exception.code, 400)
                e.exception.close()
                with urllib.request.urlopen(at + "me?player=" + A) as a:
                    self.assertIn("1516 with mario", a.read().decode())
                self.assertEqual([x["rating"] for x in rr.Referee(path).board()], [1516, 1484])
            finally:
                srv.shutdown()
                srv.server_close()

    def test_the_rule_is_the_games(self):
        self.assertIn(f"#define CR_OFFICIAL_HASH 0x{rr.RULE}u", (ROOT / "engine" / "game/competitive/competitive_rule.h").read_text(encoding="utf-8"))
        text = (ROOT / "engine" / "game/competitive/hle_competitive.c").read_text(encoding="utf-8")
        for s in rr.STAGES:
            self.assertIn(f'"{s}"', text)


if __name__ == "__main__":
    unittest.main()
