"""For the tests that compile a piece cut out of an engine source: what it reads its switches with (engine/include/engine/setting.h) and speaks
with (log_h.py), as the lines to put before the piece. The real header and table, so a test sees the defaults the game has."""
from pathlib import Path

from log_h import LOG_H

SETTING_H = ('#ifndef _CRT_SECURE_NO_WARNINGS\n#define _CRT_SECURE_NO_WARNINGS\n#endif\n'
             f'#include "{(Path(__file__).resolve().parent.parent / "engine/include/engine/setting.h").as_posix()}"\n' + LOG_H)
