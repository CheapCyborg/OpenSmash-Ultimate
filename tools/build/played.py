"""`dev play-test`: tests that play the game (docs/adr/0019-a-test-starts-in-the-fight.md, docs/dev/played-tests.md).

A test is a file, tests/play/<kind>/<name>.toml. Its kind says what it may skip: menus/ and whole/ nothing at all, and a file there that
asks for it is refused. fights/ goes straight into the fight (engine/game/fight_test/hle_shortcut.c). pairs/ starts two games that play
each other (pair.py), the one exception to one game at a time. A run has one of three results: passed, failed, or "did not get there", which is neither of the two."""
import json
import os
import re
import shutil
import time
import tomllib

from . import live, menus, pair, play, seen, workspace

FOLDER = os.path.join(workspace.ROOT, "tests", "play")
REPORTS = workspace.path("reports", "played")
KINDS = {   # {kind: what its result says was skipped}
    "menus": "nothing skipped",
    "fights": "title, menus and select screens skipped; who fights is set by the test",
    "whole": "nothing skipped",
    "pairs": "nothing skipped; two games, who fights is set by the test, bots play",
}
AS_A_PLAYER = ("menus", "whole")
PASSED, FAILED, NOT_THERE = "passed", "failed", "did not get there"
FPS = 60


class Failed(Exception):
    pass


# ---- the file ------------------------------------------------------------------------------------

KEYS = {"about": str, "covers": list, "match": dict, "run": dict, "step": list, "expect": dict}
MATCH = {"fighters": list, "stage": str, "form": str, "minutes": int, "stock": int, "level": int}
RUN = {"matches": int, "rollback": bool, "menus": bool, "speed": int, "stalled": int, "lag": int, "delay": int, "bot": str, "tie": bool, "split": int,
       "leaves": int, "held": int}
STEP = {"screen": str, "mark": str, "ready": bool, "wait": int, "press": list, "to": str, "again": int}


def known(what, table, keys):
    for k, v in table.items():
        if k not in keys:
            raise Failed(f"{what}: {k!r} is not known (one of {', '.join(keys)})")
        if not isinstance(v, keys[k]) or isinstance(v, bool) != (keys[k] is bool):
            raise Failed(f"{what}: {k} is to be a {keys[k].__name__}")


def areas():
    with open(os.path.join(FOLDER, "areas.toml"), "rb") as f:
        return tomllib.load(f)


def read(name, text=None, have=None):
    """One test, checked: a mistake in a file is said before the game starts."""
    kind = name.split("/")[0]
    if kind not in KINDS:
        raise Failed(f"{name}: the folder is the kind, one of {', '.join(KINDS)}")
    try:
        if text is None:
            with open(os.path.join(FOLDER, *name.split("/")) + ".toml", encoding="utf-8") as f:
                text = f.read()
        t = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise Failed(f"{name}: {e}") from None
    known(name, t, KEYS)
    known(f"{name} [match]", t.get("match", {}), MATCH)
    known(f"{name} [run]", t.get("run", {}), RUN)
    known(f"{name} [expect]", t.get("expect", {}), {k: v[0] for k, v in CHECKS.items()})
    for i, s in enumerate(t.get("step", []), 1):
        known(f"{name} step {i}", s, STEP)
        if s.get("ready") and s.get("screen") not in menus.READY:
            raise Failed(f"{name} step {i}: 'ready' is known of {', '.join(menus.READY)} alone")
        if s.get("to") and not s.get("press"):
            raise Failed(f"{name} step {i}: 'to' repeats the last press, and there is none")
    if kind in AS_A_PLAYER:
        if "match" in t:
            raise Failed(f"{name}: a test in {kind}/ skips nothing, so it cannot say who fights: pick them on the screens, or move it to fights/")
        if t.get("run", {}).get("rollback"):
            raise Failed(f"{name}: rollback is tested in fights/")
        if "menus" in t.get("run", {}):
            raise Failed(f"{name}: a test in {kind}/ always goes through the menus")
        if not t.get("step"):
            raise Failed(f"{name}: no steps")
    elif "step" in t:
        raise Failed(f"{name}: a fight test has no steps: [match] says who fights")
    elif kind == "pairs" and (no := [k for k in ("rollback", "menus", "speed") if k in t.get("run", {})]):
        raise Failed(f"{name}: {no[0]} is not for a pair: it always plays with rollback, through the menus, at normal speed (the lag is in real time)")
    elif len(t.get("match", {}).get("fighters", [])) != 2:
        raise Failed(f"{name}: [match] names two fighters")
    for part, keys in ((t.get("run", {}), ("lag", "delay", "bot", "tie", "split", "leaves", "held")), (t.get("expect", {}), OF_A_PAIR)):
        if kind != "pairs" and (no := [k for k in keys if k in part]):
            raise Failed(f"{name}: {no[0]} is for two games, in pairs/")
    if kind == "pairs" and "same_fight" in t.get("expect", {}):
        raise Failed(f"{name}: same_fight compares one game's matches; in_step the two games")
    if kind == "pairs" and (why := pair.refused(t)):
        raise Failed(f"{name}: {why}")
    if "same_as_shortcut" in t.get("expect", {}) and kind != "whole":
        raise Failed(f"{name}: same_as_shortcut compares a match picked by hand, in whole/")
    if not t.get("expect"):
        raise Failed(f"{name}: nothing is expected, so it could not fail")
    have = have or areas()
    for c in t.get("covers", []):
        if kind not in {**have["area"], **have.get("fault", {})}.get(c, {}).get("kinds", ()):
            raise Failed(f"{name}: covers {c!r}, which areas.toml does not have for {kind}/")
    if not t.get("covers"):
        raise Failed(f"{name}: 'covers' names what it is a test of (areas.toml)")
    return {"name": name, "kind": kind, **t}


