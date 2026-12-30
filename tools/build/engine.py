"""The engine: the program that loads the game library (`dev build`). One Ninja file, written here for this system.

The sources are tools/source_inventory.py's: every source under runtime/, in any folder, unless it is another system's or
left out there with its reason; an object keeps its source's path. The build holds nothing of the game: it needs no game
files, and the library is put beside the program when there is one (tools/build/game.py makes it).

work/engine/<system>-<config>/  obj/, gen/ (generated sources), build.ninja, compile_commands.json, the program and what it
needs beside it. Configs: dev (with debug information) and release; both optimised the same, so a dev engine plays the same.

The Linux and macOS flags and link commands are tools/linux/build_linux.py's and tools/mac/build_mac.py's, taken from them:
one definition, until phase B moves it here and removes those builds."""
import importlib.util
import os
import shutil
import subprocess
import sys
import time

from . import identity, ninja, toolchain, workspace

ROOT = workspace.ROOT
RUNTIME = os.path.join(ROOT, "runtime")
CONFIGS = ("dev", "release")
PROGRAM = {"windows": "ssbu.exe", "linux": "ssbu", "macos": "ssbu"}


class Failed(Exception):
    pass


def load(name, file, argv):
    """A platform's build script as a module, read as if started with argv: for its flags, its link command, its app."""
    was, path = sys.argv, list(sys.path)
    sys.path.insert(0, os.path.dirname(file))
    sys.argv = [file, *argv]
    try:
        spec = importlib.util.spec_from_file_location(name, file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.argv, sys.path[:] = was, path


def generated(isa):
    """The engine's generated sources: {name: text}."""
    import game_dll
    import source_inventory
    names = source_inventory.game_functions(RUNTIME)[0]
    return {"hle_table.c": '#include "host.h"\n\n' + "".join(f"GuestFn hle_{n};\n" for n in names)
            + "const HleEntry hle_table[] = {\n" + "".join(f'    {{"{n}", hle_{n}}},\n' for n in names)
            + f"    {{0, 0}}\n}};\nconst u32 hle_count = {len(names)};\n",
            game_dll.FUNCS: game_dll.funcs_text(RUNTIME, identity.of(isa))}


class Windows:
    suffix = ".obj"

    def __init__(self, out, config):
        import cc
        import game_dll
        self.cc, self.out, self.debug = cc, out, config == "dev"
        self.isa = cc.ISA
        self.flags = [*cc.CFLAGS, *cc.STORE_MARKS, "/D" + game_dll.DEFINE]
        self.clang = cc.CLANG

    def command(self, src, obj, opt, own=False, more=()):
        return [self.cc.CLANG, "/c", opt, *(["/Z7"] if self.debug else []), *(self.cc.CHECK_CFLAGS if own else self.flags), *more,
                self.cc.NO_CRASH_FILES, src, "/Fo" + obj]

    def outside(self):
        decode = os.path.join(ROOT, "ssbu-recomp", "runtime", "tex_decode.c")   # (gpu_d3d11.c's tex_decode_rgba8)
        return [(decode, ["/I" + os.path.dirname(decode)])]

    def before(self, say):
        if self.cc.BUILT_CODECS:
            import codec_libs
            codec_libs.build(self.cc.BUILT_CODECS, log=say, target=self.isa)
        self.res = self.cc.manifest_res(os.path.join(self.out, "ssbu.res"))

    def link(self, file, objects, program):
        # (PDBALTPATH: the program names its symbols' file alone, not where this PC keeps it)
        options = ["/HIGHENTROPYVA:NO", "/MANIFEST:NO", "/OPT:REF", "/OPT:NOICF", "/MAP:" + program[:-4] + ".map",
                   *(["/DEBUG", "/PDBALTPATH:%_PDB%"] if self.debug else [])]
        libraries = [l for l in self.cc.EXTRA_LIBS if os.path.isfile(l)]
        file.link(program, [*objects, self.res], self.cc.link_command(program + ".rsp", program, options, self.cc.EXTRA_LIBS), libraries)

    def finish(self, program, _library, say):
        import glslang_lib
        import isa
        isa.record(self.out, self.isa, self.cc.ISA_TOLD)
        if self.cc.SDL3_DLL:
            copy_if_other(self.cc.SDL3_DLL, os.path.join(self.out, "SDL3.dll"))
        if glslang_lib.have():
            glslang_lib.build(os.path.join(self.out, glslang_lib.DLL_NAME), log=say)
        return program


class Linux:
    suffix = ".o"

    def __init__(self, out, config):
        self.build = load("osn_build_linux", os.path.join(ROOT, "tools", "linux", "build_linux.py"), ["--out", out, "--port", workspace.game(), "--game-dll"])
        self.out, self.debug = out, config == "dev"
        self.isa, self.clang = self.build.ISA, self.build.CLANG

    def command(self, src, obj, opt, own=False, more=()):
        flags = ["baseline"] if own else self.build.RUNTIME_INCLUDES + self.build.RUNTIME_DEFINES
        return self.build.compile_command(src, obj, opt, [*(["-g"] if self.debug else []), *flags, *more])

    def outside(self):
        return [(os.path.join(ROOT, "ssbu-recomp", "runtime", "tex_decode.c"), []), (self.build.SPIRV_SHIM, [])]

    def before(self, say):
        folder = os.path.join(self.build.VKD3D_BUILD, "linux")
        import isa
        if not os.path.isfile(os.path.join(folder, "libvkd3d-shader.a")) or (isa.recorded(folder) or (None,))[0] != self.isa:
            say(f"vkd3d-shader, once (for {self.isa}):")
            if subprocess.run([sys.executable, os.path.join(ROOT, "tools", "linux", "build_vkd3d.py"), "linux"]).returncode:
                raise Failed("vkd3d-shader could not be built")
        self.build.dxvk_libs()
        if not self.build.overlay_font():
            raise Failed("the overlay's font could not be drawn")

    def link(self, file, objects, program):
        command = self.build.program_command(program + ".rsp", program)
        file.link(program, objects, command, [a for a in command if a.endswith(".a") and os.path.isfile(a)])

    def finish(self, program, _library, say):
        import isa
        isa.record(self.out, self.isa, self.build.ISA_TOLD)
        self.build.libraries_beside()
        return program


class Macos:
    suffix = ".o"

    def __init__(self, out, config):
        self.build = load("osn_build_mac", os.path.join(ROOT, "tools", "mac", "build_mac.py"), ["--out", out, "--port", workspace.game(), "--game-dll"])
        self.out, self.debug, self.isa, self.clang = out, config == "dev", "arm64", self.build.CLANG

    def command(self, src, obj, opt, own=False, more=()):
        flags = self.build.RUNTIME_INCLUDES + self.build.RUNTIME_DEFINES + self.build.CONST_KEPT
        return self.build.compile_command(src, obj, opt, [*(["-g"] if self.debug else []), *flags,
                                                          *(self.build.GAME_DLL_CXX if src.endswith(".cpp") else []), *more])

    def outside(self):
        return []

    def before(self, say):
        self.libs = self.build.codecs()
        os.makedirs(self.build.GEN, exist_ok=True)
        self.build.overlay_font()

    def link(self, file, objects, program):
        file.link(program, objects, self.build.program_command(["@" + program + ".rsp"], program, self.libs), self.libs)

    def finish(self, program, library, say):
        """The app: macOS runs the game from one, signed as a whole."""
        os.makedirs(os.path.dirname(self.build.EXE), exist_ok=True)
        shutil.copy2(program, self.build.EXE)
        if library:
            os.makedirs(os.path.dirname(self.build.LIBRARY), exist_ok=True)
            place(library, self.build.LIBRARY)
        if not self.build.bundle():
            raise Failed("the app could not be made")
        return self.build.EXE


TARGETS = {"windows": Windows, "linux": Linux, "macos": Macos}


def copy_if_other(src, dst):
    a = os.stat(src)
    b = os.stat(dst) if os.path.exists(dst) else None
    if not b or (a.st_size, int(a.st_mtime)) != (b.st_size, int(b.st_mtime)):
        shutil.copy2(src, dst)


def place(src, dst):
    """A gigabyte under a second name rather than twice; copied where the disk has no hard links."""
    if os.path.exists(dst):
        if os.path.samefile(src, dst):
            return
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def write(target, out):
    """build.ninja: (the file, the program)."""
    import source_inventory as inventory
    file = ninja.File(out, target.suffix == ".obj")
    gen, obj = os.path.join(out, "gen"), os.path.join(out, "obj")
    program = os.path.join(out, PROGRAM[workspace.SYSTEM])
    objects = []

    def compile_(src, rel, opt, name, own=False, more=()):
        made = os.path.join(obj, *rel.split("/"))
        file.compile(src, made, target.command(src, made, opt, own, more), name)
        objects.append(made)
    rels = inventory.sources(RUNTIME, workspace.SYSTEM)
    for rel, made in inventory.objects(rels, target.suffix).items():
        compile_(os.path.join(RUNTIME, *rel.split("/")), made, "/O2" if file.msvc else "-O2", rel, rel in inventory.OWN_FLAGS)
    for src, more in target.outside():
        base = os.path.basename(src)
        compile_(src, "_outside/" + base[:-2] + target.suffix, "/O2" if file.msvc else "-O2", os.path.relpath(src, ROOT).replace(os.sep, "/"), more=more)
    for name, text in generated(target.isa).items():
        src = os.path.join(gen, name)
        workspace.write_if_changed(src, text)
        compile_(src, "_generated/" + name[:-2] + target.suffix, "/O1" if file.msvc else "-O1", "gen/" + name)
    target.link(file, objects, program)
    file.write()
    return file, program


def stamp(program, say):
    """The commit it is built from, in the program, for its log (tools/build_commit.py)."""
    import build_commit
    commit = build_commit.source_commit(ROOT) if build_commit.on() else None
    try:
        if commit and build_commit.read(program)[0] == "":
            build_commit.stamp(program, commit)
    except OSError as e:
        say(f"the commit could not be written into the program ({e})")


def library_beside(out):
    """The game library (tools/build/game.py's) put beside the program, with its id: (its path or None, what to say)."""
    from . import game
    library = game.library()
    if not os.path.isfile(library):
        return None, "no game library yet: dev game"
    if workspace.SYSTEM != "macos":   # (there it goes into the app: Macos.finish)
        place(library, os.path.join(out, os.path.basename(library)))
        found = identity.recorded(os.path.dirname(library))
        if found:
            identity.record(os.path.join(out, os.path.basename(library)), found)
    return library, None


def build(config="dev", out=None, jobs=None, quiet=False, say=print, with_game=True):
    """The program, built: {program, seconds, id, note}. Raises Failed."""
    if config not in CONFIGS:
        raise Failed(f"no configuration {config!r}: {' or '.join(CONFIGS)}")
    started = time.perf_counter()
    out = os.path.abspath(out or workspace.engine(config))
    os.makedirs(out, exist_ok=True)
    target = TARGETS[workspace.SYSTEM](out, config)
    target.before(say)
    file, program = write(target, out)
    written = time.perf_counter()
    if ninja.run(out, jobs, quiet=quiet):
        raise Failed("the engine did not build")
    compiled = time.perf_counter()
    stamp(program, say)
    library, note = library_beside(out) if with_game else (None, None)
    if library and identity.recorded(os.path.dirname(library)) not in (None, identity.of(target.isa)):
        note = "the game library was made for other sources than these (its id differs): dev game"
    started_program = target.finish(program, library, say)
    commands = os.path.join(workspace.WORK, "compile_commands.json")   # (clangd's, by .clangd)
    if config == "dev" and out == workspace.engine(config):
        shutil.copyfile(os.path.join(out, "compile_commands.json"), commands)
    return {"program": started_program, "sources": len(file.commands), "isa": target.isa, "id": identity.of(target.isa), "note": note,
            "seconds": {"write": written - started, "ninja": compiled - written, "rest": time.perf_counter() - compiled}}
