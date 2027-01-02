"""Builds a program out of pieces of the rollback's C (engine/rollback/hle_rb_state.c, engine/rollback/hle_rb_core.c) taken from the source, for the tests
that run them on made-up memory: clang-cl on Windows; elsewhere clang with the platform layer the game has there (engine/platform/posix/win32.c, with
engine/platform/macos/'s memory and platform parts on macOS), as tests/test_kernel_map_memory.py builds maptest.c."""
from pathlib import Path
import os
import platform
import shutil
import subprocess
import sys
from setting_h import SETTING_H  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
WINDOWS = os.name == 'nt'

if WINDOWS:
    import cc  # noqa: E402
    HAVE = os.path.exists(cc.CLANG)
else:
    HAVE = shutil.which('clang') is not None and platform.machine() in (('arm64',) if sys.platform == 'darwin' else ('x86_64', 'AMD64'))
NEEDS = 'needs clang-cl on Windows, or clang on x86-64 Linux or an Apple silicon Mac'


def fight_found():
    """what the two games found of each other (FightFound, its variable FF) with the types it is made of: for a piece that uses it. It
    needs u8, u32, u64 and hle_rb_net.h before it"""
    core = (ROOT / 'engine/rollback/hle_rb_core.c').read_text(encoding='utf-8')
    a = core.index('#define AP_KEEP 512')
    return core[a:core.index('\n', core.index('\nstatic FightFound FF', a) + 1) + 1]


def fight_play():
    """the fight as it is played (FightPlay, its variable PL) with the type it is made of and its state at rest: for a piece that uses
    it. It needs u32 and hle_rb_net.h before it"""
    core = (ROOT / 'engine/rollback/hle_rb_core.c').read_text(encoding='utf-8')
    a = core.index('typedef struct PaceCount {')
    return core[a:core.index('\n', core.index('\nstatic void play_clear', a) + 1) + 1]


def tie_hold():
    """the wait for a sudden death (TieHold, its variable TH) and its end: for a piece that uses it. It needs u32 before it"""
    core = (ROOT / 'engine/rollback/hle_rb_core.c').read_text(encoding='utf-8')
    a = core.index('typedef struct TieHold {')
    return core[a:core.index('\n', core.index('\nstatic void tie_clear', a) + 1) + 1]


def build(code, folder, name):
    """(the compiler's result, the program's path)"""
    src = os.path.join(folder, name + '.c')
    if WINDOWS:
        exe = os.path.join(folder, name + '.exe')
        cmd = [cc.CLANG, '/nologo', '-DLOG_ALONE', '/O2', *cc.LINK_FLAGS, src, '/Fe' + exe, '/Fo' + folder + os.sep, '/link', *cc.LINK_OPTIONS]
    else:
        exe = os.path.join(folder, name)
        code = code.replace('#include <intrin.h>\n', '')
        mac = sys.platform == 'darwin'   # (engine/platform/macos/include has Arm's <emmintrin.h>: on x86-64 looked in last, for <windows_base.h> alone)
        layer = ['engine/platform/posix/win32.c'] + (['engine/platform/macos/memory.c', 'engine/platform/macos/platform.c'] if mac else ['-lpthread'])
        cmd = ['clang', '-DLOG_ALONE', '-O2', '-w', *(['-I', 'engine/platform/macos/include'] if mac else ['-idirafter', 'engine/platform/macos/include']), '-I', 'engine/platform/posix/include', '-I', 'engine', src, *layer, '-o', exe]
    Path(src).write_text(SETTING_H + code, encoding='utf-8')
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True), exe
