#!/usr/bin/env python3
"""A test build: one zip for a few people to try a version that is not released, and to play each other with it (Windows).

    python tools/release/make_test_build.py --name test-1 [--rev HEAD] [--exe OpenSmash.exe] [--out work/dist]

The zip has one folder, OpenSmash-Next-<name>: the project's files at a commit, OpenSmash.exe built from this checkout (or the one
given), START HERE.txt, and two files that differ from the sources:

    tools/test_build.txt    makes it a test build (OpenSmash.Core/TestBuild.cs, tools/install_opensmash.ps1): no official
                            lobby, accounts, reports, updates or news, and nothing noted outside its own folder
    online_server.txt       off

Nothing of the game is in it: each person builds it from their own copy, as with a release. Every file is looked through for game
data first (make_release.py audit). It uploads nothing."""
import argparse
import io
import os
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE)]
import make_release   # noqa: E402

GUIDE = """OpenSmash Next - {name}
A test build for playing a friend directly. It is not a release.

BEFORE YOU START
  - Windows 10 or 11 (64-bit), and about 15 GB free on the drive.
  - Your own copy of Super Smash Bros. Ultimate with its 13.0.5 update, and your own keys (prod.keys and title.keys).
    No game files come with this, and nobody here can send you any.
  - It lives in this folder alone. An OpenSmash you already have is not touched, but only one launcher opens at a time: close
    the other one first. Your save and mods of the other one are not in this one.

SET UP (once)
  1. Unzip this folder somewhere short, for example C:\\Games. Not in Downloads, OneDrive or Program Files.
  2. Open OpenSmash.exe. Windows may say it does not know the program: More info, then Run anyway.
  3. Show it your game files and your keys with Browse. If it asks about Microsoft's licence terms, read them and accept them: it
     then downloads a compiler (about 600 MB). Then press "Build the game". Expect 10 to 45 minutes.
  Keep the game's files where they are afterwards: they are read from there.

PLAY EACH OTHER
  Both of you need this same build, with no mods: use Private room on the Vanilla card of the Play page.
  The host:    Private room > Host. Allow ssbu.exe if Windows asks. The room code is copied for you: send it to your friend, and to
               nobody else, because it contains your internet address.
               In the game: Local Wireless (the console with waves, in the strip on the right of the main menu) > Create a Room.
               When your friend's challenge appears: OK.
               Both pick a stage and a fighter. When both are Ready, "L+R Start" appears at the top right: the host presses L and R.
  The friend:  Private room > Join, with the code.
               In the game: Local Wireless, then pick the host in the list.
  If the friend cannot get in, the host's router did not open the port: forward UDP 39420 to the host's PC, or let the other one
  host.

WHAT TO SEND BACK IF SOMETHING GOES WRONG
  build\\play.log (the game) and install.log (the set-up), from both PCs, and about what time it happened.
  They can hold your online name and internet address: send them to the person you are testing with, not to a public page.

To remove it, delete this folder.

Made from commit {commit}.
"""


def commit_of(rev):
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", rev + "^{commit}"], capture_output=True, text=True, check=True).stdout.strip()


def launcher(version, out):
    """OpenSmash.exe of this checkout, as the release's is made"""
    shutil.rmtree(out / "win-x64", ignore_errors=True)   # (the last one made here: publish_avalonia.py takes an empty folder only)
    subprocess.run([sys.executable, str(ROOT / "tools" / "publish_avalonia.py"), "--rid", "win-x64", "--version", version, "--output-root", str(out)], check=True)
    return out / "win-x64" / "OpenSmash.Avalonia.exe"


def changed(name, commit):
    """the package's files that are not the sources' own"""
    text = lambda s: s.replace("\n", "\r\n").encode("utf-8")
    return {"tools/test_build.txt": text(f"{name}\n{commit}\n"),
            "online_server.txt": text("# A test build: no lobby. To play a friend: PLAY > Private room in OpenSmash.exe.\noff\n"),
            "START HERE.txt": text(GUIDE.format(name=name, commit=commit))}


def build(name, rev, exe, out):
    commit = commit_of(rev)
    source = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=zip", commit], capture_output=True, check=True).stdout
    own, top = changed(name, commit), f"OpenSmash-Next-{name}"
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{top}-Windows-x64.zip"
    with zipfile.ZipFile(io.BytesIO(source)) as src, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as dst:
        for info in src.infolist():
            if info.is_dir() or info.filename in own or info.filename == "OpenSmash.exe":
                continue
            data = src.read(info)
            info.filename = f"{top}/{info.filename}"
            dst.writestr(info, data, zipfile.ZIP_DEFLATED)
        for path, data in own.items():
            dst.writestr(f"{top}/{path}", data)
        dst.write(exe, f"{top}/OpenSmash.exe")
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="such as test-1")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--exe", type=pathlib.Path, help="an OpenSmash.exe made before")
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "work" / "dist")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.name):
        ap.error("--name: small letters, digits and dashes")
    version = (ROOT / "tools" / "release_version.txt").read_text(encoding="utf-8").strip() + "-next." + a.name.replace("-", ".")
    target = build(a.name, a.rev, a.exe or launcher(version, a.out / "launcher"), a.out)
    if make_release.main(["audit", str(target)]):
        target.unlink()
        return 1
    print(f"{target} ({os.path.getsize(target) / 1048576:.0f} MB)\nSHA-256 {make_release.sha256(str(target))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
