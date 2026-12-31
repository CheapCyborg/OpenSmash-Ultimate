"""The game library: the recompiled game, made once on this PC from the developer's own files (`dev game`).

    dev game --from <folder>    a dump/ folder set up before: its exefs/, nro/ and where the game's data is
    dev game --made-up          the small made-up game of tools/mac/boottest: no game files, for the build's own tests
    dev game                    again, with what changed

It works in work/game (dump/, build/), never in the folder named by --from, which is only read. The C is written by
tools/recomp.py and compiled by its driver, not by Ninja: a file can take minutes, a compiler can crash on one, and memory
sets how many run at once (tools/ladder.py); those answers are worth keeping. What is new is the end: the modules are linked
alone, into a library that says what it was made to fit (tools/build/identity.py)."""
import json
import os
import shutil
import subprocess
import sys

from . import identity, workspace

import source_inventory

ROOT = workspace.ROOT
RUNTIME = source_inventory.ENGINE
MODULES = ("main", "subsdk0", "sdk")
LIBRARY = {"windows": "ssbu_game.dll", "linux": "ssbu_game.so", "macos": "ssbu_game.dylib"}[workspace.SYSTEM]


class Failed(Exception):
    pass


def objects_folder(made_up=False):
    base = workspace.path("made-up") if made_up else workspace.game()
    return os.path.join(base, "build" if workspace.SYSTEM == "windows" else f"build-{workspace.SYSTEM}")


def library(made_up=False):
    return os.path.join(objects_folder(made_up), LIBRARY)


def isa():
    if workspace.SYSTEM == "macos":
        return "arm64"
    if workspace.SYSTEM == "windows":
        import cc
        return cc.ISA
    from . import engine
    return engine.load("osn_linux_toolchain", os.path.join(ROOT, "tools", "linux", "toolchain.py"), []).ISA


def stale():
    """Why the library does not fit these sources, or None."""
    if not os.path.isfile(library()):
        return "there is none"
    found = identity.recorded(objects_folder())
    return None if found == identity.of(isa()) else f"it was made to fit {found or 'nobody knows what'}, these sources are {identity.of(isa())}"


def bring(source, say=print):
    """What the build needs of a dump/ folder, into work/game/dump. The game's data stays where it is: the engine's map
    (modules/*.cfg) names it. A mod's own plugins stay behind: this library is the game's."""
    source = os.path.abspath(source)
    if not all(os.path.isfile(os.path.join(source, "exefs", m)) for m in MODULES):
        raise Failed(f"{source} is no dump folder: exefs/ with main, subsdk0 and sdk is not in it")
    into = workspace.game("dump")
    os.makedirs(os.path.join(into, "modules"), exist_ok=True)
    try:
        with open(os.path.join(source, "skyline", "plugins.json"), encoding="utf-8") as f:
            plugins = {row["module"] for row in json.load(f).values()}
    except (OSError, ValueError):
        plugins = set()

    def copy(rel):
        dst = os.path.join(into, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(source, rel), dst)
    for name in sorted(os.listdir(os.path.join(source, "exefs"))):
        copy(os.path.join("exefs", name))
    rows, count = [], 0
    if os.path.isfile(os.path.join(source, "nro", "bases.txt")):
        with open(os.path.join(source, "nro", "bases.txt"), encoding="utf-8") as f:
            for line in f:
                if line.split() and line.split()[0] not in plugins:
                    rows.append(line.rstrip("\n") + "\n")
                    copy(os.path.join("nro", line.split()[0] + ".nro"))
                    count += 1
        workspace.write_if_changed(os.path.join(into, "nro", "bases.txt"), "".join(rows))
    for name in os.listdir(os.path.join(source, "modules")) if os.path.isdir(os.path.join(source, "modules")) else ():
        if name.endswith(".cfg"):
            copy(os.path.join("modules", name))
    if os.path.isdir(os.path.join(source, "fonts")):
        shutil.copytree(os.path.join(source, "fonts"), os.path.join(into, "fonts"), dirs_exist_ok=True)
    say(f"from {source}: the program's {len(MODULES)} modules and {count} of the game's others"
        + (f"; {len(plugins)} of mods stay behind" if plugins else ""))


def run(args, env=None):
    sys.stdout.flush()
    return subprocess.run([sys.executable, *args], cwd=ROOT, env={**os.environ, "OSN_GAME_DIR": workspace.game(), **(env or {})}).returncode


