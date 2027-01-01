"""Writes build.ninja: one rule for a compile and one for a link, each edge with its whole command.

Ninja compares commands, so a changed flag compiles what it changes and nothing else, and it keeps the headers each
compile really read (the compiler's own list), so a changed header compiles its users and nothing else."""
import json
import os
import subprocess
import sys

from . import toolchain, workspace


def path(p):
    return p.replace("$", "$$").replace(":", "$:").replace(" ", "$ ")


def words(args):
    args = [str(a) for a in args]
    if os.name == "nt":
        return subprocess.list2cmdline(args).replace("$", "$$")
    import shlex
    return shlex.join(args).replace("$", "$$")


class File:
    def __init__(self, out, msvc):
        self.out, self.msvc, self.commands = out, msvc, []
        self.lines = ["# Written by tools/build: do not edit.", "ninja_required_version = 1.10", f"builddir = {path(out)}"]
        if msvc:
            self.lines += ["msvc_deps_prefix = Note: including file:"]
        self.lines += ["", "rule compile", "  command = $cmd", "  description = compile $name",
                       *(["  deps = msvc"] if msvc else ["  deps = gcc", "  depfile = $out.d"]),
                       "", "rule link", "  command = $cmd", "  description = link $name", "  rspfile = $rsp", "  rspfile_content = $in_newline", ""]

    def compile(self, src, obj, command, name, order=()):
        """order: files that must be there first (a generated header), but whose change alone compiles nothing: the
        dependency list then says who reads them."""
        command = [str(c) for c in command]
        self.commands.append({"directory": self.out, "file": src, "output": obj, "arguments": command})
        extra = ["/showIncludes"] if self.msvc else ["-MD", "-MF", obj + ".d"]
        self.lines += [f"build {path(obj)}: compile {path(src)}" + (" || " + " ".join(map(path, order)) if order else ""),
                       f"  cmd = {words([command[0], *extra, *command[1:]])}", f"  name = {name}"]

    def link(self, out, inputs, command, libraries=()):
        """command: with '@' + out + '.rsp' for the inputs. libraries: files it reads that are named in the command."""
        self.lines += [f"build {path(out)}: link {' '.join(map(path, inputs))}" + (" | " + " ".join(map(path, libraries)) if libraries else ""),
                       f"  cmd = {words(command)}", f"  name = {os.path.basename(out)}", f"  rsp = {path(out)}.rsp"]

    def write(self):
        workspace.write_if_changed(os.path.join(self.out, "build.ninja"), "\n".join(self.lines) + "\n")
        workspace.write_if_changed(os.path.join(self.out, "compile_commands.json"), json.dumps(self.commands, indent=1) + "\n")


def run(out, jobs=None, targets=(), quiet=False):
    """Ninja on out/build.ninja: its exit code. quiet: it speaks only of a failure.
    On GitHub (CI) it goes on past a failure, so that one run shows every source that does not compile: a Mac can be a day's wait."""
    every = ["-k", "0"] if os.environ.get("CI") and not targets else []
    command = [toolchain.ninja(), "-C", out, *every, *(["--quiet"] if quiet else []), *(["-j", str(jobs)] if jobs else []), *targets]
    if quiet:
        r = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.stdout.write(r.stdout + r.stderr)
        return r.returncode
    sys.stdout.flush()
    return subprocess.run(command, stdin=subprocess.DEVNULL).returncode
