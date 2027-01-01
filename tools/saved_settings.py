"""What the player set, for the scripts and the web launcher: config/settings.ini. The same rules as the game's (engine/core/saved.c)
and the launcher's (OpenSmash.Core/SavedSettings.cs): it holds only what was set, a comment has a line of its own, and what the
files of before it say (display.ini, online_*.txt, ...) is read until it is carried over, at the first change here or there. A
setting's name is "section.key"; the names and defaults are saved_settings_table.py's, which tools/repo/settings.py --write writes."""
import os

from saved_settings_table import HEAD, ROWS

SHIPPED = "online_server.txt"   # (in the install's own folder: the lobby a download comes with, used while none is set)


def path_of(root):
    """config/settings.ini; the game writes it beside config/ while that folder cannot be made."""
    own, beside = os.path.join(root, "config", "settings.ini"), os.path.join(root, "settings.ini")
    return beside if not os.path.isfile(own) and os.path.isfile(beside) and not os.path.isfile(os.path.join(root, "config", "version.ini")) else own


def _text(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8-sig", "replace")
    except OSError:
        return ""


def _first_line(path):
    return next((t for t in map(str.strip, _text(path).splitlines()) if t and not t.startswith("#")), None)


def _find(lines, section, key):
    """The key's line and the last line of its section (-1: none). section None: anywhere, the last one counts."""
    here, at, last = section is None, -1, -1
    for i, raw in enumerate(lines):
        t = raw.strip()
        if t.startswith("["):
            here = section is None or t[1:].split("]")[0].strip().lower() == section
        elif here and "=" in t and t[0] not in ";#" and t.split("=")[0].strip().lower() == key and (at < 0 or section is None):
            at = i
        if here and t:
            last = i
    return at, last


def of_display_ini(path, key):
    """A key of a display.ini (the one before settings.ini, or a test's own: SSBU_DISPLAY)."""
    lines = _text(path).splitlines()

    def value(k):
        at, _last = _find(lines, None, k)
        v = lines[at].split("=", 1)[1].strip() if at >= 0 else None
        cut = next((i for i in range(1, len(v)) if v[i] in ";#" and v[i - 1] in " \t"), len(v)) if v else 0
        return v[:cut].strip() if v is not None else None
    v = value(key)
    # (#429: a launcher of the v0.3.0 alphas wrote renderer = d3d11 at every Play; renderer_menu was the menu's own choice then)
    return value("renderer_menu") or v if key == "renderer" and v and v.lower() == "d3d11" else v


def _old_value(root, name):
    file, key, _default = ROWS[name]
    made = os.path.isfile(os.path.join(root, "config", "version.ini"))   # (config/ made: what is beside it does not count)
    for path in (os.path.join(root, "config", file), *([] if made else [os.path.join(root, file)])):
        if os.path.isfile(path) and path != os.path.join(root, SHIPPED):
            if file == "launcher.ini":
                lines = _text(path).splitlines()
                at, _last = _find(lines, "opensmash", key)
                return lines[at].split("=", 1)[1].strip() or None if at >= 0 else None
            return (of_display_ini(path, key) if key else _first_line(path)) or None
    return None


def own(root, name):
    """What is set in this install, None when nothing is (then the game goes by its default)."""
    path = path_of(root)
    if os.path.isfile(path):
        section, key = name.split(".")
        lines = _text(path).splitlines()
        at, _last = _find(lines, section, key)
        return lines[at].split("=", 1)[1].strip() or None if at >= 0 else None
    return _old_value(root, name)


def get(root, name):
    """What the game goes by: what is set, for the server else what the download came with."""
    value = own(root, name)
    return _first_line(os.path.join(root, SHIPPED)) if value is None and name == "online.server" else value


def value(root, name):
    """What the game goes by, its own default included."""
    return get(root, name) or ROWS[name][2]


def _write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def _carry_over(root, path):
    text, section = "\n".join(HEAD) + "\n", ""
    for name in ROWS:
        was = _old_value(root, name)
        if was and not (ROWS[name][0] == "display.ini" and was.lower() == ROWS[name][2].lower()):   # (the game wrote that file with every default in it)
            if name.split(".")[0] != section:
                section = name.split(".")[0]
                text += f"\n[{section}]\n"
            text += f"{name.split('.')[1]} = {was}\n"
    _write(path, text.replace("\n", os.linesep))
    for file in {row[0] for row in ROWS.values()} - {"launcher.ini"}:   # (the launcher's own: it stays)
        was, old = os.path.join(root, "config", file), os.path.join(root, "config", "old")
        try:
            if os.path.isfile(was):
                os.makedirs(old, exist_ok=True)
                os.replace(was, os.path.join(old, file))
        except OSError:
            pass   # (not read any more: the game moves it at its next start)


def put(root, name, value):
    """value None or "": not set any more."""
    value = " ".join((value or "").split("\n")).strip()
    path, (section, key) = path_of(root), name.split(".")
    if not os.path.isfile(path):
        _carry_over(root, path)
    text = _text(path)
    end, lines = "\r\n" if "\r\n" in text else "\n", text.splitlines()
    at, last = _find(lines, section, key)
    if at >= 0:
        lines[at:at + 1] = [lines[at].split("=", 1)[0] + "= " + value] if value else []
    elif value and last >= 0:
        lines.insert(last + 1, f"{key} = {value}")
    elif value:
        lines += [""] * bool(lines and lines[-1].strip()) + [f"[{section}]", f"{key} = {value}"]
    changed = "".join(line + end for line in lines)
    if changed != text:   # (its date says who wrote last)
        _write(path, changed)
