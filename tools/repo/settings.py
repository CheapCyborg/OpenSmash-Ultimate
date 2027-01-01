#!/usr/bin/env python3
"""The one table of settings, engine/include/engine/settings.inc (docs/adr/0010-one-table-of-settings.md).

    python tools/repo/settings.py            says what is wrong
    python tools/repo/settings.py --write    puts the rows in order, writes docs/reference/settings.md, and the app's and the scripts' list of the saved settings
    python tools/repo/settings.py --convert  the engine's getenv("SSBU_X") become setting(SSBU_X): after a merge from upstream

Wrong is: a switch of ours asked of the environment past the table, a row nothing reads, a settings file beside
settings.ini, a reference page or an app's list older than the table. A name without a row does not compile, so it is
not looked for here. tests/test_engine_settings.py runs this."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENGINE = os.path.join(ROOT, "engine")
TABLE = "include/engine/settings.inc"
HEADER = "include/engine/setting.h"
PAGE = os.path.join(ROOT, "docs", "reference", "settings.md")
APP = os.path.join(ROOT, "OpenSmash.Core", "SavedSettings.generated.cs")
SCRIPTS = os.path.join(ROOT, "tools", "saved_settings_table.py")
SOURCES = (".c", ".cpp", ".h", ".inc", ".m", ".mm")
SCOPES = {"PLAYER": "For players", "SESSION": "Given by the launcher or a script, for one start", "DEV": "For developers and tests"}
# Other programs' and the system's own names, which the engine reads or hands on. None is a setting of ours.
OTHERS = {"HOME", "LANG", "LC_ALL", "LC_MESSAGES", "LOCALAPPDATA", "TEMP", "TMP", "TMPDIR", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR",
          "DBUS_SYSTEM_BUS_ADDRESS", "VK_DRIVER_FILES", "VK_ICD_FILENAMES", "DXVK_SHADER_CACHE", "DXVK_SHADER_CACHE_PATH", "MESA_SHADER_CACHE_DIR",
          "MESA_SHADER_CACHE_DISABLE", "MESA_SHADER_CACHE_MAX_SIZE", "MESA_GLSL_CACHE_DIR", "__GL_SHADER_DISK_CACHE", "__GL_SHADER_DISK_CACHE_PATH",
          "__GL_SHADER_DISK_CACHE_SIZE", "N10_GRID_MAX"}
# Asked with a name that is no text on the spot: the user's and the PC's name, to keep them out of a report.
BY_VARIABLE = {("gfx/vk/gpu_vk.c", "own[i]")}
# The game library's own read: its header is part of what a game library is made for, and has no engine behind it.
IN_THE_LIBRARY = {"SSBU_UPPER_HALVES": "include/engine/upper_halves.h"}
ROW = re.compile(r'^(FLAG|NUMBER|WORDS|SAVED|KEPT)\((.*)\)$')
ASKED = re.compile(r'\b(?:getenv|GetEnvironmentVariable[AW]?|secure_getenv)\s*\(\s*(L?"[^"]*"|[^,()]*)')
CODE = re.compile(r"""/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)
USED = re.compile(r"\b(?:setting|setting_on|setting_number|SETTING_NAME)\((\w+)\)")


def fields(text):
    """The parts of a row, texts without their quotes."""
    return [a if quoted is None else quoted for quoted, a in
            ((m[1], m[2]) for m in re.finditer(r'\s*(?:"([^"]*)"|([^,"]*?))\s*(?:,|$)', text)) if quoted is not None or a]


def table(path=None):
    """[(kind, its parts)] in the file's order; ValueError for a line that is no row."""
    rows = []
    with open(path or os.path.join(ENGINE, *TABLE.split("/")), encoding="utf-8") as f:
        text = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
    for line in text.splitlines():
        if line.strip():
            m = ROW.match(line.strip())
            parts = fields(m[2]) if m else []
            if len(parts) != {"FLAG": 4, "NUMBER": 4, "WORDS": 3, "SAVED": 9, "KEPT": 7}.get(m[1] if m else "", -1):
                raise ValueError(f"{TABLE}: not a row: {line.strip()}")
            rows.append((m[1], parts))
    return rows