def find(wanted):
    """The names of the tests asked for: 'menus', 'fights/twenty-matches', or none for all."""
    every = sorted(f"{kind}/{n[:-5]}" for kind in KINDS if os.path.isdir(os.path.join(FOLDER, kind))
                   for n in os.listdir(os.path.join(FOLDER, kind)) if n.endswith(".toml"))
    out = []
    for w in wanted:
        w = w.replace("\\", "/").removeprefix("tests/play/").removesuffix(".toml").strip("/")
        some = [n for n in every if n == w or n.startswith(w + "/")]
        if not some:
            raise Failed(f"{w}: no such test (of {', '.join(every)})")
        out += [n for n in some if n not in out]
    return out if wanted else every


# ---- the run -------------------------------------------------------------------------------------

def sequence(steps):
    """A menu test's steps as presses. Each waits for its screen; with 'to', the last press is made again until it led there."""
    out = []
    for s in steps:
        if "mark" in s:
            out.append("@" + s["mark"])
        if "screen" in s:
            out.append("@screen:" + s["screen"])
        if s.get("ready"):
            out.append(menus.READY[s["screen"]])
        if "wait" in s:
            out.append(str(s["wait"]))
        keys = s.get("press", [])
        to = s.get("to")
        mark = to if to and ":" in to else f"screen:{to}"
        for k in keys[:-1] if to else keys:
            out.append(f"30:{k}" + (f"!{mark}" if to else ""))
        if to:
            key, _, hold = keys[-1].partition("/")
            out.append(f"30 @untilmark:{mark}:{key}/{s.get('again', 90)}/{hold or 8}")
    return " ".join(out)


def debug_match(m, second):
    said = [f"p1={m['fighters'][0]}", f"p2={m['fighters'][1]}", "p2=human" if second else "p1=cpu,p2=cpu", f"stage={m.get('stage', 'battle_field')}",
            f"stock={m.get('stock', 9 if second else 1)}", f"time={m.get('minutes', 1)}", "items=off", "hazards=off",
            "c1=0", "c2=0"]   # (a costume not said is the one the cursor left: other textures, other pipelines)
    if not second:
        said.append(f"cpu={m.get('level', 9)}")
    if "form" in m:
        said.append(f"form={m['form']}")
    return ",".join(said)


SWITCHES = {"SSBU_FIXED_SEED": "1", "SSBU_DETERMINISTIC": "1", "SSBU_VOLUME": "0", "SSBU_RENDERER": "vulkan", "SSBU_ERROR_DIALOG": "0",
            "SSBU_WINDOW": "windowed", "SSBU_WINDOW_SIZE": "960x540"}


