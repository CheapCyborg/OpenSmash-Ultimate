"""`dev app`: the desktop app on this checkout's engine, to try what a player sees: the shaders' preparation, Play, a match.

It opens an install of its own, work/install, laid out as a player's: this checkout's tools, runtime and media, the engine
just built, the game's modules, a save and settings of its own. Nothing of a player's install is read by it or written.

It keeps a development run's rules (play.py) with what the app has for them: the lobby is "off" and the official one's
place is taken by this PC, sign-in has no service, updates and reports are off, and every download goes to a closed port.
Pages a person opens in the browser, or under Browse mods, are not covered."""
import os
import shutil
import subprocess
import time

import saved_settings

from . import engine, live, play, workspace

FOLDERS = ("tools", "engine", "media", "third_party")
NOWHERE = "http://127.0.0.1:9"


def install():
    return workspace.path("install")


def program(release=False):
    return workspace.path("app", "bin", "OpenSmash", "release" if release else "debug", "OpenSmash.Avalonia.exe")


def environment(root):
    """The app's, and through it the game's and the tools'."""
    # (the compiler, which toolchain.use() named, is for the shaders' tool. Every other setting of the caller's stays out:
    # OSN_GAME_DIR would send that tool to work/game)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("SSBU_", "OSN_", "OPENSMASH_", "PYTHON")) or k in ("SSBU_CLANG", "OSN_WINSYSROOT")}
    env.update(HTTP_PROXY=NOWHERE, HTTPS_PROXY=NOWHERE, ALL_PROXY=NOWHERE, NO_PROXY="127.0.0.1,localhost",
               OPENSMASH_UPDATE="off", OPENSMASH_FORCED_UPDATE="0", OPENSMASH_STALE_CHECK="0", OPENSMASH_SETUP_REPORTS="0", OPENSMASH_BETA_DATA="0",
               OPENSMASH_SUPABASE_URL=NOWHERE, OPENSMASH_SUPABASE_KEY="none", OPENSMASH_ONLINE_COUNT="lobby",
               OPENSMASH_SETTINGS_DIR=os.path.join(root, "app-data"),   # (which install the app opens the next time is written there)
               OPENSMASH_ARENA_INSTALL_PATH_FILE=os.path.join(root, "app-data", "no-arena.txt"),
               SSBU_OFFICIAL_LOBBY="127.0.0.1:9", SSBU_DISCORD="0", SSBU_BETA_DATA="0",
               OPENSMASH_BUILT_BY_DEV="1", SSBU_COMPACT="shaders", PYTHONUTF8="1")
    return env


def sources(root):
    """This checkout's files of FOLDERS, those not committed yet too; an engine file that was moved or removed here goes there too."""
    names = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard", *FOLDERS], cwd=workspace.ROOT, capture_output=True, check=True)
    have = set()
    for name in names.stdout.decode("utf-8").split("\0"):
        src = os.path.join(workspace.ROOT, name)
        if name and os.path.isfile(src):
            put(src, os.path.join(root, name))
            have.add(os.path.normcase(os.path.join(root, os.path.normpath(name))))
    shutil.rmtree(os.path.join(root, "runtime"), ignore_errors=True)   # (the engine's folder until phase B1)
    for folder, _, files in os.walk(os.path.join(root, "engine"), topdown=False):
        for name in files:
            if os.path.normcase(os.path.join(folder, name)) not in have:
                os.remove(os.path.join(folder, name))
        if not os.listdir(folder):
            os.rmdir(folder)


def put(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    engine.copy_if_other(src, dst)


def python(root):
    """The project's Python where the app looks for an install's own: the same one, its packages named, not copied."""
    ours, theirs = workspace.toolchain("python"), os.path.join(root, "deps", "venv")
    for name in ("pyvenv.cfg", os.path.join("Scripts", "python.exe"), os.path.join("Scripts", "pythonw.exe")):
        put(os.path.join(ours, name), os.path.join(theirs, name))
    workspace.write_if_changed(os.path.join(theirs, "Lib", "site-packages", "toolchain.pth"), os.path.join(ours, "Lib", "site-packages") + "\n")
    workspace.write_if_changed(os.path.join(theirs, ".opensmash-ready"), "dev app\n")


def settings(root):
    """The install's own settings: the lobby is off, as a development build never goes to the official servers (AGENTS.md)."""
    config = os.path.join(root, "config")
    if not os.path.isfile(os.path.join(config, "version.ini")):
        workspace.write_if_changed(os.path.join(config, "version.ini"), "version = 1\n")
        workspace.write_if_changed(os.path.join(config, "settings.ini"), "[online]\nserver = off\n")
    if saved_settings.own(root, "online.server") is None:
        saved_settings.put(root, "online.server", "off")


def prepare(config, say=print):
    """work/install as this checkout is now. What the player's side of it holds (save, settings, shaders, mods) stays."""
    root = install()
    sources(root)
    os.makedirs(os.path.join(root, ".git"), exist_ok=True)   # (empty: how the app knows a developer's copy, which it never updates)
    out = workspace.engine(config)
    for name in ("ssbu.exe", "SDL3.dll", "ssbu_glslang.dll", "isa.txt", "ssbu_game.id"):
        put(os.path.join(out, name), os.path.join(root, "build", name))
    engine.place(os.path.join(out, "ssbu_game.dll"), os.path.join(root, "build", "ssbu_game.dll"))
    for part in ("exefs", "modules", "nro", "fonts"):
        for folder, _, names in os.walk(workspace.game("dump", part)):
            for name in names:
                src = os.path.join(folder, name)
                put(src, os.path.join(root, "dump", os.path.relpath(src, workspace.game("dump"))))
    python(root)
    settings(root)
    if not os.path.isfile(os.path.join(root, "save", play.USER, "save_data", "system_data.bin")):
        shutil.copytree(play.first_save(config, say), os.path.join(root, "save"), dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.work.*"))
    return root


def run(config, release, say=print, seconds=None):
    if workspace.SYSTEM != "windows":
        raise play.Failed("dev app is for Windows so far; elsewhere: dev run")
    try:
        root = prepare(config, say)
    except PermissionError as e:
        raise play.Failed(f"{e.filename2 or e.filename} is in use: close the app and the game of an earlier dev app")
    say(f"the app, on {root}")
    t0 = time.monotonic()
    view = live.Log(os.path.join(root, "build", "play.log"), from_end=True) if live.on() else None   # (the game's, once Play is pressed)
    process = subprocess.Popen([program(release), "--project", root], cwd=root, env=environment(root), stdin=subprocess.DEVNULL)
    try:
        while (code := process.poll()) is None and not (seconds and time.monotonic() - t0 > seconds):
            if view:
                view.show(say)
            time.sleep(0.1)
    except KeyboardInterrupt:
        code = None
    if code is None:
        play.stop(process)
    if view:
        view.show(say, last=True)
    if code is None:
        return 0
    if time.monotonic() - t0 < 3:
        say("it ended at once: is another OpenSmash launcher open? Only one can be. Close it, then dev app again")
        return 1
    return code