def without_comments(text):
    return CODE.sub(lambda m: "\n" * m[0].count("\n") if m[0][0] == "/" else m[0], text)


def sources(engine=ENGINE):
    for folder, dirs, names in os.walk(engine):
        dirs[:] = sorted(d for d in dirs if d != "third_party")
        for name in sorted(names):
            if name.endswith(SOURCES) and not name.startswith("._"):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8", newline="") as f:
                    yield os.path.relpath(path, engine).replace(os.sep, "/"), path, f.read()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def page(rows):
    """docs/reference/settings.md"""
    def cell(text):
        return text.replace("|", "\\|")
    out = ["# Settings", "",
           "Written by `python tools/repo/settings.py --write` from [`settings.inc`](../../engine/include/engine/settings.inc): change that, not this page.", "",
           "Two kinds. **Saved settings** are in `config/settings.ini` (and two smaller files), which the launcher and the game's own menu change. **Switches** are environment",
           "variables, for one start; one that names a saved setting wins over the file. Players need the first table only.", "",
           "The switches for developers are for tests, comparisons and finding faults. They can go away at any time, and some change how a fight runs: online,",
           "both players need the same.", ""]
    saved = [("settings.ini", f"[{p[0]}] {p[1]}", *p[4:]) if kind == "SAVED" else p for kind, p in rows if kind in ("SAVED", "KEPT")]
    out += ["## Saved settings", ""]
    for file in dict.fromkeys(p[0] for p in saved):
        out += [f"### `{file}`", "", "| Setting | What it does | Values | Default | Counts | Switch |", "|---|---|---|---|---|---|"]
        out += [f"| {f'`{key}`' if key != 'its first line' else key} | {cell(text)} | {cell(values)} | {f'`{otherwise}`' if otherwise else ''} | "
                f"{'at once' if apply == 'LIVE' else 'from the next start'} | {f'`{env}`' if env != 'NONE' else ''} |"
                for f_, key, env, values, otherwise, apply, text in saved if f_ == file]
        out.append("")
    for scope, title in SCOPES.items():
        out += [f"## Switches: {title[0].lower() + title[1:]}", "", "| Switch | What it does | Default |", "|---|---|---|"]
        for kind, p in rows:
            if kind not in ("SAVED", "KEPT") and p[-2] == scope:
                default = {"FLAG": {"1": "on", "0": "off"}.get(p[1], "")}.get(kind, p[1] if kind == "NUMBER" else "")
                out.append(f"| `{p[0]}` | {cell(p[-1])} | {default} |")
        out.append("")
    return "\n".join(out)


def head():
    """The lines a new settings.ini begins with."""
    return re.findall(r'"(.*?)\\n"', re.search(r"HEAD\[\] =\n(.*?);\n", read(os.path.join(ENGINE, "core", "saved.c")), re.S)[1])


def app(rows):
    """OpenSmash.Core/SavedSettings.generated.cs: the same settings, for the launcher."""
    lines = [f'            new("{p[0]}.{p[1]}", "{p[2]}", "{p[3]}", "{p[6]}"),' for kind, p in rows if kind == "SAVED"]
    return "\n".join(["// Written by python tools/repo/settings.py --write from engine/include/engine/settings.inc: change that, not this file.",
                      "namespace OpenSmash.Core", "{", "    static partial class SavedSettings", "    {",
                      "        // (its name; the file and key before settings.ini, \"\" a file of one line; the game's own value)",
                      "        static readonly Row[] Rows =", "        {", *lines, "        };", "        static readonly string[] Head =", "        {",
                      *[f'            "{line}",' for line in head()], "        };", "    }", "}", ""])


