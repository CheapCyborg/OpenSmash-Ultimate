#!/usr/bin/env python3
"""Where the engine may end the program (docs/architecture/target-architecture.md, section 8 "Lifecycle").

    python tools/repo/exits.py        says what is wrong, or how many of the known places are left

One function ends it: rt_exit (engine/core/exit.h), which shuts the stages down and says why in the log. exits.txt lists the other places,
each with its reason. The list may only get shorter: a place that is not on it is an error, and so is a line of it with fewer
places than it says. tests/test_engine_exits.py runs this.

Counted: the calls that end this program, those that put another in its place, and the handlers a normal exit would run (rt_exit ends
the program without them). Not counted: ending a program the engine itself started. Comments and texts are not read."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engine")
KNOWN = os.path.join(HERE, "exits.txt")
SOURCES = (".c", ".cpp", ".h", ".inc", ".m", ".mm")
CALL = re.compile(r"(?<![\w.>])(ExitProcess|_exit|_Exit|quick_exit|exit|abort|__fastfail|__builtin_trap|exec[lv]p?e?|atexit|on_exit)\s*\(|"
                  r"(?<!\w)(TerminateProcess)\s*\(\s*GetCurrentProcess|\b(POSIX_SPAWN_SETEXEC)\b")
DECLARED = re.compile(r"(?:\bvoid|\bint|\)\))\s+$")   # (its declaration, or its definition, just before the name)
SKIPPED = re.compile(r"""/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)


def places(text):
    """[(line, the call's name)] of a source."""
    text = SKIPPED.sub(lambda m: "\n" * m[0].count("\n") if m[0][0] == "/" else '""', text)
    return [(text.count("\n", 0, m.start()) + 1, m[1] or m[2] or m[3]) for m in CALL.finditer(text)
            if not DECLARED.search(text[max(0, m.start() - 40):m.start()])]


def found(engine):
    """{(file, call): [lines]}"""
    out = {}
    for folder, dirs, names in os.walk(engine):
        dirs[:] = sorted(d for d in dirs if d != "third_party")
        for name in sorted(names):
            if name.endswith(SOURCES) and not name.startswith("._"):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as f:
                    for line, call in places(f.read()):
                        out.setdefault((os.path.relpath(path, engine).replace(os.sep, "/"), call), []).append(line)
    return out


def listed(path):
    """{(file, call): how many}; a line is `file: call [xN]   # reason`."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            text, _, reason = line.partition("#")
            if text.strip():
                m = re.fullmatch(r"(\S+): (\w+)(?: x(\d+))?", text.strip())
                if not m or not reason.strip():
                    raise ValueError(f"{path}: not `file: call [xN]   # reason`: {line.strip()}")
                out[m[1], m[2]] = int(m[3] or 1)
    return out


def check(engine=ENGINE, known=KNOWN):
    """What is wrong, in words ([]: nothing)."""
    there, allowed = found(engine), listed(known)
    problems = []
    for (file, call), lines in there.items():
        n = allowed.get((file, call), 0)
        if len(lines) > n:
            problems.append(f"engine/{file}: {call} on line {', '.join(map(str, lines))}, and {n or 'none'} known: end the program with "
                            "rt_exit(code, reason) (core/exit.h), and close what must be closed in a stage's stop (core/host.c)")
    problems += [f"{file}: {call}: {n} known and {len(there.get((file, call), ()))} left: shorten tools/repo/exits.txt"
                 for (file, call), n in allowed.items() if len(there.get((file, call), ())) < n]
    return problems


def main():
    problems = check()
    print("\n".join(problems) if problems else f"the engine ends by rt_exit, but for {sum(listed(KNOWN).values())} known places (tools/repo/exits.txt)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
