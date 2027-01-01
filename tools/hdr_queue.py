#!/usr/bin/env python3
"""HDR's Quickplay queue: the official lobby's private code HDR players share, set for HDR mode and taken back after it.

The official lobby's Quickplay (and its rooms, Battle Arenas) puts together the games of one "part": the game build and
the lobby code, and - in netplay version 3 only - the mods (arena-server tools/net/rb_oslobby_relay.c on_join, the NEX
server's same_part). A game asks for version 2 unless its settings say 3 (engine/net/net.h NET_PROTOCOL_DEFAULT),
so on the official lobby without a code an HDR game's Quickplay can meet a game without HDR: a different match on each
side. A lobby code of their own keeps HDR players apart: the convention of HDR's community (zigzagulouszagger, who made
HDR's Quickplay work here, PR #751 and after): hdr1 North America, hdr2 Europe, hdr3 South America.

enter() (hdr.set_only on: the launcher's HDR card, `hdr.py only on`) sets the server to "<official lobby> hdrN"
when it is the official lobby with no code, and keeps the line from before in dump/hdr/queue.json. leave() (set_only
off: every start that isn't HDR's) puts that line back - only if the server is still what enter() set: a
choice the player made meanwhile (the game's settings menu, the launcher's Settings > Online) is theirs and stays.
A private code the player chose, a server of their own, the LAN or offline: left as they are (said by state()).
`hdr.py quickplay off` (dump/hdr/quickplay.txt "off"): no queue code either.

The netplay version (0.6.2): the HDR queue is a version 2 one, and a player whose settings say version 3 (the game's
Online > Netplay version) asked the lobby for another part and met nobody (Discord 15/12, E5).
protocol_enter() (every HDR start, whatever quickplay says) sets "2" when it is something else, keeping
what was there in dump/hdr/protocol.json; protocol_leave() puts it back, again only if it is still "2".
The settings themselves: tools/saved_settings.py."""
import json
import os

import saved_settings

# the region's code (OpenSmash.Core/ServerRegion.cs ids; HDR's community's numbers)
CODES = {"na-east": "hdr1", "eu": "hdr2", "sa": "hdr3"}
LABELS = {"na-east": "NA", "eu": "EU", "sa": "SA"}
DEFAULT_REGION = "eu"   # (no region known: the first of the table, as the game's own fallback - ServerRegion.All[0])
OFFICIAL_LOBBY = "eu.lobby.opensmashultimate.com:39421"   # (the line the launchers write for a private code:
                                                          # SettingDefaults.LineFromLobby; any region's lobby means "the
                                                          # official one", the region setting says which)
OFFICIAL_WORDS = ("auto", "na", "eu", "eos")
OLDER_LOBBIES = ("opensmash-lobby.duckdns.org", "smash.recomps.wtf")
MARK = ("dump", "hdr", "queue.json")


