"""Two games on this PC that play a rollback match with each other, for the tests in tests/play/pairs/ (docs/dev/played-tests.md).

Over the direct link alone, on 127.0.0.1: no lobby, no relay, no server. Each has a profile and a save of its own, a bot on its pads, and
messages held back as a slow link would. They go through the menus: SSBU_SHORTCUT leaves the select screens' panels empty, and in net mode
the handshake reads from them who this game's player is before the shortcut has filled them, so both games wait for the other for good."""
import os
import re
import socket
import subprocess

from . import menus, workspace

GAMES = (0, 1)     # the player each game plays; the first is the host
LAG = 60           # ms one way
NEED_GB = 9        # of memory free before the two are started, as tools/dev/ranked_pair.py
LOW_GB = 1.5       # below that they are stopped


def profile(player):
    return f"pair-{player + 1}"


def hashes_left(player):
    """Where a game leaves the last fight's final hashes (hle_rb_core.c, net_report): one line a logic frame that ran on real pads."""
    return os.path.join(workspace.run(profile(player)), "build", f"rb_net_{player}.txt")


def free_gb():
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in (
            "total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended")]
    s = Status(length=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.free / 2 ** 30


def games_running():
    """The games open now, whoever started them: ssbu.exe, ssbu_native.exe and the like, not a launcher whose name begins so."""
    said = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout
    return re.findall(r'^"(ssbu(?:_\w+)?\.exe)"', said, re.I | re.M)


def cannot():
    """Why two games are not to be started now, or None."""
    if there := games_running():
        return f"a game is running already ({there[0]})"
    if (gb := free_gb()) < NEED_GB:
        return f"{gb:.1f} GB of memory free, two games need {NEED_GB}"
    return None


def low():
    gb = free_gb()
    return f"stopped: {gb:.1f} GB of memory left" if gb < LOW_GB else None


def ports():
    """Two free UDP ports of 127.0.0.1."""
    held = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in GAMES]
    try:
        for s in held:
            s.bind(("127.0.0.1", 0))
        return [s.getsockname()[1] for s in held]
    finally:
        for s in held:
            s.close()


def environment(test, player, at, base):
    """One game's switches. at: both ports. Its own pad picks on the screens and moves the results on; the second controller is there and
    rests, as a rollback fight wants two people. delay: the input delay in frames; not said, the handshake takes one that hides the lag, and
    next to nothing is rolled back (60 ms: a delay of 5, one rollback in a minute)."""
    run = test.get("run", {})
    matches = run.get("matches", 1)
    end = f"@over:{matches} 120"   # (the fight's report and its final hashes are written just after that mark)
    if run.get("tie"):   # (through the sudden death, which raises no mark of its own, and the results: in a fight the bot has the pads, not these presses)
        end += " @untilmark:screen:CharaSelectScene:A/90/6"
    split = {"SSBU_RB_TEST_SPLIT": str(run["split"])} if "split" in run else {}   # (the host alone acts on it, until its first resync of the fight)
    return {**base, **split, "SSBU_RB": "1", "SSBU_RB_SEED": "1", "SSBU_RB_NET_BOT": run.get("bot", "1"),
            "SSBU_RB_NET": f"net,{player},{at[player]},{at[1 - player]},{run.get('delay', -1)},7200,{'*' if player == 0 else '127.0.0.1'}",
            "SSBU_RB_BIND": "127.0.0.1", "SSBU_RB_UPNP": "0", "SSBU_NET_UPNP": "0", "SSBU_NET_SIM": str(run.get("lag", LAG)),
            "SSBU_SEQ": f"{menus.to_fights(matches)[0]} {end}", "SSBU_SEQ2": "900000 900000 900000"}


# ---- what can be expected of the two ---------------------------------------------------------------

def final_hashes(path):
    """{frame: hash}"""
    with open(path, encoding="utf-8") as f:
        return {int(n): h for n, h in (line.split() for line in f)}