def scripts(rows):
    """tools/saved_settings_table.py: the same settings, for the scripts."""
    return "\n".join(["# Written by python tools/repo/settings.py --write from engine/include/engine/settings.inc: change that, not this file.",
                      "# (its name: the file and key before settings.ini, \"\" a file of one line; the game's own value)", "ROWS = {",
                      *[f'    "{p[0]}.{p[1]}": ("{p[2]}", "{p[3]}", "{p[6]}"),' for kind, p in rows if kind == "SAVED"], "}",
                      "HEAD = [", *[f'    "{line}",' for line in head()], "]", ""])


# A settings file of before settings.ini, asked for in the engine: a merge from upstream brings one. These two know them: they carry them over.
OLD_FILE = re.compile(r"\bCONFIG_(?:DISPLAY|ONLINE_\w+)\b|\bdisplay_ini_path\b|settings_line_(?:read|write)\(\s*\"config/")
CARRY_OVER = {"core/saved.c", "core/hle_config.c"}


def saved_problems(rows, engine):
    """The table's saved settings against what reads them."""
    ours = [f"SAVED_{p[0]}_{p[1]}" for kind, p in rows if kind == "SAVED"]
    problems = [f"{TABLE}: {n} is there twice" for n in sorted({n for n in ours if ours.count(n) > 1})]
    used = set()
    for rel, _path, text in sources(engine):
        code = without_comments(text)
        used |= set(re.findall(r"\bSAVED_\w+", code)) if rel not in CARRY_OVER else set()
        problems += [f"engine/{rel}:{code.count(chr(10), 0, m.start()) + 1}: {m[0]}: a settings file of its own: give the setting a SAVED row in {TABLE} and "
                     "read it with saved_get (core/saved.h)" for m in OLD_FILE.finditer(code) if rel not in CARRY_OVER]
    return problems + [f"{TABLE}: nothing reads {n}: take the row out" for n in ours if n not in used]


def check(engine=ENGINE, page_file=PAGE, app_file=APP):
    """What is wrong, in words ([]: nothing)."""
    try:
        rows = table(os.path.join(engine, *TABLE.split("/")))
    except ValueError as e:
        return [str(e)]
    names = [p[0] for kind, p in rows if kind not in ("SAVED", "KEPT")]
    problems = [f"{TABLE}: {n} is there twice" for n in sorted({n for n in names if names.count(n) > 1})]
    problems += [f"{TABLE}: {p[0]}: no scope {p[-2]}" for kind, p in rows if kind not in ("SAVED", "KEPT") and p[-2] not in SCOPES]
    problems += [f"{TABLE}: {p[1]}: its switch {p[-5]} has no row" for kind, p in rows if kind in ("SAVED", "KEPT") and p[-5] not in ("NONE", *names)]
    used = set()
    for rel, _path, text in sources(engine):
        if rel == HEADER:
            continue
        code = without_comments(text)
        used |= set(USED.findall(code))
        for m in ASKED.finditer(code):
            asked = m[1].strip()
            name = asked.lstrip("L").strip('"')
            if IN_THE_LIBRARY.get(name) == rel:
                used.add(name)
            elif name not in OTHERS and (rel, asked) not in BY_VARIABLE and not asked.startswith("const char *"):
                problems.append(f"engine/{rel}:{code.count(chr(10), 0, m.start()) + 1}: asks the environment for {asked}: give it a row in {TABLE} and "
                                "read it with setting(...) (include/engine/setting.h)")
    problems += [f"{TABLE}: nothing reads {n}: take the row out" for n in names if n not in used]
    problems += saved_problems(rows, engine)
    if not problems:
        for path, name, text in ((page_file, "docs/reference/settings.md", page(rows)), (app_file, "OpenSmash.Core/SavedSettings.generated.cs", app(rows)),
                                 (SCRIPTS, "tools/saved_settings_table.py", scripts(rows))):
            if not os.path.isfile(path) or read(path) != text:
                problems.append(f"{name} is older than the table: python tools/repo/settings.py --write")
    return problems


