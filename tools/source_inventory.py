#!/usr/bin/env python3
"""The runtime's sources, said once: which files each system's program is built from, where each
object goes, which headers they depend on and which functions the game may call.

    python tools/source_inventory.py [windows|linux|macos]     prints that system's sources

The rule is by place, not by name. Every source under runtime/, in any folder, is part of every
system's program, except:
  - a source in a platform folder (a folder named windows, linux or macos anywhere in its path) is only
    in the programs TARGET_FOLDERS gives that folder to;
  - a source in a folder named include is a stand-in header's, never compiled;
  - a source in LEFT_OUT, for the reason written there.
So a source moved into a subfolder stays in the build, and a new one is in it without being named
anywhere. An object keeps its source's path in runtime/, so two sources of one name in two folders
have two objects.

The `dev` build is made from this (2026-12-30): tools/recomp.py, tools/linux/build_linux.py and
tools/mac/build_mac.py each still list the sources themselves, from the top of runtime/ by name.
tests/test_source_inventory.py holds this file to what they do today, so they can change over to it
one at a time and be compared. Sources from outside runtime/ (ssbu-recomp's tex_decode.c, the
generated tables, tools/glslang_shim.c) are the builds' own business, as before."""
import os
import re
import sys

SOURCES = (".c", ".m", ".mm", ".cpp", ".S")
HEADERS = (".h", ".inc")
TARGETS = ("windows", "linux", "macos")
PLATFORM_FOLDERS = ("windows", "linux", "macos")
# (macOS's program is built with parts of runtime/linux too: the Win32 calls on POSIX)
TARGET_FOLDERS = {"windows": ("windows",), "linux": ("linux",), "macos": ("linux", "macos")}
HEADER_ONLY_FOLDER = "include"

# Sources no program has: each is built by its own test tool (tools/dev/runtime_compile_check.py TESTS).
TESTS = {"difftest.c": "the lifter's differential test: tools/dev/difftest.py builds it with the instructions' C",
         "functest.c": "the whole-function test: tools/dev/functest.py builds it with functions lifted from the game",
         "smoke.c": "a first end-to-end test: tools/dev/smoke.ps1 builds it with a function from the game"}
# What each system's program is built without on purpose, and why (the same table as
# tools/dev/runtime_compile_check.py LEFT_OUT: the test compares them).
LEFT_OUT = {
    "windows": TESTS,
    "linux": {**TESTS,
              "debug_profile.c": "Windows' profiler: linux/profile.c is Linux's"},
    "macos": {**TESTS,
              "cpu_check.c": "the x86-64 processor check (CPUID): the Mac program is arm64",
              "debug_profile.c": "Windows' profiler: macos/profile.c is macOS's",
              "gpu_backend.c": "the back ends' table (Direct3D 11, Vulkan): macos/gpu_metal.m is macOS's only one",
              "gpu_d3d11.c": "the Direct3D 11 renderer: macos/gpu_metal.m is macOS's",
              "gpu_watch.c": "the write watch's stamps: macos/gpu_metal.m keeps its own",
              "gpu_window.c": "the Win32 / SDL2 window: macos/window.m is macOS's",
              "gpu_overlay.c": "the overlay, drawn with Direct3D 11: macos/gpu_metal_overlay.m is macOS's",
              "linux/d3dcompile_vkd3d.c": "D3DCompile through vkd3d-shader, for DXVK: the Metal renderer takes no DXBC",
              "linux/power_profile.c": "the desktop's power profile, over Linux's system bus",
              "linux/profile.c": "Linux's profiler: macos/profile.c is macOS's",
              "linux/window.c": "Linux's SDL2 window: macos/window.m is macOS's"},
}
# Sources compiled with flags of their own: each build names them (cpu_check.c runs before the
# processor is known to have the instruction set the rest is compiled for).
OWN_FLAGS = ("cpu_check.c",)

HLE = re.compile(r"^HLE\((\w+)\)", re.M)
HLE_WRAP = re.compile(r"^HLE_WRAP\(([0-9a-fA-F]+)\)", re.M)
HLE_WRAP_EXPORT = re.compile(r"^HLE_WRAP_EXPORT\(([A-Za-z_]\w*)\)", re.M)


