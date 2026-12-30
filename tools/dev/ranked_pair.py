#!/usr/bin/env python3
"""Two ranked games on this PC against a local lobby and a local referee: nothing leaves the PC (proof of concept, Windows).

    python tools/dev/ranked_pair.py --tree <a built game folder> --server <a lobby server's checkout> --out <folder>
                                    [--seq FILE] [--secs 240] [--game-secs 60]

Each game gets a data folder of its own under --out (its save, its player id), the lobby and the referee are on 127.0.0.1,
and SSBU_COMPETITIVE=1 is on. --seq is the scripted input (runtime/input_seq.h) that takes a game from the title to
Quickplay's search; a bot fights (SSBU_RB_NET_BOT). Without --seq the games are played by hand. Prints what each log says of the
rule, the stage, the desyncs and the verdict; exit status 0 only when both games played the official rule on one stage with
no desync and were given a rated verdict.
It does not start while another game runs or with little memory free: a pair takes about 10 GB."""
import argparse
import ctypes
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEED_GB = 12
RULE = "ed6b277e"


def free_gb():
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in (
            "total", "free", "page_total", "page_free", "virt_total", "virt_free", "ext")]
    s = Status(length=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.free / 2**30


def running():
    """A game of OpenSmash's or SSBU Arena's that is open now."""
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout.lower()
    return [n for n in ("ssbu.exe", "ssbu_native.exe") if f'"{n}"' in out]


def said(log):
    """What a game's log says of the match."""
    t = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    def last(p):
        m = re.findall(p, t)
        return m[-1] if m else None
    return {"rule": last(r"\[competitive\] fight start: rule hash ([0-9a-f]{8})"), "stage": last(r"\[competitive\] stage: .* -> (\w+), normal form"),
            "desyncs": len(re.findall(r"net mode: DESYNC", t)), "verdict": last(r"\[ranked\] verdict: (\w+)"),
            "shown": last(r"\[ranked\] verdict: \w+: (.*)")}


def passed(a, b):
    return bool(a["rule"] == b["rule"] == RULE and a["stage"] and a["stage"] == b["stage"] and not a["desyncs"] and not b["desyncs"]
                and a["verdict"] == b["verdict"] == "recorded")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tree", type=Path, required=True)
    ap.add_argument("--server", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seq", type=Path)
    ap.add_argument("--secs", type=int, default=240)
    ap.add_argument("--game-secs", type=int, help="SSBU_RB_TEST_TIME: a shorter fight (its rule hash is then not the official one)")
    ap.add_argument("--port", type=int, default=39521)
    ap.add_argument("--referee-port", type=int, default=39499)
    o = ap.parse_args()
    if running():
        sys.exit(f"{', '.join(running())} is running: close it first (a pair beside it would spoil its match)")
    if free_gb() < NEED_GB:
        sys.exit(f"{free_gb():.1f} GB of memory free, a pair needs {NEED_GB}")
    tree, out = o.tree.resolve(), o.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    mine = []   # (only what this script started is ever stopped)

    def start(name, args, env=None, cwd=None):
        f = open(out / f"{name}.log", "w", encoding="utf-8")
        mine.append((subprocess.Popen([str(a) for a in args], stdout=f, stderr=subprocess.STDOUT, env=env, cwd=cwd), f))
        return mine[-1][0]
    try:
        start("lobby", [sys.executable, o.server.resolve() / "tools" / "ssbu_online_lobby.py", "--bind", "127.0.0.1", "--port", o.port,
                        "--state", out / "lobby-state", "--verbose"])
        start("referee", [sys.executable, HERE / "ranked_referee.py", "--port", o.referee_port, "--state", out / "ladder.json"])
        time.sleep(2)
        games = []
        for name in ("Alpha", "Bravo"):
            data = out / f"data-{name.lower()}"
            data.mkdir(exist_ok=True)
            env = {k: v for k, v in os.environ.items() if not k.startswith("SSBU_")}
            env.update(SSBU_COMPETITIVE="1", SSBU_RANKED_REFEREE=f"127.0.0.1:{o.referee_port}", SSBU_DATA_ROOT=str(data),
                       SSBU_NET_RELAY=f"127.0.0.1:{o.port}", SSBU_NET_BIND="127.0.0.1", SSBU_NET_UPNP="0", SSBU_ONLINE_STUN="off",
                       SSBU_NET_NAME=name, SSBU_RESULTS_LOBBY="off", SSBU_CAPTURE=str(out / f"shots-{name.lower()}"),
                       SSBU_CAPTURE_EVERY="2", SSBU_CAPTURE_MAX="120")
            (out / f"shots-{name.lower()}").mkdir(exist_ok=True)
            if o.seq:
                env.update(SSBU_SEQ=o.seq.read_text(encoding="utf-8"), SSBU_RB_NET_BOT="1")
            if o.game_secs:
                env["SSBU_RB_TEST_TIME"] = str(o.game_secs)
            games.append(start(name.lower(), [tree / "build" / "ssbu.exe", "dump/modules", "--online", "--status", "30"], env, tree))
            time.sleep(3)
        end = time.monotonic() + o.secs
        while time.monotonic() < end and all(g.poll() is None for g in games):
            if all(said(out / f"{n}.log")["verdict"] for n in ("alpha", "bravo")):
                time.sleep(5)
                break
            time.sleep(1)
    finally:
        for p, f in reversed(mine):
            if p.poll() is None:
                p.terminate()
            p.wait(20)
            f.close()
    a, b = said(out / "alpha.log"), said(out / "bravo.log")
    print("alpha", a)
    print("bravo", b)
    print("PASS" if passed(a, b) else "FAIL")
    return 0 if passed(a, b) else 1


if __name__ == "__main__":
    sys.exit(main())
