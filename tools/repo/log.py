#!/usr/bin/env python3
"""The engine's one way to say something: engine/include/engine/log.h (docs/architecture/target-architecture.md, section 8).

    python tools/repo/log.py            says what is wrong, or how many lines each tag has
    python tools/repo/log.py --convert  the engine's fprintf(stderr, "[tag] ...\\n") become LOG_I(tag, "..."): after a merge from upstream

Wrong is: a print of its own (log_raw.txt lists the files that need one, each with its reason; that list may only get shorter), a tag
in log_tags.inc that nothing uses, a tag there twice. A tag without a row does not compile, so it is not looked for here.
tests/test_engine_log.py runs this."""
import os
import re
import sys

from settings import ENGINE, sources

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = "include/engine/log_tags.inc"
HEADER = "include/engine/log.h"
KNOWN = os.path.join(HERE, "log_raw.txt")
# Programs of their own in the engine's files: what they print is their answer. Not converted.
ANSWERS = {"core/log.c", "gfx/vk/gpu_vk_card.c", "gfx/metal/gpu_metal_ready.h", "mods/hle_detour.c"}
ROW = re.compile(r'^TAG\((\w+), "([^"]+)", "([^"]+)"\)$')
SKIPPED = re.compile(r"""/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)
RAW = re.compile(r"(?<![\w.>])(?:printf|vprintf|puts|putchar|perror)\s*\(|\bstd(?:err|out)\b")
CALL = re.compile(r"(?<![\w.>])(?:fprintf\s*\(\s*(?:stderr|stdout)\s*,\s*|printf\s*\(\s*)")
TAGGED = re.compile(r'"\[([a-z][a-z0-9 _-]*)\] ?')
LITERAL = re.compile(r'"(?:\\.|[^"\\\n])*"')
# Words of a line that tells of something that went wrong; "0 failed", "%d failed" is a count.
WRONG = re.compile(r"(?<![%\w] )(?<!%[dux] )(?<!lld )(?<!llu )\b(?:failed|cannot|can't|could not|couldn't|NOT |refused|does not open|did not open|error)\b")


def blanked(text):
    """The text with its comments and strings blanked, every character at its place."""
    return SKIPPED.sub(lambda m: re.sub(r"[^\n]", " ", m[0]) if m[0][0] == "/" else m[0][0] + "_" * (len(m[0]) - 2) + m[0][0], text)


def tags(engine=ENGINE):
    """{name: (text, what)}; ValueError for a line that is no row."""
    found = {}
    with open(os.path.join(engine, *TABLE.split("/")), encoding="utf-8") as f:
        text = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
    for line in text.splitlines():
        if line.strip():
            m = ROW.match(line.strip())
            if not m or m[1] in found:
                raise ValueError(f"{TABLE}: {'there twice' if m else 'not a row'}: {line.strip()}")
            found[m[1]] = (m[2], m[3])
    return found


def raw(text):
    """The lines of a source with a print of its own."""
    return [text.count("\n", 0, m.start()) + 1 for m in RAW.finditer(blanked(text))]


def listed(path=KNOWN):
    """{file: how many}; a line is `file: n   # reason`."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            text, _, reason = line.partition("#")
            if text.strip():
                m = re.fullmatch(r"(\S+): (\d+)", text.strip())
                if not m or not reason.strip():
                    raise ValueError(f"{path}: not `file: n   # reason`: {line.strip()}")
                out[m[1]] = int(m[2])
    return out


def check(engine=ENGINE, known=KNOWN):
    """What is wrong, in words ([]: nothing)."""
    try:
        rows, allowed = tags(engine), listed(known)
    except ValueError as e:
        return [str(e)]
    problems, used, there = [], set(), {}
    for rel, _path, text in sources(engine):
        if rel == HEADER:
            continue
        used |= set(re.findall(r"\bLOG_(?:[EWIDT]|PART|ON|KEPT)\((\w+)", blanked(text))) | set(re.findall(r"\bLOG_TAG_(\w+)", blanked(text)))
        lines = raw(text)
        there[rel] = len(lines)
        n = allowed.get(rel, 0)
        if len(lines) > n:
            problems.append(f"engine/{rel}: prints on its own on line {', '.join(map(str, lines[:12]))}{' ...' if len(lines) > 12 else ''}, and {n or 'none'} known: "
                            "say it with LOG_I(tag, ...) (include/engine/log.h)")
    problems += [f"{file}: {n} known and {there.get(file, 0)} left: shorten tools/repo/log_raw.txt" for file, n in allowed.items() if there.get(file, 0) < n]
    return problems + [f"{TABLE}: nothing says anything as {n}: take the row out" for n in rows if n not in used]


def end_of(blank, at):
    """Where the bracket opened just before `at` closes."""
    depth = 1
    while depth:
        depth += {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}.get(blank[at], 0)
        at += 1
    return at - 1


def first_part(blank, at, end):
    depth = 0
    for i in range(at, end):
        depth += {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}.get(blank[i], 0)
        if blank[i] == "," and not depth:
            return i
    return end


def converted(text, names, notes, rel=""):
    """The text with its prints by way of the log. names: {a tag as it is written: its name in the table}."""
    blank, out, at = blanked(text), [], 0
    for m in CALL.finditer(blank):
        if m.start() < at:
            continue
        end = end_of(blank, m.end())
        stop = first_part(blank, m.end(), end)
        form, rest = text[m.end():stop], text[stop:end]
        line = text.count("\n", 0, m.start()) + 1
        strings = list(LITERAL.finditer(form))
        plain = strings and not blank[m.end():stop].replace("_", "").strip().startswith("(") and "?" not in blank[m.end():stop]
        tag = TAGGED.match(strings[0][0]) if plain and not form[:strings[0].start()].strip() else None
        ends = plain and strings[-1][0].endswith('\\n"') and not form[strings[-1].end():].strip()
        if tag and tag[1] in names:
            form = form[:strings[0].start()] + '"' + form[strings[0].start() + len(tag[0]):]
            if ends:
                k = form.rindex('\\n"')
                form = form[:k] + form[k + 2:]
                level = "W" if WRONG.search(form) else "I"
                call = f"LOG_{level}({names[tag[1]]}, "
                notes.append((rel, line, level, form))
            else:
                call = f"LOG_PART({names[tag[1]]}, "
                notes.append((rel, line, "PART", form))
        else:
            if tag:
                notes.append((rel, line, "NO ROW", tag[1]))
            call = "LOG_MORE("
            notes.append((rel, line, "MORE", form))
        body = form + rest
        if "\n" in body:   # (a line below stays under what it was under: the bracket, or the text)
            column = m.start() - (text.rfind("\n", 0, m.start()) + 1)
            bracket, texts = column + m[0].index("(") + 1, column + len(m[0])

            def under(s):
                n = len(s[1])
                moved = len(call) - len(m[0]) if n >= texts else call.index("(") - m[0].index("(") if n >= bracket else 0
                return "\n" + " " * (n + moved)
            body = re.sub(r"\n( +)", under, body)
        out += [text[at:m.start()], call, body]
        at = end
    text = "".join(out) + text[at:]
    return unflushed(whole_texts(text))


def whole_texts(text):
    """fputs(x, stderr) and fputc('\\n', stderr) as LOG_MORE."""
    blank, out, at = blanked(text), [], 0
    for m in re.finditer(r"(?<![\w.>])fput([sc])\s*\(", blank):
        end = end_of(blank, m.end())
        stop = first_part(blank, m.end(), end)
        if blank[stop + 1:end].strip() in ("stderr", "stdout"):
            what = text[m.end():stop]
            out += [text[at:m.start()], f'LOG_MORE("%s", {what})' if m[1] == "s" else f'LOG_MORE("{what.strip()[1:-1]}")']
            at = end + 1
    return "".join(out) + text[at:]


def unflushed(text):
    """Without fflush(stderr), which is written at once, and fflush(stdout), which nothing uses any more: each alone on its line, or after a ;"""
    text = re.sub(r"(?m)^[ \t]*fflush\(std(?:err|out)\);[ \t]*(?:\r?\n)", "", text)
    return re.sub(r"(?<=;) ?fflush\(std(?:err|out)\);", "", text)


def with_include(text):
    """The text with log.h among its includes: before the first of the engine's own that no #if holds, else after the last of all."""
    if HEADER in text:
        return text
    nl = "\r\n" if "\r\n" in text else "\n"
    lines, depth, own, last, comment = text.split(nl), 0, None, None, False
    for i, line in enumerate(lines):
        s = line.strip()
        if comment or s.startswith("/*"):
            comment = "*/" not in s
            continue
        if re.match(r"#\s*(if|ifdef|ifndef)\b", s):
            depth += 1
        elif re.match(r"#\s*endif\b", s):
            depth -= 1
        elif depth == 0 and re.match(r"#\s*pragma once", s):
            last = i
        elif depth == 0 and re.match(r"#\s*(include|import)\b", s):
            last = i
            if own is None and '"' in s:
                own = i
    lines.insert(own if own is not None else (last + 1 if last is not None else 0), f'#include "{HEADER}"')
    return nl.join(lines)


def convert_all(engine=ENGINE, write=True):
    names, notes, changed = {text: name for name, (text, _what) in tags(engine).items()}, [], []
    for rel, path, text in sources(engine):
        if rel in ANSWERS or rel == HEADER:
            continue
        new = converted(text, names, notes, rel)
        if new != text:
            changed.append(rel)
            if write:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(with_include(new))
    return changed, notes


def main(argv):
    if argv in (["--convert"], ["--convert", "--dry"]):
        changed, notes = convert_all(write=len(argv) == 1)
        for rel, line, kind, what in notes:
            if kind not in ("I",):
                print(f"{kind:6} {rel}:{line}: {' '.join(what.split())[:150]}")
        print(f"{len(changed)} file(s) changed")
        return 0
    if argv:
        print(__doc__)
        return 2
    problems = check()
    print("\n".join(problems) if problems else f"{len(tags())} tags, and nothing in the engine prints past the log")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
