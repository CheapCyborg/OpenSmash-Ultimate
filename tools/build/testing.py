"""`dev test`: the one test runner. Every file is a process of its own, several at a time.

A test file says what it needs in a module-level tuple, read without running it:

    NEEDS = ("game",)

    cc         the C compiler of this system: the workspace's own. A test that does not say so finds what the PC has
    game       a built game library (`dev game`)
    dotnet     the .NET SDK
    windows, linux, macos   that system

A need this PC does not meet is a SKIP with its reason, never a failure; --strict makes it one. A file that fails beside
many others is run once more beside few: if it then passes, it is reported as such, since a test that cannot run beside
others is a defect of the test.

Every run keeps its report, work/reports/tests/tests-<when>.json (the last KEPT of them; --report: there instead). It is
written as results come, so a run that is stopped leaves what it had. `dev test --last` tells the last one again."""
import ast
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from . import live, toolchain, workspace

ROOT = workspace.ROOT
TESTS = os.path.join(ROOT, "tests")
DOTNET = ("core", "desktop", "desktop-native", "launcher_localization", "launcher_settings", "launcher_yuzu_ui")
SYSTEM_NEEDS = {"desktop-native": ("windows",), "launcher_localization": ("windows",), "launcher_settings": ("windows",),
                "launcher_yuzu_ui": ("windows",)}
LONG = {"tests/desktop": 1500}   # seconds, where one file may take longer than the others (about 13 minutes on 16 processors)
FEW = 3                          # how many run beside each other the second time
RUNNING = {}                     # {test: when it began}, for the line at the bottom
BUILDING = threading.Lock()      # the C# checks build the same projects into the same folders: one after the other


def needs_of(file):
    """The NEEDS a Python test file declares, or ()."""
    with open(file, encoding="utf-8") as f:
        tree = ast.parse(f.read(), file)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "NEEDS" for t in node.targets):
            return tuple(ast.literal_eval(node.value))
    return ()


def unmet(needs):
    """Why this PC cannot run a test with these needs, or None."""
    for need in needs:
        if need in workspace.SYSTEMS:
            if need != workspace.SYSTEM:
                return f"it is for {need}"
        elif need == "game":
            from . import game
            if not os.path.isfile(game.library()):
                return "it needs a game library: dev game"
        elif need == "dotnet":
            if not toolchain.dotnet():
                return "it needs the .NET SDK: dev setup"
        elif need == "cc":
            if not toolchain.compiler_there():
                return "it needs the compiler: dev setup"
        else:
            raise SystemExit(f"NEEDS names {need!r}, which tools/build/testing.py does not know")
    return None


def find(paths):
    """[(name, command, needs)] of every test under `paths` (default: all)."""
    wanted = [os.path.abspath(p) for p in paths] or [TESTS]
    for p in wanted:
        if not os.path.exists(p):
            raise SystemExit(f"{p}: no such test")

    def inside(p):
        return any(os.path.normcase(p) == os.path.normcase(w) or os.path.normcase(p).startswith(os.path.normcase(w) + os.sep) for w in wanted)
    found = []
    for folder, dirs, files in os.walk(TESTS):
        dirs[:] = sorted(d for d in dirs if d not in ("bin", "obj", "__pycache__"))
        for n in sorted(files):
            full = os.path.join(folder, n)
            if n.startswith("test_") and n.endswith(".py") and inside(full):
                rel = os.path.relpath(full, ROOT).replace("\\", "/")
                found.append((rel, [toolchain.python(), "-m", "unittest", "discover", "-s", folder, "-p", n], needs_of(full)))
    for name in DOTNET:
        folder = os.path.join(TESTS, name)
        if os.path.isdir(folder) and (inside(folder)):
            found.append((f"tests/{name}", ["dotnet", "run", "--project", folder, "-c", "Release"], ("dotnet", *SYSTEM_NEEDS.get(name, ()))))
    return found


def ended(command, env, limit, heard=None):
    """(exit code, what it said) of a command, stopped with everything it started after `limit` seconds. heard: gets each line as it comes."""
    apart = {} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **apart)
    said = []

    def read():
        for line in p.stdout:
            said.append(line.decode("utf-8", "replace"))
            if heard:
                heard(said[-1].rstrip())
    reader = threading.Thread(target=read, daemon=True)
    end = time.monotonic() + limit
    reader.start()
    reader.join(limit)   # (until nobody holds the pipe any more: what the test started, too)
    late = reader.is_alive()
    if not late:
        try:
            p.wait(max(1, end - time.monotonic()))   # (one that closed its output can still run)
        except subprocess.TimeoutExpired:
            late = True
    if late:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            import signal
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        p.kill()
        reader.join(10)   # (something it started may have left its group and hold the pipe)
    if not reader.is_alive():
        p.stdout.close()
    code, text = p.wait(), "".join(said)
    return (1, text + f"\nstopped after {limit} s") if late else (code, text)