def environments(test, folder):
    """Each game's switches: one game, or a pair's two."""
    if test["kind"] != "pairs":
        return [environment(test, folder)]
    listed, at = os.path.join(folder, "match.list"), pair.ports()
    workspace.write_if_changed(listed, debug_match(test["match"], True) + "\n")
    base = {**SWITCHES, "SSBU_DEBUG_MATCH_LIST": listed}   # (no SSBU_FIGHT_HASH: it counts a frame run again as another one, and each game runs others again)
    return [pair.environment(test, player, at, base) for player in pair.GAMES]


def environment(test, folder):
    run, rollback = test.get("run", {}), test.get("run", {}).get("rollback", False)
    env = {**SWITCHES, "SSBU_FIGHT_HASH": os.path.join(folder, "fight.txt"), "SSBU_SPEED": str(run.get("speed", 4))}
    if test["kind"] in AS_A_PLAYER:
        env["SSBU_SEQ"] = sequence(test["step"])
        return env
    listed = os.path.join(folder, "match.list")
    workspace.write_if_changed(listed, test.get("line") or debug_match(test["match"], rollback) + "\n")
    if run.get("menus"):
        one, two = menus.to_fights(run.get("matches", 1), rollback)
        one += f" @over:{run.get('matches', 1)}"
    else:
        one, two = menus.through_results(run.get("matches", 1), rollback)
        env["SSBU_SHORTCUT"] = "fight"
    env.update(SSBU_DEBUG_MATCH_LIST=listed, SSBU_SEQ=one)
    if rollback:
        env.update(SSBU_SEQ2=two, SSBU_RB="1", SSBU_RB_NET="loop,2,3,3,0,1000000", SSBU_RB_SEED="1")
    return env


PROGRESS = re.compile(r"\[seq\] screen |\[seq\] mark (?:fight|match|over):|set up: player|the sequence has ended")
ENDED = "the sequence has ended"
LOGIC = re.compile(r"\(logic (\d+)\)")   # the fight's own frame: in a pair's log some 45 frames apart. (Presses count frames run again too, so they cannot name one)
DEMO = "HowToPlayScene"   # what a title left alone goes to by itself: a fight of its own, which is no match of the test


class Reader:
    """One running game: its log read as it comes, until its presses are done. name: in front of what is said of it, for a pair."""
    def __init__(self, process, log, test, name="", left=None, leaves=None):
        self.process, self.log, self.test, self.name, self.left = process, log, test, name, left
        self.leaves, self.closed_at = leaves, None   # (the frame this game is to be closed at in the fight, and the one it was)
        self.at, self.last, self.due, self.match, self.done = 0, time.monotonic(), None, 0, False
        self.measured, self.finals = [], []   # {match, memory and handles} four seconds into each fight; a pair's final hashes, a file a fight

    def step(self, t0):
        """What is new: why it did not get there, or None."""
        gone = self.process.poll() is not None
        with open(self.log, "rb") as f:
            f.seek(self.at)
            new = f.read()
        new = new[:new.rfind(b"\n") + 1]
        self.at += len(new)
        for line in new.decode("utf-8", "replace").splitlines():
            if self.left and "final hashes in" in line and os.path.isfile(self.left):   # (the next fight's end writes over it)
                self.finals.append(f"{os.path.splitext(self.log)[0]}-fight-{len(self.finals) + 1}.txt")
                shutil.move(self.left, self.finals[-1])
            if self.leaves and not self.closed_at and (m := LOGIC.search(line)) and int(m[1]) >= self.leaves:
                if not seen.close(self.process.pid):
                    return "no window to close it by"
                self.closed_at, self.done, self.last = int(m[1]), True, time.monotonic()   # (what is left of it is its exit code: once())
                live.status(f"  {self.last - t0:4.0f} s  {self.name}closed at logic frame {m[1]}")
            if not PROGRESS.search(line):
                continue
            self.last = time.monotonic()
            live.status(f"  {self.last - t0:4.0f} s  {self.name}{line[:110]}")
            if m := re.search(r"mark match:(\d+)", line):
                self.match = int(m[1])
            if "mark fight:" in line:
                self.due = self.last + 4
            if DEMO in line and not any(DEMO in str(s) for s in self.test.get("step", [])):
                return "the title was left alone and the game began its demo"
            self.done = self.done or ENDED in line
        if self.due and time.monotonic() >= self.due:
            self.due = None
            self.measured.append({"match": self.match, "at": round(time.monotonic() - t0, 1), **seen.size(self.process.pid), "kinds": seen.kinds(self.process.pid)})
        if gone and not self.done:
            return f"the game ended by itself, exit {self.process.returncode}"
        stalled = self.test.get("run", {}).get("stalled", 120 if self.test["kind"] == "pairs" else 60)   # (a pair's minute of fight is a minute)
        if not self.done and time.monotonic() - self.last > stalled:
            return f"nothing new for {stalled} s"
        return None


