#!/usr/bin/env python3
"""A stand-in ranked referee for this PC (proof of concept): what the lobby would do for ranked, with a ladder of its own.

    python tools/dev/ranked_referee.py [--port 39499] [--state FILE]

Both games of a ranked match post what they saw (engine/game/competitive/net_ranked.c, POST /ranked/result); once both have, or WAIT seconds
after the first, the match is judged and each game told its verdict:
  recorded   both agree: rated
  forfeit    a player left: the other wins, whether the leaver's game reported or not
  nocontest  not rated: a desync, no winner, or one report alone that names no leaver
  void       not rated: the reports contradict each other, or a rule or stage that is not the official one
GET /ranked/me?player=<id> (text) and GET /ranked/board (JSON) read the ladder. Ratings are Elo (1500, K 32) for each fighter,
as SSBU Arena's are for each fighter; the tiers and seasons of the real ladder are not here.

It listens on 127.0.0.1 only and believes its players: not a server to put online."""
import argparse
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

RULE = "8a598e3f"   # engine/game/competitive/competitive_rule.h CR_OFFICIAL_HASH
STAGES = {"battle_field", "battle_field_s", "end", "poke_stadium2", "animal_village", "animal_city"}
START, K, WAIT = 1500, 32.0, 20.0
MAX_BODY = 16384
ID = re.compile(r"[0-9a-f]{16}")


def bad(report):
    """Why a report is not one, or None."""
    try:
        m = report["match"]
        x = m["mastery"]
        ok = (ID.fullmatch(report["player"]) and ID.fullmatch(m["id"]) and x["me"] in (0, 1) and len(x["players"]) == 2
              and x["end"] in ("normal", "time", "left") and x["left"] in (-1, 0, 1)
              and all(isinstance(p["fighter"], str) and p["fighter"] and isinstance(p["place"], int) and isinstance(p["stocks"], int)
                      for p in x["players"])
              and all(isinstance(c, int) for c in report["checks"])
              and isinstance(report["desyncs"], int) and isinstance(report["resyncs"], int)
              and isinstance(report["rule"], str) and isinstance(report["stage"], str))
        return None if ok else "a field is out of range"
    except (KeyError, TypeError):
        return "a field is missing"


def outcome(report):
    """(end, the winner's side or None) as this report has it."""
    x = report["match"]["mastery"]
    if x["end"] == "left":
        return "left", 1 - x["left"] if x["left"] >= 0 else None
    first = [i for i, p in enumerate(x["players"]) if p["place"] == 1]
    return x["end"], first[0] if len(first) == 1 else None


def judge(reports):
    """(state, winner's side or None, why) for a match's one or two reports, by side."""
    rs = list(reports.values())
    for r in rs:
        if r["rule"] != RULE:
            return "void", None, "the rules were not the ranked ones"
        if r["stage"] not in STAGES:
            return "void", None, "the stage is not a ranked one"
    if len(rs) == 1:
        end, win = outcome(rs[0])
        if end == "left" and win is not None and win == rs[0]["match"]["mastery"]["me"]:
            return "forfeit", win, "the other player left"
        return "nocontest", None, "the other player's game did not report"
    a, b = rs
    if [p["fighter"] for p in a["match"]["mastery"]["players"]] != [p["fighter"] for p in b["match"]["mastery"]["players"]] or a["stage"] != b["stage"]:
        return "void", None, "the two games played different matches"
    if any(x and y and x != y for x, y in zip(a["checks"], b["checks"])):
        return "nocontest", None, "the games went out of sync"
    if (a["desyncs"] or b["desyncs"]) and not (a["resyncs"] and b["resyncs"]):
        return "nocontest", None, "the games went out of sync"
    (ea, wa), (eb, wb) = outcome(a), outcome(b)
    if (ea, wa) != (eb, wb):
        return "void", None, "the two games disagree on the result"
    if wa is None:
        return "nocontest", None, "no winner"
    if ea == "left":
        return "forfeit", wa, "a player left"
    stocks = [[p["stocks"] for p in r["match"]["mastery"]["players"]] for r in rs]
    if stocks[0] != stocks[1]:
        return "void", None, "the two games disagree on the stocks"
    return "recorded", wa, ""


