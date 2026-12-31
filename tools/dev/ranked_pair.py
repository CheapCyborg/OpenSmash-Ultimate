#!/usr/bin/env python3
"""Two ranked games on this PC against a local lobby and a local referee: nothing leaves the PC (proof of concept, Windows).

    python tools/dev/ranked_pair.py --tree <a built game folder> --server <a lobby server's checkout> --out <folder>
                                    [--save <a data folder>] [--seq tools/dev/ranked_quickplay.seq] [--hidden] [--quick] [--net-sim 80]
                                    [--secs 240]

Each game gets a data folder of its own under --out (its save, its player id), the lobby and the referee are on 127.0.0.1,
and SSBU_COMPETITIVE=1 is on. --seq is the scripted input (engine/input/input_seq.h) that takes a game from the title to
Quickplay's search; a bot fights (SSBU_RB_NET_BOT). Without --seq the games are played by hand. Prints what each log says of the
rule, the stage, the desyncs and the verdict; exit status 0 only when both games played the official
rule on one stage with no desync and were given a rated verdict. A bot's match may take all of its 7:00 (SSBU_RB_TEST_TIME is no
use here: the ranked rule puts its own time back): --quick has one player run off the stage instead.
--save is a data folder whose save each game starts from (a copy), --hidden plays with no window or sound.
It does not start while another game runs or with less than NEED_GB of memory free, and it stops its games when less than
LOW_GB is left: a game took 2.7 GB (3.6 GB committed) with a stage loaded and no shaders loaded ahead (2026-12-30)."""
import argparse
import ctypes
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEED_GB = 9
LOW_GB = 1.5
# --quick: Alpha runs off the left edge until its stocks are gone, Bravo hops where it stands (the game removes a player who does nothing)
QUICK = {"Alpha": " @fight 200:SLEFT/6000", "Bravo": " @fight" + " 90:X/8" * 40}
RULE = "8a598e3f"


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
    ap.add_argument("--save", type=Path)
    ap.add_argument("--hidden", action="store_true")
    ap.add_argument("--quick", action="store_true", help="with --seq: Alpha runs off the stage three times, a match of under a minute")
    ap.add_argument("--shots", type=float, help="a picture every so many seconds: each stops the game for about half a second")
    ap.add_argument("--net-sim", type=int, help="SSBU_NET_SIM: milliseconds of delay added")
    ap.add_argument("--secs", type=int, default=240)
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
            if o.save and not (data / "save").exists():
                shutil.copytree(o.save.resolve() / "save", data / "save")
            env = {k: v for k, v in os.environ.items() if not k.startswith("SSBU_")}
            env.update(SSBU_COMPETITIVE="1", SSBU_RANKED_REFEREE=f"127.0.0.1:{o.referee_port}", SSBU_DATA_ROOT=str(data),
                       SSBU_NET_RELAY=f"127.0.0.1:{o.port}", SSBU_NET_BIND="127.0.0.1", SSBU_NET_UPNP="0", SSBU_ONLINE_STUN="off",
                       SSBU_NET_NAME=name, SSBU_RESULTS_LOBBY="off", SSBU_DISCORD="0", SSBU_BETA_DATA="0",
                       SSBU_VOLUME="25", SSBU_VK_LOAD_ALL="0", SSBU_VK_WARM="0", SSBU_VK_WARM_BG="0")   # (no shaders ahead: memory)
            if o.shots:
                (out / f"shots-{name.lower()}").mkdir(exist_ok=True)
                env.update(SSBU_CAPTURE=str(out / f"shots-{name.lower()}"), SSBU_CAPTURE_EVERY=str(o.shots), SSBU_CAPTURE_MAX="120")
            if o.seq:
                env.update(SSBU_SEQ=o.seq.read_text(encoding="utf-8"), SSBU_SKIP_MOVIES="1")
                if o.quick:
                    env["SSBU_SEQ"] += QUICK[name]
                else:
                    env["SSBU_RB_NET_BOT"] = "1"
            if o.hidden:
                env.update(SSBU_HEADLESS="1", SSBU_ERROR_DIALOG="0", SDL_AUDIO_DRIVER="dummy", SSBU_VOLUME="0")
            if o.net_sim:
                env["SSBU_NET_SIM"] = str(o.net_sim)
            games.append(start(name.lower(), [tree / "build" / "ssbu.exe", "dump/modules", "--online", "--status", "30"], env, tree))
            time.sleep(3)
        end = time.monotonic() + o.secs
        least = free_gb()
        while time.monotonic() < end and all(g.poll() is None for g in games):
            if all(said(out / f"{n}.log")["verdict"] for n in ("alpha", "bravo")):
                time.sleep(10)   # (the result on the screen)
                break
            least = min(least, free_gb())
            if least < LOW_GB:
                print(f"stopped: {least:.1f} GB of memory left")
                break
            time.sleep(1)
        print(f"least memory free: {least:.1f} GB")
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