def files(runtime, kinds):
    """Every file under runtime/ ending in one of kinds, as its path in runtime/ with /, in order
    (a folder's files, then its folders', each by name). Not macOS's ._* files (exFAT)."""
    found = []
    for folder, dirs, names in os.walk(runtime):
        dirs.sort()
        rel = os.path.relpath(folder, runtime).replace(os.sep, "/")
        found += [n if rel == "." else f"{rel}/{n}" for n in sorted(names) if n.endswith(kinds) and not n.startswith("._")]
    return found


def platform_of(rel):
    """The platform folder a path in runtime/ is in (the first in its path), or None: every system's."""
    for part in rel.split("/")[:-1]:
        if part in PLATFORM_FOLDERS:
            return part
    return None


def sources(runtime, target):
    """The sources target's program is built from, as paths in runtime/, in order."""
    if target not in TARGETS:
        raise ValueError(f"{target}: not one of {', '.join(TARGETS)}")
    left_out = LEFT_OUT[target]
    return [rel for rel in files(runtime, SOURCES)
            if rel not in left_out and HEADER_ONLY_FOLDER not in rel.split("/")[:-1]
            and platform_of(rel) in (None,) + TARGET_FOLDERS[target]]


def shared_sources(runtime):
    """The sources that belong to no one system and are no test: where the game's functions are."""
    return [rel for rel in files(runtime, SOURCES)
            if rel not in TESTS and HEADER_ONLY_FOLDER not in rel.split("/")[:-1] and platform_of(rel) is None]


def objects(rels, suffix=".o"):
    """{source: its object}, both as paths with /: the source's own path with suffix for its ending,
    or _<ending><suffix> for sources of one folder that differ in their ending alone (fiber.c, fiber.S)."""
    stems = [os.path.splitext(rel)[0] for rel in rels]
    out = {}
    for rel, stem in zip(rels, stems):
        ending = os.path.splitext(rel)[1][1:]
        out[rel] = (stem if stems.count(stem) == 1 else f"{stem}_{ending}") + suffix
    return out


def headers(runtime, target=None):
    """The headers a source may include (HEADERS), as paths in runtime/, in order: target's, or all."""
    return [rel for rel in files(runtime, HEADERS)
            if target is None or platform_of(rel) in (None,) + TARGET_FOLDERS[target]]


def include_folders(runtime, target):
    """The folders of runtime/ that hold a header of target's, as paths in runtime/ ("" is runtime/ itself)."""
    return sorted({rel.rpartition("/")[0] for rel in headers(runtime, target)})


def game_functions(runtime):
    """(HLE names, HLE_WRAP addresses, HLE_WRAP_EXPORT names, the sources with an HLE_WRAP_EXPORT in
    order): what the shared sources give the game to call. The first three sorted, as
    tools/game_dll.py runtime_functions; the last is the order the generated wraps are numbered in."""
    names, addresses, exported, exporting = set(), set(), set(), []
    for rel in shared_sources(runtime):
        if not rel.endswith(".c"):
            continue
        with open(os.path.join(runtime, *rel.split("/")), encoding="utf-8") as f:
            text = f.read()
        names |= set(HLE.findall(text))
        addresses |= {int(a, 16) for a in HLE_WRAP.findall(text)}
        here = HLE_WRAP_EXPORT.findall(text)
        exported |= set(here)
        if here:
            exporting.append(rel)
    return sorted(names), sorted(addresses), sorted(exported), exporting


def main():
    runtime = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runtime")
    targets = sys.argv[1:] or TARGETS
    for target in targets:
        rels = sources(runtime, target)
        print(f"{target}: {len(rels)} sources, {len(headers(runtime, target))} headers in {len(include_folders(runtime, target))} folders")
        if sys.argv[1:]:
            print("\n".join("  " + rel for rel in rels))
    names, addresses, exported, _ = game_functions(runtime)
    print(f"the game's functions: {len(names)} HLE, {len(addresses)} HLE_WRAP, {len(exported)} HLE_WRAP_EXPORT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