class Referee:
    def __init__(self, path=None, now=time.monotonic):
        self.path, self.now, self.lock = path, now, threading.Lock()
        self.open, self.done = {}, {}   # match id -> {"at", "reports": side -> report} / player -> (state, text)
        self.ladder = {}                # "player:fighter" -> {"rating", "wins", "losses"}
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.ladder = json.load(f)

    def save(self):
        if self.path:
            with open(self.path + ".new", "w", encoding="utf-8") as f:
                json.dump(self.ladder, f, indent=1)
            os.replace(self.path + ".new", self.path)

    def entry(self, player, fighter):
        return self.ladder.setdefault(f"{player}:{fighter}", {"rating": START, "wins": 0, "losses": 0})

    def report(self, r):
        """(state, the line to show) for the game that sent it; asked again until it is not "wait"."""
        with self.lock:
            mid, side, player = r["match"]["id"], r["match"]["mastery"]["me"], r["player"]
            if mid in self.done:
                return self.done[mid].get(player, ("void", "Ranked: this match was judged without your game"))
            m = self.open.setdefault(mid, {"at": self.now(), "reports": {}})
            had = m["reports"].get(side)
            if had and had["player"] != player or any(s != side and x["player"] == player for s, x in m["reports"].items()):
                return "void", "Ranked: another player already reported this side"
            m["reports"].setdefault(side, r)   # (the first word counts)
            if len(m["reports"]) < 2 and self.now() - m["at"] < WAIT:
                return "wait", ""
            self.done[mid] = self.settle(self.open.pop(mid)["reports"])
            return self.done[mid][player]

    def settle(self, reports):
        state, win, why = judge(reports)
        if win is None:
            return {r["player"]: (state, f"Ranked: not rated, {why}") for r in reports.values()}
        fighters = [p["fighter"] for p in next(iter(reports.values()))["match"]["mastery"]["players"]]
        # (a leaver whose game never reported is not known here; the lobby would know. The winner is rated against the start)
        e = [self.entry(reports[s]["player"], fighters[s]) if s in reports else {"rating": START, "wins": 0, "losses": 0} for s in (0, 1)]
        old = [x["rating"] for x in e]
        gain = round(K * (1 - 1 / (1 + 10 ** ((old[1 - win] - old[win]) / 400))))
        e[win]["rating"] += gain
        e[win]["wins"] += 1
        e[1 - win]["rating"] = max(1, e[1 - win]["rating"] - gain)
        e[1 - win]["losses"] += 1
        self.save()
        said = {}
        for s, r in reports.items():
            word = ("Victory" if s == win else "Defeat") + (" by forfeit" if state == "forfeit" else "")
            said[r["player"]] = (state, f"Ranked: {word}   {old[s]} -> {e[s]['rating']} ({e[s]['rating'] - old[s]:+d})")
        return said

    def me(self, player):
        with self.lock:
            mine = [(v["rating"], k.split(":", 1)[1], v) for k, v in self.ladder.items() if k.startswith(player + ":")]
        if not mine:
            return f"Ranked: no matches yet, you start at {START}"
        rating, fighter, v = max(mine, key=lambda x: x[0])
        return f"Ranked: {rating} with {fighter}, {v['wins']} won, {v['losses']} lost"

    def board(self):
        with self.lock:
            return sorted(({"player": k.split(":")[0], "fighter": k.split(":", 1)[1], **v} for k, v in self.ladder.items()),
                          key=lambda x: -x["rating"])


def handler(referee, log=print):
    class Handler(BaseHTTPRequestHandler):
        def answer(self, status, text, kind="text/plain; charset=utf-8"):
            b = text.encode()
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            u = urlparse(self.path)
            player = parse_qs(u.query).get("player", [""])[0]
            if u.path == "/ranked/me" and ID.fullmatch(player):
                self.answer(200, referee.me(player))
            elif u.path == "/ranked/board":
                self.answer(200, json.dumps(referee.board()), "application/json")
            else:
                self.answer(404, "not here")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if self.path != "/ranked/result" or not 0 < n <= MAX_BODY:
                return self.answer(404, "not here")
            try:
                r = json.loads(self.rfile.read(n))
            except ValueError:
                return self.answer(400, "not JSON")
            why = bad(r)
            if why:
                log(f"refused: {why}")
                return self.answer(400, why)
            state, text = referee.report(r)
            if state != "wait":
                log(f"{r['match']['id']} side {r['match']['mastery']['me'] + 1}: {state}: {text}")
            self.answer(200, f"{state}\n{text}")

        def log_message(self, *a):
            pass
    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=39499)
    ap.add_argument("--state", help="the ladder's file (default: kept in memory)")
    o = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", o.port), handler(Referee(o.state), lambda s: print(s, flush=True)))
    print(f"ranked referee (local, proof of concept) on 127.0.0.1:{srv.server_port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
