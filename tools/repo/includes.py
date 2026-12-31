#!/usr/bin/env python3
"""Which engine folder may include from which (docs/architecture/target-architecture.md, section 6).

    python tools/repo/includes.py        says what is wrong, or how much of the known list is left

An engine file names what it includes by its path from engine/ ("core/host.h"), and may name only a folder below its own (USES).
include_breaks.txt lists the includes that already went the wrong way when the folders were made, in batches, each with the
phase that ends it. The list may only get shorter: an include against the rule that is not on it is an error, and so is a line
of it that no file needs any more. tests/test_engine_includes.py runs this.

Not checked yet: that only platform/<system>/ includes a system's own headers (phase F brings platform.h)."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engine")
BREAKS = os.path.join(HERE, "include_breaks.txt")
# What each folder uses directly; what those use, it may use too. Everything may use include/ and third_party/.
USES = {"platform": (), "core": ("platform",), "cpu": ("core",), "kernel": ("cpu",), "loader": ("kernel",),
        "sdk": ("kernel",), "services": ("kernel",), "gfx": ("core",), "audio": ("core",), "input": ("core",), "net": ("core",),
        "rollback": ("net",), "ui": ("gfx", "input", "sdk"), "mods": ("loader", "sdk"), "diag": ("core",),
        "game": ("rollback", "ui", "net", "sdk", "mods")}
FOR_ALL = ("include", "third_party")
GENERATED = ("overlay_font.h",)   # (made by the Linux and macOS builds, beside their objects)
SOURCES = (".c", ".cpp", ".h", ".inc", ".m", ".S")
INCLUDE = re.compile(r'^[ \t]*#[ \t]*(?:include|import)[ \t]+"([^"]+)"', re.M)


def may_use(folder):
    found, todo = {folder, *FOR_ALL}, [folder]
    while todo:
        for name in USES[todo.pop()]:
            if name not in found:
                found.add(name)
                todo.append(name)
    return found


def includes(engine):
    """[(file, what it includes)] of the engine's own files, as they are written."""
    found = []
    for folder, dirs, names in os.walk(engine):
        dirs.sort()
        rel = os.path.relpath(folder, engine).replace(os.sep, "/")
        if rel.split("/")[0] in FOR_ALL:
            continue
        for name in sorted(names):
            if name.endswith(SOURCES) and not name.startswith("._"):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    found += [(name if rel == "." else f"{rel}/{name}", what) for what in dict.fromkeys(INCLUDE.findall(f.read()))]
    return found


def listed(path):
    """{(file, what it includes): its batch}."""
    found, batch = {}, ""
    with open(path, encoding="utf-8") as f:
        for line in f.read().splitlines():
            line = line.strip()
            if line.startswith("["):
                batch = line.strip("[]")
            elif line and not line.startswith("#"):
                file, _, what = line.partition(" -> ")
                found[file, what] = batch
    return found


def check(engine=ENGINE, breaks=BREAKS):
    """What is wrong, in words ([]: nothing)."""
    problems, wrong = [], set()
    folders = sorted(d for d in os.listdir(engine) if os.path.isdir(os.path.join(engine, d)))
    problems += [f"engine/{d}/: a folder tools/repo/includes.py has no rule for (USES)" for d in folders if d not in USES and d not in FOR_ALL]
    known = listed(breaks)
    for file, what in includes(engine):
        own, used = file.split("/")[0], what.split("/")[0]
        if own not in USES or what in GENERATED:
            continue
        if used not in USES and used not in FOR_ALL or not os.path.isfile(os.path.join(engine, *what.split("/"))):
            wrong.add((file, what))
            if (file, what) not in known:
                problems.append(f'engine/{file} includes "{what}": not a path from engine/ (as "core/host.h" is)')
        elif used not in may_use(own):
            wrong.add((file, what))
            if (file, what) not in known:
                problems.append(f'engine/{file} includes "{what}": {own}/ may not use {used}/. It may use {", ".join(sorted(may_use(own) - {own}))}')
    problems += [f"{file} -> {what}: no longer there: take the line off tools/repo/include_breaks.txt" for file, what in known if (file, what) not in wrong]
    return problems


def main():
    problems = check()
    if problems:
        print("\n".join(problems))
        return 1
    batches = {}
    for batch in listed(BREAKS).values():
        batches[batch] = batches.get(batch, 0) + 1
    print(f"the engine's includes go the allowed way, but for {sum(batches.values())} known ones:")
    print("\n".join(f"  {n:3}  {batch}" for batch, n in batches.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