def check_in_step(wanted, runs):
    """Each fight the same in both games, frame by frame, over the frames both have hashed. After a resync too: what it ran again has its
    new hash in the files, so a stretch apart that was joined is seen in the reports alone (check_resyncs)."""
    if not wanted:
        return None
    test = runs[0]["test"]
    matches, clock = test.get("run", {}).get("matches", 1), test["match"].get("minutes", 1) * 3600
    a, b = (r["finals"] for r in runs)
    if len(a) != len(b) or len(a) < matches:
        return f"{len(a)} and {len(b)} fights with their final hashes, not {matches} in each"
    for n, (x, y) in enumerate(zip(map(final_hashes, a), map(final_hashes, b)), 1):
        both = sorted(x.keys() & y.keys())
        if apart := [f for f in both if x[f] != y[f]]:
            return f"fight {n}: the games differ from frame {apart[0]} on, in {len(apart)} of {len(both)} frames"
        if n <= matches and len(both) < clock * ENOUGH:   # (a sudden death after them has no clock)
            return f"fight {n}: only {len(both)} frames to compare, of a clock of {clock}"
    return None


ENOUGH = 0.5   # of the clock's frames: one run again in the middle of a catch-up is not hashed anew (60 ms, delay 1: 62 to 73 % are in both, no gap over 7)
COMPARED = re.compile(r"net mode \(player \d\): (\d+) hashes compared with the peer's, (\d+) DIFFERENT")


def check_desyncs(limit, run):
    """What the game itself found: each fight's report, and the line of each desync."""
    said = [line for line in run["log"] if "net mode: DESYNC" in line]
    n = sum(int(m[2]) for line in run["log"] if (m := COMPARED.search(line)))
    if max(n, len(said)) > limit:
        return f"{max(n, len(said))} frames came out different from the other game's" + (f": {said[0][:120]}" if said else "")
    return None


def check_reports(wanted, run):
    """A fight's report for each fight, with frames compared in it."""
    if not wanted:
        return None
    fights = sum("net mode: the match seed" in line for line in run["log"])
    got = [int(m[1]) for line in run["log"] if (m := COMPARED.search(line))]
    if not fights or len(got) != fights:
        return f"{len(got)} fights' reports for {fights} fights"
    return None if all(got) else "a fight's report says that no frame was compared"


RESYNCS = re.compile(r"\[rb\] resyncs: (\d+) \((\d+) DESYNCs at frames 30 or more after")


def fight_reports(log):
    """[{"resyncs", "late", "compared", "different"}]: what a game says of each fight at its end. late: frames still apart well after a resync."""
    out, resync = [], (0, 0)
    for line in log:
        if m := RESYNCS.search(line):
            resync = int(m[1]), int(m[2])
        elif m := COMPARED.search(line):
            out.append({"resyncs": resync[0], "late": resync[1], "compared": int(m[1]), "different": int(m[2])})
            resync = (0, 0)
    return out


def check_resyncs(wanted, run):
    """Each fight's own report: the games were apart, at least so many resyncs ran, and nothing was apart well after the last."""
    got = fight_reports(run["log"])
    if not got:
        return "no fight's report"
    for n, r in enumerate(got, 1):
        if not r["different"]:
            return f"fight {n}: no frame came out different, so there was nothing to join"
        if r["resyncs"] < wanted:
            return f"fight {n}: {r['resyncs']} resyncs, not {wanted}"
        if r["late"]:
            return f"fight {n}: {r['late']} frames still different 30 or more after the resync"
    return None


def check_sudden_deaths(wanted, run):
    """Ties that went on with a sudden death which was fought."""
    ties, fought = (sum(said in line for line in run["log"]) for said in ("the match is held for a sudden death", "sudden death: a fight again"))
    return None if ties == fought == wanted else f"{ties} ties and {fought} sudden deaths, not {wanted}"


def elsewhere(log):
    """An address in a log that is not this PC's: a pair speaks to nobody else, so this is always looked at."""
    for line in log:
        for at in re.findall(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w.])", line):
            if not at.startswith("127.") and at != "0.0.0.0":
                return f"an address that is not this PC: {line[:120]}"
    return None