def link_windows(dirs, exe, steps=None):
    """In recomp.link's place: the modules' objects into the library, with its side of the interface."""
    import build_commit
    import cc
    import game_dll
    import recomp
    folder = os.path.dirname(os.path.abspath(exe))
    own = os.path.join(folder, "library")
    lib = os.path.join(folder, game_dll.DLL)
    game_id = identity.of(cc.ISA)
    skip = recomp.plugin_modules() - recomp.standard_plugins()
    nros = [os.path.basename(os.path.normpath(d)) for d in dirs if os.path.basename(os.path.dirname(os.path.normpath(d))) == "nro"]
    nros = [n for n in nros if n not in skip]
    texts = {game_dll.TABLES: game_dll.tables_text(RUNTIME, game_id, recomp.main_kind_room(dirs)),
             "nro_table.c": '#include "module.h"\n\n' + "".join(f"extern const RtModule rt_module_{n};\n" for n in nros)
             + "const RtModule *const rt_nro_modules[] = {" + "".join(f"&rt_module_{n}, " for n in nros) + "0};\n"
             + f"const u32 rt_nro_count = {len(nros)};\n"}
    os.makedirs(own, exist_ok=True)
    for name, text in texts.items():
        workspace.write_if_changed(os.path.join(own, name), text)
    failures = cc.compile_each([(os.path.join(own, n), os.path.join(own, n[:-2] + ".obj"), "/O1") for n in texts], 2, flags=cc.GAME_CFLAGS)
    if failures:
        raise Failed(f"{failures[0][0]}:\n{failures[0][1][:3000]}")
    objs = recomp.library_objects(dirs, own)
    if recomp.library_kept(objs, lib):
        print(f"{game_dll.DLL}: linked from these same {len(objs)} objects already")
    else:
        recomp.library_stamp(lib, None)
        # (a link beside the old one's name: an engine folder's hard link to the old library keeps the old library)
        if os.path.exists(lib):
            os.remove(lib)
        cc.link_library(objs, lib)
        build_commit.record_library(lib)
        recomp.library_stamp(lib, objs)
        print(f"linked {len(objs)} objects into {lib} ({os.path.getsize(lib) / 1048576:,.0f} MB)")
    import isa
    isa.record(folder, cc.ISA, cc.ISA_TOLD)
    workspace.write_if_changed(os.path.join(folder, "clang.txt"), (cc.clang_version(cc.CLANG)[1] or "not known") + "\n")
    identity.record(lib, game_id)
    return True


def jobs_now():
    """(compilers, C writers) at once for this PC's memory (tools/build_game.py's measure)."""
    import build_game
    gb = build_game.installed_ram_gb()
    return build_game.jobs_for_pc(gb, os.cpu_count(), True) if gb else (4, 4)


def build(jobs=None, say=print):
    """The library from work/game/dump: its path. Raises Failed."""
    exefs, out = workspace.game("dump", "exefs"), workspace.game("build")
    if not os.path.isfile(os.path.join(exefs, "main")):
        raise Failed("no game files yet: dev game --from <a dump folder>")
    many, writers = (jobs, jobs) if jobs else jobs_now()
    say(f"{many} compilers at a time, {writers} writers of C")
    if workspace.SYSTEM == "windows":
        import cc
        import recomp
        recomp.GAME_DLL, recomp.LINK = True, link_windows
        if not recomp.build_all(exefs, out, many, True, writers):
            raise Failed("the game did not build")
        return library()
    if workspace.SYSTEM == "linux":
        if run(["tools/recomp.py", "all", exefs, "--out", out, "--jobs", str(writers), "--generate-only"]):
            raise Failed("the game's code could not be turned into C")
    elif run(["tools/mac/gen_mac.py", "all", exefs, "--out", out, "--jobs", str(max(writers, os.cpu_count() or 1))]):
        raise Failed("the game's code could not be turned into C")
    return elsewhere(workspace.game(), objects_folder(), many)


def elsewhere(tree, out, jobs):
    """Linux and macOS: the C in tree/build compiled and linked by the platform's script."""
    game_id = identity.of(isa())
    script = "tools/linux/build_linux.py" if workspace.SYSTEM == "linux" else "tools/mac/build_mac.py"
    if run([script, "--library", game_id, "--port", tree, "--out", out, "--jobs", str(jobs)]):
        raise Failed("the game's code did not build")
    identity.record(os.path.join(out, LIBRARY), game_id)
    return os.path.join(out, LIBRARY)


def made_up(jobs=None):
    """The made-up game's library, in work/made-up."""
    from . import engine
    tree = workspace.path("made-up")
    boottest = engine.load("osn_boottest", os.path.join(ROOT, "tools", "mac", "boottest", "boottest.py"), [])
    boottest.make_tree(tree)
    if workspace.SYSTEM != "windows":
        return elsewhere(tree, objects_folder(True), jobs or os.cpu_count() or 4)
    import recomp
    dirs = [os.path.join(tree, "build", m) for m in MODULES]
    if recomp.compile_dirs(dirs, jobs or 3):
        raise Failed("the made-up game did not compile")
    link_windows(dirs, os.path.join(tree, "build", "ssbu.exe"))
    return library(True)
