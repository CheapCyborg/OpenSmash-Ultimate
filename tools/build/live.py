"""What `dev` shows while something runs: a game's log as it is written, and one line at the bottom that says what is going on.

Only in a terminal. Into a file or a pipe (CI, another program) `dev` says what it always said."""
import os
import re
import shutil
import sys
import time

COLOURS = {"red": "31", "yellow": "33", "green": "32", "cyan": "36", "dim": "90"}
# one line for each shader first used: hundreds in a match. They are in the file, and counted here
DETAIL = re.compile(r"^\[vulkan\] (made in play|program cost):")
TAG = re.compile(r"^(\[[^\]]{1,24}\])")
BAD = re.compile(r"^\*\*\* |\bfatal\b|^\[exit\] code [1-9]", re.I)
ODD = re.compile(r"\b(error|failed|cannot|STUCK)\b|draws left out", re.I)
_status = {"width": 0, "at": 0.0}


def on():
    return sys.stdout is not None and sys.stdout.isatty()


def colour(text, name):
    if not on() or os.environ.get("NO_COLOR"):
        return text
    if os.name == "nt" and "vt" not in _status:
        _status["vt"] = os.system("")   # (Windows: turns the console's colours on)
    return f"\x1b[{COLOURS[name]}m{text}\x1b[0m"


def status(text, every=0.2):
    """The line at the bottom, written over the last one. clear() takes it away, which cli.say does before it prints."""
    now = time.monotonic()
    if not on() or now - _status["at"] < every:
        return
    text = text[:shutil.get_terminal_size().columns - 1]
    print("\r" + text.ljust(_status["width"]), end="", flush=True)
    _status.update(width=len(text), at=now)


def clear():
    if _status["width"]:
        print("\r" + " " * _status["width"] + "\r", end="", flush=True)
        _status.update(width=0, at=0.0)


class Log:
    """A log file another program writes. A file that got shorter is a new run's: read from its beginning."""
    def __init__(self, file, everything=False, from_end=False):
        self.file, self.everything, self.hidden, self.rest = file, everything, 0, b""
        self.at = os.path.getsize(file) if from_end and os.path.isfile(file) else 0

    def lines(self, last=False):
        """The whole lines written since the last call; last: also one without its end."""
        try:
            with open(self.file, "rb") as f:
                if f.seek(0, os.SEEK_END) < self.at:
                    self.at, self.rest = 0, b""
                f.seek(self.at)
                new = f.read()
        except OSError:
            return []
        self.at += len(new)
        *whole, self.rest = (self.rest + new).split(b"\n")
        if last and self.rest:
            whole, self.rest = [*whole, self.rest], b""
        return [line.decode("utf-8", "replace").rstrip() for line in whole]

    def show(self, say, last=False):
        for line in self.lines(last):
            if DETAIL.match(line) and not self.everything:
                self.hidden += 1
            else:
                say(painted(line))

    def left_out(self, say):
        if self.hidden:
            say(colour(f"({self.hidden} lines about single shaders not shown: --log all, or {self.file})", "dim"))


def painted(line):
    if BAD.search(line):
        return colour(line, "red")
    if ODD.search(line):
        return colour(line, "yellow")
    return TAG.sub(lambda m: colour(m[1], "cyan"), line)