def _first_word(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                t = line.strip()
                if t and not t.startswith("#"):
                    return t.split()[0]
    except OSError:
        pass
    return ""


def region(root):
    """The region this install plays on: the one chosen, else Auto's last pick (config/server_region_auto.txt), else the
    first (EU)."""
    for w in ((saved_settings.get(root, "online.region") or "").split()[:1], [_first_word(os.path.join(root, "config", "server_region_auto.txt"))]):
        if w and w[0].lower() in CODES:
            return w[0].lower()
    return DEFAULT_REGION


def code(root):
    return CODES[region(root)]


def _official(host):
    h = host.lower()
    return h in OFFICIAL_WORDS or h.endswith(".lobby.opensmashultimate.com") or ".lobby.opensmashultimate.com:" in h \
        or any(h.startswith(o) for o in OLDER_LOBBIES)


def _mark(root):
    return os.path.join(root, *MARK)


def _load_mark(root):
    try:
        with open(_mark(root), encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) and isinstance(m.get("set"), str) else None
    except (OSError, ValueError):
        return None


def state(root):
    """What HDR's Quickplay plays on, for the launcher's card: {"kind": "queue"|"own"|"none", "code", "region"}.
    queue: the HDR queue (set, or set at the next HDR start); own: a private code the player chose; none: not the
    official lobby (a server of their own, the LAN, offline)."""
    r = region(root)
    line = saved_settings.get(root, "online.server") or ""
    words = line.split()
    mark = _load_mark(root)
    if mark and line == mark["set"]:
        return {"kind": "queue", "code": words[1] if len(words) > 1 else code(root), "region": r}
    if not words or not _official(words[0]):
        return {"kind": "none", "code": "", "region": r}
    if len(words) > 1:
        return {"kind": "own", "code": words[1], "region": r}
    return {"kind": "queue", "code": CODES[r], "region": r}


def enter(root, log=print):
    """HDR mode on: the official lobby with no code becomes the official lobby with the region's HDR code (the line from
    before kept in dump/hdr/queue.json). Already set: the code made the region's again. Returns state()."""
    want = OFFICIAL_LOBBY + " " + code(root)
    own, line = saved_settings.own(root, "online.server"), saved_settings.get(root, "online.server") or ""
    words, mark = line.split(), _load_mark(root)
    if mark and line == mark["set"]:
        if line != want:   # (the region changed since: its code)
            saved_settings.put(root, "online.server", want)
            mark["set"] = want
            _save_mark(root, mark)
    elif not words or _official(words[0]) and len(words) == 1:   # (none set: the game's default, the official lobby with no code)
        # (first: a stop between the two leaves it restorable. created: none was set, and none is again after it)
        _save_mark(root, {"before": line or "auto", "set": want, **({} if own else {"created": True})})
        saved_settings.put(root, "online.server", want)
        log(f"HDR Quickplay: the HDR queue (lobby code {code(root)}, {LABELS[region(root)]}); the lobby from before comes back after HDR")
    elif mark:   # (the player chose another line meanwhile: theirs)
        _drop_mark(root)
    return state(root)


def leave(root, log=print):
    """HDR mode off: the server from before HDR back, if it is still what enter() set. Whether it was."""
    mark = _load_mark(root)
    if not mark:
        return False
    back = (saved_settings.get(root, "online.server") or "") == mark["set"]
    if back:
        before = mark.get("before")
        saved_settings.put(root, "online.server", None if mark.get("created") else before if isinstance(before, str) and before.strip() else "auto")
        log("HDR Quickplay: the lobby from before HDR again (no HDR queue code)")
    _drop_mark(root)
    return back


def _save_mark(root, mark):
    p = _mark(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(mark, f)
    os.replace(tmp, p)


def _drop_mark(root):
    try:
        os.remove(_mark(root))
    except OSError:
        pass


PROTOCOL_MARK = ("dump", "hdr", "protocol.json")
HDR_PROTOCOL = "2"   # (engine/net/net.h NET_PROTOCOL: the version HDR's queue codes are on)


def _protocol_mark(root):
    return os.path.join(root, *PROTOCOL_MARK)


def protocol_enter(root, log=print):
    """HDR start: netplay version 2 when another one (3) is set, which is kept in dump/hdr/protocol.json. None set, or 2
    already: nothing to do (2 is the game's default). Whether it changed."""
    was = saved_settings.own(root, "online.protocol")
    if not was or was.split()[0] == HDR_PROTOCOL:
        return False
    mark = _protocol_mark(root)
    if not os.path.isfile(mark):   # (a mark there already: what was set before the first HDR start is the one to keep)
        os.makedirs(os.path.dirname(mark), exist_ok=True)
        with open(mark + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"before": was}, f)
        os.replace(mark + ".tmp", mark)
    saved_settings.put(root, "online.protocol", HDR_PROTOCOL)
    log(f"HDR: netplay version 2 for HDR's queue (the settings said {was}; put back after HDR)")
    return True


def protocol_leave(root, log=print):
    """Not an HDR start: the netplay version from before HDR back, if it is still 2 (one the player picked meanwhile stays
    theirs). Whether it was put back."""
    mark = _protocol_mark(root)
    try:
        with open(mark, encoding="utf-8") as f:
            before = json.load(f)["before"]
        # (before settings.ini it was the whole text of a file: its first line that is no comment)
        before = next(t for t in map(str.strip, before.splitlines()) if t and not t.startswith("#"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        before = None
    back = before is not None and (saved_settings.own(root, "online.protocol") or "").split()[:1] == [HDR_PROTOCOL]
    if back:
        saved_settings.put(root, "online.protocol", before)
        log("HDR: the netplay version from before HDR again")
    if os.path.exists(mark):
        os.remove(mark)
    return back