def write():
    path = os.path.join(ENGINE, *TABLE.split("/"))
    rows = table(path)
    with open(path, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    # (each run of switch rows by scope as it stands in the file: sorted by name inside it)
    out, run = [], []
    for line in [*lines, ""]:
        if re.match(r"(FLAG|NUMBER|WORDS)\(", line):
            run.append(line)
            continue
        out += sorted(run, key=lambda r: r.partition("(")[2].partition(",")[0])
        run = []
        out.append(line)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(out[:-1]))
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(page(rows))
    with open(APP, "w", encoding="utf-8", newline="\n") as f:
        f.write(app(rows))
    with open(SCRIPTS, "w", encoding="utf-8", newline="\n") as f:
        f.write(scripts(rows))
    return len(rows)


# The three ways nearly every switch is read, each in a block of its own, so that the pointer is used nowhere else.
READ = r"\{\s*(?:const )?char \*(\w+) = getenv\(\"((?:SSBU|OPENSMASH)_\w+)\"\);\s*([\w\[\]\.\->]+\s*=|return)\s*"
KINDS = (("setting_on", "1", re.compile(READ + r"(?:!\(\1 && (?:\*\1|\1\[0\]) == '0'\)|!\1 \|\| (?:\*\1|\1\[0\]) != '0');\s*\}")),
         ("setting_on", "0", re.compile(READ + r"\1 && (?:\*\1|\1\[0\]) == '1';\s*\}")),
         ("setting_number", None, re.compile(READ + r"\1 && \*\1 \? atoi\(\1\) : (-?\d+);\s*\}")))


def convert(text, defaults):
    """The text with its getenv("SSBU_X") by way of the table. defaults: {name: (kind, default)}, filled with what the reads say."""
    parts, at = [], 0   # (comments stay as they are)
    for m in re.finditer(r"/\*.*?\*/", text, re.S):
        parts += [text[at:m.start()], m[0]]
        at = m.end()
    parts.append(text[at:])
    for i in range(0, len(parts), 2):
        for how, default, pattern in KINDS:
            def put(m, how=how, default=default):
                value = default if default is not None else m[4]
                kind = "FLAG" if how == "setting_on" else "NUMBER"
                if defaults.setdefault(m[2], (kind, value)) != (kind, value):
                    return m[0]
                said = f"{m[3]} {how}({m[2]});"
                alone = re.search(r"\bif \([^{};]*\)\s*$", m.string[:m.start()])   # (no function's own braces)
                return said if alone else "{ " + said + " }"
            parts[i] = pattern.sub(put, parts[i])
        parts[i] = re.sub(r'\bgetenv\("((?:SSBU|OPENSMASH)_\w+)"\)', r"setting(\1)", parts[i])
    return "".join(parts)


def with_include(text, rel):
    """The text with setting.h among its includes: before the first of the engine's own that no #if holds, else after the last of all."""
    if HEADER in text:
        return text
    nl = "\r\n" if "\r\n" in text else "\n"
    lines, depth, own, last = text.split(nl), 0, None, None
    comment = False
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
    at = own if own is not None else (last + 1 if last is not None else 0)
    lines.insert(at, f'#include "{HEADER}"')
    return nl.join(lines)


def convert_all(engine=ENGINE):
    rows = {p[0]: (kind, p[1]) for kind, p in table(os.path.join(engine, *TABLE.split("/"))) if kind not in ("SAVED", "KEPT")}
    defaults, changed = {n: v for n, v in rows.items() if v[0] != "WORDS"}, []
    for rel, path, text in sources(engine):
        new = convert(text, defaults)
        if new != text and rel != HEADER:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(with_include(new, rel))
            changed.append(rel)
    return changed, {n: v for n, v in defaults.items() if n not in rows}


def main(argv):
    if argv == ["--convert"]:
        changed, new = convert_all()
        print(f"{len(changed)} file(s) changed" + "".join(f"\n  {n}: {kind} {value}" for n, (kind, value) in sorted(new.items())))
        return 0
    if argv == ["--write"]:
        print(f"{write()} rows written to docs/reference/settings.md and OpenSmash.Core/SavedSettings.generated.cs")
        return 0
    if argv:
        print(__doc__)
        return 2
    problems = check()
    print("\n".join(problems) if problems else f"{len(table())} settings, each in the table and read")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
