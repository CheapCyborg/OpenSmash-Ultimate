#!/usr/bin/env python3
"""Core systems name no feature, and who listens to which event (docs/architecture/target-architecture.md, section 8 "Events").

    python tools/repo/events.py        says what is wrong, or who subscribes to what

A function or a variable that a file of engine/game/ defines may be used in engine/game/ alone. includes.py stops the header of a
feature from being included; this stops the call without it, `void ranked_start(void); ranked_start();`, on every system, for it reads
the sources and not what one build made of them. A system says what happened with event_raise (engine/core/events.h), and what is asked
of it is in engine/core/play_state.h. There is no list of exceptions.

The rest of the check: two subscribers of an event have different orders, and every event is raised somewhere and has a subscriber.
tests/test_engine_events.py runs this. Comments and texts are not read."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engine")
SOURCES = (".c", ".cpp", ".h", ".inc", ".m", ".mm")
SKIPPED = re.compile(r"""/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)
# At the start of a line: a function with its body, or a variable. A static one, a typedef and a declaration are not it.
TYPE = r"(?!static\b|typedef\b|extern\b|return\b|else\b|case\b|goto\b|HLE)(?:(?:const|volatile|unsigned|struct|enum|_Thread_local)\s+)*[A-Za-z_]\w*(?:\s+(?:const|volatile|long|int|char))*[ \t]*\**[ \t]*"
FUNCTION = re.compile(rf"^{TYPE}\b(\w+)\([^;{{}}]*\)\s*\{{", re.M)
VARIABLE = re.compile(rf"^{TYPE}\b(\w+)(?:\[[^\]\n]*\])*[ \t]*(?:=[^=]|;)", re.M)
SUBSCRIBED = re.compile(r"^\s*ON_EVENT\((\w+),\s*(\d+),\s*(\w+)\)", re.M)
AT_RUN_TIME = re.compile(r"\bevent_subscribe\((EV_\w+)")
RAISED = re.compile(r"\bevent_raise\((EV_\w+)")
NAMES = re.compile(r"\bEV_[A-Z_]+\b")


def sources(engine):
    """{path from engine/: its code, without comments and texts}"""
    out = {}
    for folder, dirs, names in os.walk(engine):
        dirs[:] = sorted(d for d in dirs if d != "third_party")
        for name in sorted(names):
            if name.endswith(SOURCES) and not name.startswith("._"):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as f:
                    out[os.path.relpath(path, engine).replace(os.sep, "/")] = SKIPPED.sub(lambda m: "\n" * m[0].count("\n") if m[0][0] == "/" else '""', f.read())
    return out


def features(code):
    """{name: the file of game/ that defines it}, but for what the rest defines as well (another system's own version of it)."""
    def defined(game):
        return {m[1]: file for file, text in code.items() if file.startswith("game/") == game and not file.endswith(".h")
                for pattern in (FUNCTION, VARIABLE) for m in pattern.finditer(text)}
    others = defined(False)
    return {name: file for name, file in defined(True).items() if name not in others}


def subscribers(code):
    """{event: [(order, file, function)]}"""
    out = {}
    for file, text in code.items():
        for m in SUBSCRIBED.finditer(text):
            out.setdefault(m[1], []).append((int(m[2]), file, m[3]))
    return {event: sorted(found) for event, found in out.items()}


def check(engine=ENGINE):
    """What is wrong, in words ([]: nothing)."""
    code = sources(engine)
    problems = []
    names = features(code)
    any_name = re.compile(r"(?<![\w.>])(" + "|".join(map(re.escape, sorted(names))) + r")\b") if names else None
    for file, text in code.items():
        if any_name and not file.startswith("game/"):
            seen = {}
            for m in any_name.finditer(text):
                seen.setdefault(m[1], text.count("\n", 0, m.start()) + 1)
            problems += [f"engine/{file}:{line}: names {name}, which engine/{names[name]} defines: raise an event (core/events.h) for it to "
                         "subscribe to, or ask core/play_state.h" for name, line in seen.items()]
    subscribed = subscribers(code)
    for event, found in subscribed.items():
        problems += [f"{event}: {a[1]} ({a[2]}) and {b[1]} ({b[2]}) have the same order, {a[0]}" for a, b in zip(found, found[1:]) if a[0] == b[0]]
    listed = re.search(r"typedef enum Event \{(.*?)\} Event;", code.get("core/events.h", ""), re.S)
    raised = {m[1] for text in code.values() for m in RAISED.finditer(text)}
    heard = set(subscribed) | {m[1] for text in code.values() for m in AT_RUN_TIME.finditer(text)}
    for event in NAMES.findall(listed[1]) if listed else ():
        problems += [f"{event}: nothing raises it"] * (event not in raised) + [f"{event}: nothing subscribes to it"] * (event not in heard)
    return problems


def main():
    problems = check()
    if problems:
        print("\n".join(problems))
        return 1
    for event, found in subscribers(sources(ENGINE)).items():
        print(event)
        print("\n".join(f"  {order:4}  {function:28} engine/{file}" for order, file, function in found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