def watch(games, low=None):
    """Reads the games' logs until the presses of each are done: (got there, why not)."""
    t0 = time.monotonic()
    while True:
        for g in games:
            if why := g.step(t0):
                return False, g.name + why
        if all(g.done for g in games):
            return True, None
        if low and (why := low()):
            return False, why
        time.sleep(0.05)


def one(name, config="dev", hidden=False, say=print):
    """Plays one test and judges it. Everything it leaves is in work/reports/played/<kind>-<name>/."""
    test = read(name)
    folder = os.path.join(REPORTS, name.replace("/", "-"))
    shutil.rmtree(folder, ignore_errors=True)
    result, run = once(test, folder, config, hidden, say)
    if test["expect"].get("same_as_shortcut") and result["result"] == PASSED:
        other = os.path.join(folder, "shortcut")
        second = {"name": name, "kind": "fights", "match": {}, "line": by_hand(run), "expect": {}}
        result["shortcut"], run2 = once(second, other, config, hidden, say)
        wrong = result["shortcut"]["why"] or [w for w in (check_as_by_hand(run, run2),) if w]
        result.update(result=FAILED if wrong else PASSED, why=[f"by the shortcut: {w}" for w in wrong])
        result["seconds"] += result["shortcut"]["seconds"]
    result["test"] = name
    with open(os.path.join(folder, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    return result


def once(test, folder, config, hidden, say):
    """One game, or a pair's two: (the result, what each left to look at)."""
    os.makedirs(folder)
    two, when = test["kind"] == "pairs", time.strftime("%Y-%m-%d %H:%M")
    if two and (why := pair.cannot()):
        return {"result": NOT_THERE, "why": [why], "closed": None, "skipped": KINDS[test["kind"]], "seconds": 0, "when": when, "sizes": []}, None
    profiles = [pair.profile(p) for p in pair.GAMES] if two else ["played"]
    for profile in profiles:
        play.fresh_save(config, profile, always=True, say=say)
    t0, games, closed = time.monotonic(), [], [None] * len(profiles)
    try:
        for i, (profile, env) in enumerate(zip(profiles, environments(test, folder))):
            left = pair.hashes_left(i) if two else None
            if left:
                os.makedirs(os.path.dirname(left), exist_ok=True)   # (the game makes no folder for it, and then writes none)
                if os.path.exists(left):
                    os.remove(left)   # (an earlier run's)
            log = os.path.join(folder, f"game-{i + 1}.txt" if two else "log.txt")
            process, _ = play.start(config, profile, hidden=hidden, log=log, args=("--status", "10"), extra=env)
            games.append(Reader(process, log, test, f"game {i + 1}: " if two else "", left,
                                test.get("run", {}).get("leaves") if two and i == pair.OTHER else None))
        there, why = watch(games, pair.low if two else None)
        crashed = [not g.closed_at and g.process.poll() is not None for g in games]
        boxes = [seen.boxes(g.process.pid) for g in games]
        for i, g in enumerate(games):
            if not crashed[i] and not g.closed_at and (not there or test["kind"] in AS_A_PLAYER):
                seen.picture(g.process.pid, os.path.join(folder, ("end" if there else "stuck") + (f"-{i + 1}.png" if two else ".png")))
        if there:
            closed = [None if c else close(g.process, bool(g.closed_at)) for g, c in zip(games, crashed)]
    finally:
        for g in games:
            play.stop(g.process)
    runs = []
    for i, (g, c) in enumerate(zip(games, closed)):
        with open(g.log, encoding="utf-8", errors="replace") as f:
            runs.append({"log": f.read().splitlines(), "folder": folder, "sizes": g.measured, "closed": c, "test": test, "finals": g.finals,
                         "player": i, "boxes": boxes[i], "closed_at": [x.closed_at for x in games]})
    result = judge_pair(test, runs, there, why, crashed) if two else judge(test, runs[0], there, why, crashed[0])
    result.update(closed=closed if two else closed[0], skipped=KINDS[test["kind"]], seconds=round(time.monotonic() - t0), when=when,
                  sizes=[g.measured for g in games] if two else games[0].measured)
    if test.get("run", {}).get("leaves"):
        result["closed_at"] = games[pair.OTHER].closed_at
    return result, runs[0]


def close(process, asked=False):
    """The window closed as a player does it: the exit code, or None when it had to be stopped. asked: it was closed before."""
    if not asked and not seen.close(process.pid):
        return None
    try:
        return process.wait(20)
    except Exception:   # (subprocess.TimeoutExpired, from either kind of process)
        return None


def last_screen(run):
    on = [line.split("screen ", 1)[1] for line in run["log"] if "[seq] screen " in line]
    return on[-1] if on else "no screen yet"


def judge(test, run, there, why, crashed):
    if not there:
        return {"result": FAILED if crashed else NOT_THERE, "why": [f"{why}, on {last_screen(run)}"]}
    expect = {k: v for k, v in test["expect"].items() if k != "same_as_shortcut"}   # (that one takes a second game: one())
    if test.get("match"):   # (who the file says fights is always looked at: a match list the game did not take would pass the rest)
        expect = {"fighters": test["match"]["fighters"], "stage": test["match"].get("stage", "battle_field"), **expect}
    wrong = ["the game ended by itself after the last press"] if crashed else []
    wrong += [w for key, value in expect.items() if (w := CHECKS[key][1](value, run))]
    return {"result": FAILED if wrong else PASSED, "why": wrong}


def judge_pair(test, runs, there, why, crashed):
    """Both games judged each by itself, then the two against each other."""
    wrong = [f"game {i}: {w}" for i, run in enumerate(runs, 1) for w in (pair.elsewhere(run["log"]), pair.check_boxes(run)) if w]
    if not there:
        on = ", ".join(f"game {i} on {last_screen(run)}" for i, run in enumerate(runs, 1))
        return {"result": FAILED if wrong or any(crashed) else NOT_THERE, "why": [*wrong, f"{why} ({on})"]}
    if w := pair.check_in_step(test["expect"].get("in_step"), runs):
        wrong.append(w)
    for i, (run, c) in enumerate(zip(runs, crashed), 1):   # (of a game closed in the fight nothing is asked that only the fight's end shows)
        asked = {k: v for k, v in test["expect"].items() if k != "in_step" and (k in pair.OF_WHO_LEAVES or not run["closed_at"][run["player"]])}
        wrong += [f"game {i}: {w}" for w in judge({**test, "expect": asked}, run, there, why, c)["why"]]
    return {"result": FAILED if wrong else PASSED, "why": wrong}


# ---- what can be expected ---------------------------------------------------------------------------

def check_screens(wanted, run):
    went = [line.split("screen ", 1)[1].strip() for line in run["log"] if "[seq] screen " in line]
    at = 0
    for w in wanted:
        if w not in went[at:]:
            return f"{w} did not come" + (f" after {wanted[wanted.index(w) - 1]}" if at else "") + f": {' > '.join(went)}"
        at += went[at:].index(w) + 1
    return None


def set_up(run):
    """{match: {"fighters": [name, ...], "stage": hash}} as the game set them up, whoever chose."""
    out = {}
    for line in run["log"]:
        if m := re.search(r"match (\d+) set up: stage ([0-9a-f]{10})", line):
            out[int(m[1])] = {"stage": m[2], "fighters": []}
        elif m := re.search(r"match (\d+) set up: player \d+ (\S+) [0-9a-f]{10}", line):
            out[int(m[1])]["fighters"].append(m[2])
    return out


def check_fighters(wanted, run):
    for n, m in set_up(run).items():   # ("*": whoever, where the screens leave one at random)
        if len(m["fighters"]) != len(wanted) or any(w not in ("*", f) for w, f in zip(wanted, m["fighters"])):
            return f"match {n} was {' and '.join(m['fighters'])}, not {' and '.join(wanted)}"
    return None if set_up(run) else "no match was set up"


def check_stage(wanted, run):
    for n, m in set_up(run).items():
        if m["stage"] != f"{seen.hash40('ui_stage_' + wanted):010x}":
            return f"match {n} was on another stage than {wanted}"
    return None if set_up(run) else "no match was set up"


def check_matches(wanted, run):
    over = {m[1] for line in run["log"] if (m := re.search(r"\[seq\] mark over:(\d+)", line))}
    return None if len(over) == wanted else f"{len(over)} matches were played to their end, not {wanted}"


def fights(path, frames):
    """The fights of a hash log, each its lines without the running hash, up to that frame."""
    out, before = [], 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"F (\d+) e (-?\d+) (.*?) H \w+", line)
            if not m:
                continue
            n = int(m[1])
            if n == 1 and before != 1:
                out.append([])
            before = n
            if n <= frames and out:
                out[-1].append((n, m[2], m[3]))
    return out


def check_same_fight(wanted, run):
    """Every match the first one's, line by line, as long as its clock runs."""
    if not wanted:
        return None
    minutes, matches = run["test"]["match"].get("minutes", 1), run["test"].get("run", {}).get("matches", 1)
    every = fights(os.path.join(run["folder"], "fight.txt"), minutes * 60 * FPS)
    if len(every) < max(2, matches):
        return f"{len(every)} fights to compare, not {max(2, matches)}"
    for i, f in enumerate(every[1:], 2):
        for a, b in zip(every[0], f):
            if a != b:
                return f"match {i} differs from the first at frame {a[0]}: {a[2][:70]} | {b[2][:70]}"
        if len(f) != len(every[0]):
            return f"match {i} has {len(f)} lines, the first {len(every[0])}"
    return None


def by_hand(run):
    """The line of a match list that sets the first match of a run as it was picked on the screens. Rules, items and hazards are not in it:
    they are to be the save's, as on the screens."""
    m = set_up(run)[1]
    who = [re.search(r"player (\d) (\S+) \w+ colour (\d+) (\w+)", line) for line in run["log"] if "match 1 set up: player" in line]
    stage = next(k for k in STAGES if f"{seen.hash40('ui_stage_' + k):010x}" == m["stage"])
    return ",".join([f"stage={stage}"] + [f"p{w[1]}={w[2]},p{w[1]}={w[4]},c{w[1]}={w[3]}" for w in who]) + "\n"


STAGES = ("battle_field", "end")   # those a test has picked by hand so far


def check_as_by_hand(run, other):
    """The fight of both, line by line, as long as the clock runs (2:30 in a new save's rules)."""
    frames = 150 * FPS
    a, b = (fights(os.path.join(r["folder"], "fight.txt"), frames) for r in (run, other))
    if not a or not b:
        return "a fight is missing"
    if set_up(run)[1] != set_up(other)[1]:
        return f"another match: {set_up(other)[1]}, by hand {set_up(run)[1]}"
    for x, y in zip(a[0], b[0]):
        if x != y:
            return f"not the same fight, from frame {x[0]}: by hand {x[2][:70]} | {y[2][:70]}"
    if len(a[0]) != len(b[0]) or len(a[0]) < 2 * 60 * FPS:
        return f"{len(b[0])} lines to compare with {len(a[0])} by hand"
    return None


def middle(values):
    return sorted(values)[len(values) // 2]


KEYBOARD = 21   # the handles Windows takes, once, for a window that gets the keyboard for the first time (its text input). Measured 2027-01-01


def handles(sizes):
    """The handles at each match, without KEYBOARD from the match on where they came: somebody clicked the game's window then. They are known
    by their kinds, and left out once, so what else grows still counts."""
    out, left_out = [x["handles"] for x in sizes], False
    for i in range(1, len(sizes)):
        a, b = (sizes[k].get("kinds") or {} for k in (i - 1, i))
        more = {k: b.get(k, 0) - a.get(k, 0) for k in ("IoCompletionReserve", "WaitCompletionPacket")}
        if a and not left_out and more["IoCompletionReserve"] == 1 and more["WaitCompletionPacket"] >= 5:
            left_out, step = True, max(0, min(KEYBOARD, sizes[i]["handles"] - sizes[i - 1]["handles"]))
            out[i:] = [n - step for n in out[i:]]
    return out


def growth(run, key):
    """From the matches after the first two fifths to the last ones, the middle of each: what the first matches load once is no growth."""
    s = handles(run["sizes"]) if key == "handles" else [x[key] for x in run["sizes"]]
    if len(s) < 6:
        return None
    start = len(s) * 2 // 5
    part = max(1, min(5, (len(s) - start) // 2))
    return middle(s[-part:]) - middle(s[start:start + part])


def more_of(run):
    """Which kinds of handles there are more of at the last match than after the first two fifths: ' (+12 Event, +8 Thread)'."""
    s = [x.get("kinds") or {} for x in run["sizes"]]
    a, b = s[len(s) * 2 // 5], s[-1]
    more = sorted(((n - a.get(k, 0), k) for k, n in b.items() if n > a.get(k, 0)), reverse=True) if a else []
    return f" ({', '.join(f'+{n} {k}' for n, k in more)}; by match: result.json)" if more else ""


def check_grows(key, unit):
    def check(limit, run):
        g = growth(run, key)
        if g is None:
            return f"too few matches to see whether {key} grows"
        return f"{key} grew by {g}{unit}, more than {limit}" + (more_of(run) if key == "handles" else "") if g > limit else None
    return check


def check_rolled_back(wanted, run):
    n = sum("the fight's first rollback: from" in line for line in run["log"])
    return None if n >= wanted else f"{n} fights rolled back, not {wanted}: rollback was not tested"


def check_refused(limit, run):
    bad = [line for line in run["log"] if re.search(r"ROLLBACK IMPOSSIBLE|refused for good|load refused|rollback[^;]* refused \(", line)]
    return f"{len(bad)} rollbacks refused: {bad[0][:160]}" if len(bad) > limit else None


def check_closed(wanted, run):
    return None if not wanted or run["closed"] == 0 else f"the window was closed and the game did not end well (exit {run['closed']})"


CHECKS = {   # {what a file can expect: (its type, check(value, run) -> what is wrong or None)}
    "screens": (list, check_screens),
    "fighters": (list, check_fighters),
    "stage": (str, check_stage),
    "matches": (int, check_matches),
    "same_fight": (bool, check_same_fight),
    "growth_mb": (int, check_grows("mb", " MB")),
    "growth_handles": (int, check_grows("handles", "")),
    "rolled_back": (int, check_rolled_back),
    "refused_rollbacks": (int, check_refused),
    "closes": (bool, check_closed),
    "same_as_shortcut": (bool, None),   # (a second game: one())
    "in_step": (bool, None),   # (both games at once: judge_pair)
    "resyncs": (int, pair.check_resyncs),
    "desyncs": (int, pair.check_desyncs),
    "reports": (bool, pair.check_reports),
    "sudden_deaths": (int, pair.check_sudden_deaths),
    "gone": (int, pair.check_gone),
    "waited": (bool, pair.check_waited),
}
OF_A_PAIR = ("in_step", "resyncs", "desyncs", "reports", "sudden_deaths", "gone", "waited")


# ---- what has no test ------------------------------------------------------------------------------

def gaps(tests, have):
    """[(area or fault, kind, what it is)] that no file covers."""
    covered = {(c, t["kind"]) for t in tests for c in t["covers"]}
    return [(name, kind, a["about"]) for part in ("area", "fault") for name, a in have.get(part, {}).items() for kind in a["kinds"] if (name, kind) not in covered]


def last(name):
    try:
        with open(os.path.join(REPORTS, name.replace("/", "-"), "result.json"), encoding="utf-8") as f:
            r = json.load(f)
        return f"{r['result']} on {r['when']}"
    except (OSError, ValueError, KeyError):
        return "not played here yet"


def main(a, say):
    tests = find(a.tests)
    if a.gaps or a.list:
        every = [read(n) for n in find([])]
        if a.list:
            for t in every:
                say(f"  {t['name']:36} {last(t['name']):36} {t.get('about', '')}")
        if a.gaps:
            missing = gaps(every, areas())
            for name, kind, about in missing:
                say(f"  no {kind + ' test':12} {name:20} {about}")
            say(f"{len(missing)} gaps, {len(every)} tests")
        return 0
    if workspace.SYSTEM != "windows":
        say("played tests are for Windows so far")
        return 1
    for n in tests:
        read(n)   # (all of them before the first game)
    if not a.no_build:
        from . import engine
        done = engine.build("dev", say=say, quiet=True)
        if done["note"]:
            say(done["note"])
            return 1
    bad = 0
    for n in tests:
        r = one(n, hidden=a.hidden, say=say)
        bad += r["result"] != PASSED
        say(f"{r['result'].upper() if r['result'] != PASSED else 'passed'}  {n}  ({r['seconds']} s; {r['skipped']})")
        for w in r["why"]:
            say(f"    {w}")
        if r["result"] != PASSED:
            say(f"    {os.path.join(REPORTS, n.replace('/', '-'))}")
    return 1 if bad else 0
