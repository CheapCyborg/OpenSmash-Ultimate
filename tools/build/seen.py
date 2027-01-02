"""A running game seen from outside: its size, a picture of its window, and the window closed as a player closes it. Windows."""
import ctypes
import os
import struct
import zlib

if os.name == "nt":
    from ctypes import wintypes
    user, gdi, kernel, psapi = (ctypes.WinDLL(n, use_last_error=True) for n in ("user32", "gdi32", "kernel32", "psapi"))
    for f in (user.GetWindowDC, gdi.CreateCompatibleDC, gdi.CreateCompatibleBitmap, gdi.SelectObject, kernel.OpenProcess):
        f.restype = ctypes.c_void_p
    EACH = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD), *((n, ctypes.c_size_t) for n in (
            "peak_set", "set", "peak_paged", "paged", "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile", "private"))]


def hash40(text):
    """The game's hash of a name: its length over its CRC-32."""
    return len(text) << 32 | zlib.crc32(text.encode())


def kinds(pid):
    """{"Event": 200, "Thread": 60, ...}: a process's open handles by what they are; {} when Windows does not say."""
    nt, h = ctypes.WinDLL("ntdll"), kernel.OpenProcess(0x400, False, pid)   # (PROCESS_QUERY_INFORMATION)

    def ask(call, *first):
        size = 1 << 16
        while size < 1 << 24:
            b = ctypes.create_string_buffer(size)
            r = call(*first, b, size, None) & 0xffffffff
            if r != 0xC0000004:   # (STATUS_INFO_LENGTH_MISMATCH: a larger buffer)
                return None if r else b.raw
            size *= 2
        return None
    try:
        held = h and ask(nt.NtQueryInformationProcess, ctypes.c_void_p(h), 51)   # (ProcessHandleInformation: a count, then 40 bytes a handle)
        types = held and ask(nt.NtQueryObject, None, 3)   # (ObjectTypesInformation: a count, then each type with its name behind it)
        if not types:
            return {}
        names, at = {}, 8
        for _ in range(struct.unpack_from("<I", types)[0]):
            length, room = struct.unpack_from("<HH", types, at)
            names[types[at + 90]] = types[at + 104:at + 104 + length].decode("utf-16-le")
            at += 104 + (room + 7 & ~7)
        out = {}
        for i in range(struct.unpack_from("<Q", held)[0]):
            n = struct.unpack_from("<I", held, 16 + 40 * i + 28)[0]
            out[names.get(n, str(n))] = out.get(names.get(n, str(n)), 0) + 1
        return out
    finally:
        if h:
            kernel.CloseHandle(ctypes.c_void_p(h))


def size(pid):
    """{"mb": private memory, "handles": open handles} of a process, {} when it is gone."""
    h = kernel.OpenProcess(0x1000 | 0x10, False, pid)
    if not h:
        return {"mb": 0, "handles": 0}
    try:
        c, n = Counters(cb=ctypes.sizeof(Counters)), wintypes.DWORD()
        psapi.GetProcessMemoryInfo(ctypes.c_void_p(h), ctypes.byref(c), c.cb)
        kernel.GetProcessHandleCount(ctypes.c_void_p(h), ctypes.byref(n))
        return {"mb": c.private >> 20, "handles": n.value}
    finally:
        kernel.CloseHandle(ctypes.c_void_p(h))


def window(pid):
    """(window, width, height) of a process's own large window, or None."""
    found = []

    @EACH
    def each(h, _):
        owner, r = wintypes.DWORD(), wintypes.RECT()
        user.GetWindowThreadProcessId(h, ctypes.byref(owner))
        user.GetWindowRect(h, ctypes.byref(r))
        if owner.value == pid and user.IsWindowVisible(h) and r.right - r.left > 300:
            found.append((h, r.right - r.left, r.bottom - r.top))
        return True
    user.EnumWindows(each, 0)
    return found[0] if found else None


def boxes(pid):
    """The titles of the message boxes a process shows: windows of Windows' own class for them, which no game window of ours is."""
    found = []

    @EACH
    def each(h, _):
        owner, kind, title = wintypes.DWORD(), ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(256)
        user.GetWindowThreadProcessId(h, ctypes.byref(owner))
        user.GetClassNameW(h, kind, 64)
        if owner.value == pid and kind.value == "#32770" and user.IsWindowVisible(h):
            user.InternalGetWindowText(h, title, 256)   # (GetWindowText would ask the other program's thread, and wait for it)
            found.append(title.value or "(no title)")
        return True
    user.EnumWindows(each, 0)
    return found


def close(pid):
    """WM_CLOSE, as the window's close button gives. False when it has no window."""
    w = window(pid)
    return bool(w) and bool(user.PostMessageW(wintypes.HWND(w[0]), 0x10, 0, 0))


def png(path, width, height, bgrx):
    rows = bytearray()
    for y in range(height):
        row = bgrx[y * width * 4:(y + 1) * width * 4]
        rgb = bytearray(width * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = row[2::4], row[1::4], row[0::4]
        rows += b"\0" + rgb

    def part(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(bytes(rows), 6)) + part(b"IEND", b""))


def picture(pid, path):
    """The process's own window, whatever covers it. False when it has none (a hidden run)."""
    found = window(pid)
    if not found:
        return False
    h, w, t = found
    p = ctypes.c_void_p
    dc = p(user.GetWindowDC(wintypes.HWND(h)))
    memory = p(gdi.CreateCompatibleDC(dc))
    bitmap = p(gdi.CreateCompatibleBitmap(dc, w, t))
    gdi.SelectObject(memory, bitmap)
    user.PrintWindow(wintypes.HWND(h), memory, 2)
    data = ctypes.create_string_buffer(w * t * 4)
    gdi.GetDIBits(memory, bitmap, 0, t, data, ctypes.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, w, -t, 1, 32, 0, 0, 0, 0, 0, 0), 44), 0)
    gdi.DeleteObject(bitmap)
    gdi.DeleteDC(memory)
    user.ReleaseDC(wintypes.HWND(h), dc)
    png(path, w, t, data.raw)
    return True