def one(test, limit, heard=None):
    name, command, needs = test
    why = unmet(needs)
    if why:
        return {"test": name, "result": "skip", "why": why, "seconds": 0, "ran": 0}
    limit = max(limit, LONG.get(name, 0))
    t0 = time.monotonic()
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONPATH=TESTS, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1")
    if not {"cc", "game"} & set(needs):
        for name_ in toolchain.ADDED:
            env.pop(name_, None)
    if heard:
        env["PYTHONUNBUFFERED"] = "1"
        command = [*command, "-v"] if command[0] != "dotnet" else command
    code, said = 0, ""
    if command[0] == "dotnet":
        command = [toolchain.dotnet(), *command[1:]]
        with BUILDING:
            code, said = ended([command[0], "build", *command[3:], "-v", "q"], env, limit, heard)
        command.insert(2, "--no-build")
    if not code:
        code, said = ended(command, env, limit, heard)
    ran = re.search(r"^Ran (\d+) test", said, re.M)
    skipped = re.search(r"skipped=(\d+)", said)
    if ran and skipped and code in (0, 5) and int(ran.group(1)) <= int(skipped.group(1)):   # (its own unittest.SkipTest)
        return {"test": name, "result": "skip", "why": "it skips itself here (its own unittest.SkipTest)", "seconds": round(time.monotonic() - t0, 1), "ran": 0}
    return {"test": name, "result": "pass" if code == 0 else "fail", "seconds": round(time.monotonic() - t0, 1),
            "ran": int(ran.group(1)) if ran else 0, "skipped": int(skipped.group(1)) if skipped else 0,
            **({"output": said[-6000:]} if code else {})}


KEPT = 20


def reports():
    """The reports the runner kept by itself, oldest first."""
    folder = workspace.path("reports", "tests")
    names = sorted(n for n in (os.listdir(folder) if os.path.isdir(folder) else ()) if re.fullmatch(r"tests-\d{8}-\d{6}\.json", n))
    return [os.path.join(folder, n) for n in names]


def shown(path):
    try:
        return os.path.relpath(path, ROOT)
    except ValueError:   # (another drive)
        return path


def told(results, say, outputs=True, seconds=None):
    """What a run's results say at its end; the exit code but for --strict."""
    count = {k: [r for r in results if r["result"] == k] for k in ("pass", "alone", "skip", "fail")}
    for r in count["alone"]:
        say(f"ALONE {r['test']}: {r['why']}")
    whys = {}
    for r in count["skip"]:
        whys[r["why"]] = whys.get(r["why"], 0) + 1
    for why, n in sorted(whys.items()):
        say(f"SKIP  {n} file{'s' if n != 1 else ''}: {why}")
    for r in count["fail"]:
        if outputs:
            say(f"\n==== {r['test']}\n{r.get('output', '')[-2500:]}")
    if seconds is None:
        seconds = sum(r["seconds"] for r in results)
    say(f"\n{len(count['pass']) + len(count['alone'])} of {len(results)} test files passed ({sum(r['ran'] for r in results)} tests), "
        f"{len(count['fail'])} failed, {len(count['skip'])} skipped, in {seconds:.0f} s")
    return count


def last(say=print):
    """The last run's report told again, and nothing run."""
    kept = reports()
    if not kept:
        say("no run has kept a report yet")
        return 1
    with open(kept[-1], encoding="utf-8") as f:
        results = json.load(f)
    say(f"{shown(kept[-1])} (the files' own seconds are added up: the run took less)")
    count = told(results, say)
    for r in count["fail"]:
        say(f"FAIL  {r['test']}")
    return 1 if count["fail"] else 0


def run(paths=(), strict=False, jobs=None, limit=300, report=None, say=print):
    """Run them; returns the exit code. report: written there as JSON, and not among the kept ones."""
    tests = find(paths)
    if not tests:
        say("no tests there")
        return 1
    if not report:
        for old in reports()[:-(KEPT - 1)]:
            os.remove(old)
        report = workspace.path("reports", "tests", time.strftime("tests-%Y%m%d-%H%M%S.json"))
    jobs = jobs or max(2, min(12, (os.cpu_count() or 4) - 4))
    t0, results = time.monotonic(), []

    def keep():
        os.makedirs(os.path.dirname(os.path.abspath(report)), exist_ok=True)
        with open(report, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=1)

    heard = say if live.on() and len(tests) == 1 else None   # (one alone: what it says, as it says it)

    def begin(test):
        RUNNING[test[0]] = time.monotonic()
        try:
            return one(test, limit, heard)
        finally:
            RUNNING.pop(test[0], None)

    def each(some, at_once):
        with ThreadPoolExecutor(at_once) as pool:
            left = {pool.submit(begin, t) for t in some}
            while left:
                done, left = wait(left, 0.5, FIRST_COMPLETED)
                for job in done:
                    yield job.result()
                now = sorted((t, n) for n, t in list(RUNNING.items()))
                if not heard:
                    live.status(f"  {len(some) - len(left)} of {len(some)} done, {time.monotonic() - t0:.0f} s; running: "
                                + ", ".join(f"{n.removeprefix('tests/')} ({time.monotonic() - t:.0f} s)" for t, n in now))
    # the C# checks first: they are the longest, and the end of a run should not wait for one of them
    for r in each(sorted(tests, key=lambda t: t[1][0] != "dotnet"), jobs):
        results.append(r)
        keep()
        if r["result"] == "fail":
            say(live.colour("FAIL", "red") + f"  {r['test']} ({r['seconds']} s)")
        elif r["result"] == "pass" and live.on() and not heard:
            say(live.colour("pass", "green") + f"  {r['test']} ({r['ran']} tests, {r['seconds']} s)")
    failed = {r["test"]: r for r in results if r["result"] == "fail"}
    if len(tests) > FEW and jobs > FEW and failed:
        for r in each([t for t in tests if t[0] in failed and t[1][0] != "dotnet"], FEW):
            if r["result"] == "pass":
                failed[r["test"]].update(result="alone", why="it fails beside many tests and passes beside few")
    results.sort(key=lambda r: r["test"])
    keep()
    count = told(results, say, not heard, time.monotonic() - t0)
    if count["fail"] or len(results) > 1:
        say(f"each file's result: {shown(report)}" + (" (dev test --last)" if os.path.dirname(report) == workspace.path("reports", "tests") else ""))
    return 1 if count["fail"] or (strict and count["skip"]) else 0
