#!/usr/bin/env python3
"""dev: the one command for working on OpenSmash Next.

    dev setup                 fetch the pinned tools (toolchain.toml) into work/toolchain
    dev doctor                what this PC has, what it lacks, and the command for each
    dev game --from <dump>    the recompiled game, once, from your own game files
    dev build [app|all]       the engine, in seconds; or the desktop app
    dev run                   the game, on data of its own
    dev log                   the game's log as it is written, for a second terminal
    dev app                   the desktop app and the game, in a test install of their own
    dev test [paths]          the tests this PC can run
    dev play-test [names]     the tests that play the game
    dev bench <what>          measure, keep the numbers, compare them
    dev clean <what>          take generated files away

`dev <command> --help` says the rest. Everything generated is in work/ (tools/build/workspace.py)."""
import argparse
import os
import shutil
import sys
import time

# (realpath on Windows: tools/build/workspace.py ROOT)
TOOLS = os.path.dirname(os.path.dirname((os.path.realpath if os.name == "nt" else os.path.abspath)(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
OLDEST_PYTHON = (3, 11)


def say(text=""):
    from build import live
    live.clear()
    print(text, flush=True)


def setup(a):
    from build import toolchain
    toolchain.setup(a.only, a.all, a.accept_microsoft_licence, say)
    return 0


def doctor(a):
    """What is here and what is not. Exit 1 when something the engine needs is missing."""
    import platform
    from build import game, toolchain, workspace
    missing = 0

    def row(ok, what, fix="", must=True):
        nonlocal missing
        missing += not ok and must
        say(f"  {'ok     ' if ok else 'MISSING' if must else '-      '} {what}" + (f"   -> {fix}" if not ok and fix else ""))
    say(f"{workspace.SYSTEM}, Python {platform.python_version()}, {os.cpu_count()} processors, "
        f"{shutil.disk_usage(workspace.ROOT).free / 1e9:.0f} GB free")
    say("tools (toolchain.toml):")
    for p in toolchain.parts():
        if p.name == "dotnet":
            row(bool(toolchain.dotnet()), f".NET SDK {p.accepts} or newer, for the desktop app", "dev setup", False)
        else:
            row(p.there(), f"{p.name} {p.version}", "dev setup")
    row(toolchain.python_there(), "the project's Python environment, for the tests", "dev setup")
    if workspace.SYSTEM == "windows":
        row(toolchain.visual_studio() or bool(toolchain.winsysroot()), "Microsoft's C runtime and Windows SDK", "dev setup --accept-microsoft-licence")
    if workspace.SYSTEM == "linux":
        import glob
        for header, package in (("/usr/include/SDL2/SDL.h", "libsdl2-dev"), ("/usr/include/c++/*/exception", "libstdc++-14-dev"), ("/usr/include/stdio.h", "libc6-dev")):
            row(bool(glob.glob(header)), f"{package} (the system's)", f"install {package}, or your distribution's name for it")
    if workspace.SYSTEM == "macos":
        row(shutil.which("xcrun") is not None, "Apple's Command Line Tools", "xcode-select --install")
    say("the game:")
    why = game.stale() if not missing else "not checked without the tools"
    row(not why, "a game library made for these sources", (why or "") + ": dev game", False)
    say("the engine:")
    for config in ("dev", "release"):
        built = os.path.isfile(os.path.join(workspace.engine(config), "build.ninja"))
        row(built, f"{config}, in {os.path.relpath(workspace.engine(config), workspace.ROOT)}", "dev build" + (" --release" if config == "release" else ""), False)
    say("ready" if not missing else f"{missing} missing")
    return 1 if missing else 0


def game(a):
    from build import game as g
    if a.made_up:
        say(g.made_up(a.jobs))
        return 0
    if a.source:
        g.bring(a.source, say)
    why = g.stale()
    if not why and not a.source:
        say(f"the game library is up to date: {g.library()}")
        return 0
    t0 = time.monotonic()
    say(g.build(a.jobs, say))
    say(f"in {(time.monotonic() - t0) / 60:.1f} min")
    return 0


def build_app(a):
    """The desktop app; all dotnet writes goes to work/app."""
    import subprocess
    from build import toolchain, workspace
    if not toolchain.dotnet():
        say("no .NET SDK: dev setup --only app")
        return 1
    r = subprocess.run([toolchain.dotnet(), "build", os.path.join(workspace.ROOT, "OpenSmash.Avalonia", "OpenSmash.csproj"), "-c", "Release" if a.release else "Debug",
                        "--artifacts-path", workspace.path("app"), "-v", "quiet", "-nologo", "-clp:ErrorsOnly;Summary"],
                       env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"})
    if not r.returncode:
        say(workspace.path("app", "bin"))
    return r.returncode


def build(a):
    if a.what in ("app", "all"):
        code = build_app(a)
        if code or a.what == "app":
            return code
    from build import engine
    done = engine.build("release" if a.release else "dev", jobs=a.jobs, say=say)
    s = done["seconds"]
    say(f"{done['program']}\n{done['sources']} sources for {done['isa']}, id {done['id']}, {sum(s.values()):.1f} s"
        + (f"\nnote: {done['note']}" if done["note"] else ""))
    return 0


def run(a):
    import subprocess
    from build import engine, live, play, workspace
    if a.console and workspace.SYSTEM != "windows":
        say("--console is for Windows; here: dev log, in a second terminal")
        return 1
    config = "release" if a.release else "dev"
    if not a.no_build:
        done = engine.build(config, say=say, quiet=True)
        if done["note"]:
            say(done["note"])
            return 1
    process, log = play.start(config, a.profile, a.hidden, a.args)
    say(f"process {process.pid}, log {log}")
    how = a.log or ("short" if live.on() and not a.console else "off")
    if a.console:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "log", "--profile", a.profile, "--pid", str(process.pid), *(["--all"] if how == "all" else [])],
                         creationflags=subprocess.CREATE_NEW_CONSOLE)
        how = "off"
    return watched(process, live.Log(log, how == "all") if how != "off" else None, a.seconds)


def watched(process, view, seconds=None):
    """The game until it ends, what it says shown on the way."""
    from build import play
    t0 = time.monotonic()

    def rest():
        if view:
            view.show(say, last=True)
            view.left_out(say)
    try:
        while (code := process.poll()) is None:
            if view:
                view.show(say)
            if seconds and time.monotonic() - t0 > seconds:
                play.stop(process)
                rest()
                say(f"stopped after {seconds:g} s")
                return 0
            time.sleep(0.1)
    except KeyboardInterrupt:
        play.stop(process)
        rest()
        return 130
    rest()
    say(f"ended, exit {code}")
    return code


def log(a):
    """In a terminal of its own, over as many runs as come; with --pid (dev run --console) until that game has ended."""
    from build import live, play, workspace
    view = live.Log(os.path.join(workspace.run(a.profile), "log.txt"), a.all)
    if a.pid:
        os.system(f"title OpenSmash Next: {a.profile}")
        process = play.Process(a.pid)
        if process.handle:
            code = watched(play.Game(process, view.file), view)
        else:   # (its number is gone, and its exit code with it)
            view.show(say, last=True)
            say("the game had ended before this window opened: dev run says its exit code")
            code = 1
        input("Enter closes this window")
        return code
    say(f"{view.file} (Ctrl+C ends this)")
    try:
        while True:
            view.show(say)
            time.sleep(0.1)
    except KeyboardInterrupt:
        return 0


def app(a):
    from build import app as desktop, engine
    config = "release" if a.release else "dev"
    if not a.no_build:
        code = build_app(a)
        if code:
            return code
        done = engine.build(config, say=say, quiet=True)
        if done["note"]:
            say(done["note"])
            return 1
    return desktop.run(config, a.release, say, a.seconds)


def test(a):
    from build import testing
    if a.last:
        return testing.last(say)
    return testing.run(a.paths, a.strict, a.jobs, a.limit, a.report, say)


def play_test(a):
    from build import played
    return played.main(a, say)


def bench(a):
    from build import bench as b
    return b.main(a, say)


def clean(a):
    """Only folders of work/, by name."""
    from build import workspace
    for what in a.what:
        folder = workspace.path({"engine": "engine", "game": "game", "runs": "run", "tools": "toolchain", "made-up": "made-up", "install": "install"}[what])
        if what == "game" and not a.yes:
            say("the game takes the longest to make again: dev clean game --yes")
            return 1
        if os.path.isdir(folder):
            shutil.rmtree(folder)
            say(f"removed {folder}")
    return 0


def parser():
    p = argparse.ArgumentParser(prog="dev", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True, metavar="command")

    def command(name, does, help):
        c = sub.add_parser(name, help=help, description=help)
        c.set_defaults(does=does)
        return c
    c = command("setup", setup, "fetch the pinned tools")
    c.add_argument("--only", nargs="+", choices=("engine", "app"), help="for one part of the project")
    c.add_argument("--all", action="store_true", help="the .NET SDK too, where the system's would do")
    c.add_argument("--accept-microsoft-licence", action="store_true", help="you accept Microsoft's licence for its C runtime and Windows SDK, fetched where Visual Studio is not installed")
    command("doctor", doctor, "what this PC has and what it lacks")
    c = command("game", game, "make the game library from your own game files")
    c.add_argument("--from", dest="source", help="a dump/ folder set up before; only read")
    c.add_argument("--made-up", action="store_true", help="the made-up game of the build's own tests, which needs no game files")
    c.add_argument("--jobs", type=int)
    c = command("build", build, "build the engine, or the desktop app")
    c.add_argument("what", nargs="?", choices=("engine", "app", "all"), default="engine")
    c.add_argument("--release", action="store_true", help="without debug information")
    c.add_argument("--jobs", type=int)
    c = command("run", run, "build the engine and start the game, on data of its own")
    c.add_argument("--release", action="store_true")
    c.add_argument("--profile", default="dev", help="whose save and settings (work/run/<profile>)")
    c.add_argument("--hidden", action="store_true", help="no window and no sound")
    c.add_argument("--seconds", type=float, help="stop it after that long")
    c.add_argument("--no-build", action="store_true")
    c.add_argument("--log", choices=("short", "all", "off"), help="how much of the game's log is shown here (default: short, in a terminal)")
    c.add_argument("--console", action="store_true", help="the log in a window of its own (Windows)")
    c.add_argument("args", nargs=argparse.REMAINDER, help="-- and then the program's own arguments")
    c = command("log", log, "show the game's log as it is written")
    c.add_argument("--profile", default="dev", help="whose (work/run/<profile>)")
    c.add_argument("--all", action="store_true", help="the lines about single shaders too")
    c.add_argument("--pid", type=int, help=argparse.SUPPRESS)
    c = command("app", app, "build both and open the desktop app, in a test install of its own (Windows)")
    c.add_argument("--release", action="store_true")
    c.add_argument("--seconds", type=float, help="close it after that long")
    c.add_argument("--no-build", action="store_true")
    c = command("test", test, "run the tests")
    c.add_argument("paths", nargs="*", help="files or folders of tests/ (default: all)")
    c.add_argument("--strict", action="store_true", help="a skipped file fails the run (CI)")
    c.add_argument("--jobs", type=int)
    c.add_argument("--limit", type=int, default=300, help="seconds for one file")
    c.add_argument("--report", help="write the results there, as JSON, and not in work/reports/tests/ as every run does")
    c.add_argument("--last", action="store_true", help="tell the last run's results again, and run nothing")
    c = command("play-test", play_test, "play the game and check what came of it (tests/play/)")
    c.add_argument("tests", nargs="*", help="a kind or a test: menus, fights/twenty-matches (default: all)")
    c.add_argument("--list", action="store_true", help="the tests, and how each went here last")
    c.add_argument("--gaps", action="store_true", help="what has no test yet")
    c.add_argument("--hidden", action="store_true", help="no window and no sound (and no picture where it gets stuck)")
    c.add_argument("--no-build", action="store_true")
    c = command("bench", bench, "measure, keep the numbers, compare them")
    c.add_argument("what", choices=("build", "startup", "match", "compare", "accept"))
    c.add_argument("--runs", type=int, help="repeat it (the middle one counts)")
    c.add_argument("--release", action="store_true")
    c.add_argument("--seconds", type=float, default=10, help="match: of play")
    c.add_argument("--fighters", default="mario,fox", help="match: who")
    c.add_argument("--renderer", choices=("vulkan", "d3d11"), default="vulkan", help="startup, match: which one draws")
    c.add_argument("--show", action="store_true", help="match: in a window")
    c.add_argument("reports", nargs="*", help="compare: two reports, or one against the accepted")
    c = command("clean", clean, "remove generated files")
    c.add_argument("what", nargs="+", choices=("engine", "game", "runs", "tools", "made-up", "install"))
    c.add_argument("--yes", action="store_true")
    return p


def main(argv=None):
    if sys.version_info < OLDEST_PYTHON:
        sys.exit(f"Python {'.'.join(map(str, OLDEST_PYTHON))} or newer is needed; this is {sys.version.split()[0]}")
    a = parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")   # (a log line can have letters the terminal has not)
    if getattr(a, "args", None) and a.args[0] == "--":
        a.args = a.args[1:]
    from build import live, toolchain
    if a.command not in ("setup", "clean"):
        toolchain.use()
    try:
        return a.does(a) or 0
    except Exception as e:
        if type(e).__name__ not in ("Failed", "LinkFailed", "ValueError"):
            raise
        live.clear()
        print(f"dev {a.command}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
