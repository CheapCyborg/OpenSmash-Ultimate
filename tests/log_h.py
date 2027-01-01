"""For the tests that compile a piece cut out of an engine source: what it speaks with (engine/include/engine/log.h), as the lines to put
before the piece. The words go to standard error. A test that compiles a whole source gives -DLOG_ALONE instead, and needs no log.c.
spoken() is for the tests that look for a line's words in a source."""
from pathlib import Path
import re

ENGINE = Path(__file__).resolve().parent.parent / "engine"
LOG_H = ('#ifndef _CRT_SECURE_NO_WARNINGS\n#define _CRT_SECURE_NO_WARNINGS\n#endif\n#ifndef LOG_ALONE\n#define LOG_ALONE\n#endif\n'
         f'#include "{(ENGINE / "include/engine/log.h").as_posix()}"\n')
TAGS = dict(re.findall(r'^TAG\((\w+), *"([^"]*)"', (ENGINE / "include/engine/log_tags.inc").read_text(encoding="utf-8"), re.M))
TAGGED = re.compile(r'\bLOG_(?:[EWIDT]|PART)\((\w+), *')


def spoken(source):
    """a source with each line's "[tag] " written out where the log puts it: LOG_I(rb, "x") is LOG_I("[rb] x")"""
    return re.sub(TAGGED.pattern + '"', lambda m: m.group(0)[:m.start(1) - m.start(0)] + '"[' + TAGS[m.group(1)] + '] ', source)
