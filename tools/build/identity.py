"""The game library's identity: 16 hex digits that say what its code was made to fit.

A library works with an engine only when both were made with the same recompiler, for the same set of runtime functions,
against the same interface headers, for the same instruction set. The id is a digest of those, and of nothing else:
not the compiler's version (another clang makes other code that fits as well; work/game/build/clang.txt records it), not
the player's mods, not a path.

It is written into the library and beside it (ssbu_game.id), and compiled into the engine. The engine compares the small
file first, so a stale library is refused before a gigabyte is mapped (engine/core/host.c game_open)."""
import ast
import functools
import hashlib
import io
import os
import tokenize

from . import workspace

FILE = "ssbu_game.id"
# what the generated C and the library's side of the interface include, by way of these: tools/objcache.py header_files
INTERFACE = ("recomp.h", "module.h", "hookable.h", "game_dll.h")


def code(name, data):
    """A generator source as the text that does something: no comment, docstring, blank line or space at a line's end, and none of
    the functions that only drive a build (modcache.DRIVER_ONLY). Text, not tools/modcache.py's syntax tree: a tree's dump
    differs between Python versions, and the engine and the library may be built with two."""
    import modcache
    text = data.decode("utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            row, column = token.start
            lines[row - 1] = lines[row - 1][:column]
    drop, tree = set(modcache.DRIVER_ONLY.get(name, ())), ast.parse(text)
    gone = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in drop]
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str) \
                and body[0].lineno > getattr(node, "lineno", 0):   # (not one on the def's own line)
            gone.append(body[0])
    for node in gone:
        for row in range(node.lineno, node.end_lineno + 1):
            lines[row - 1] = ""
    return "\n".join(line.rstrip() for line in lines if line.strip())


@functools.lru_cache(maxsize=None)
def of(isa):
    import lift
    import marks
    import modcache
    import objcache
    import recomp
    import source_inventory
    by_address, by_name = recomp.runtime_wraps()
    h = hashlib.sha256(b"game library id 1\0")
    h.update(isa.encode() + b"\0")
    h.update(repr([sorted(recomp.hle_names()), sorted(by_address.items()), list(by_name.items()), sorted(recomp.hook_list(recomp.HOOKS).items()),
                   bool(marks.on()), bool(lift.REGCACHE), bool(lift.VCACHE), bool(lift.ICACHE)]).encode() + b"\0")
    for name in modcache.GENERATOR:
        with open(os.path.join(workspace.ROOT, "tools", name), "rb") as f:
            h.update(name.encode() + b"\0" + code(name, f.read()).encode() + b"\0")
    for file in sorted(objcache.header_files(source_inventory.INTERFACE, *INTERFACE), key=os.path.basename):
        with open(file, "rb") as f:
            h.update(os.path.basename(file).encode() + b"\0" + f.read().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()[:16]


def record(library, game_id):
    """The side file of the library just linked."""
    workspace.write_if_changed(os.path.join(os.path.dirname(os.path.abspath(library)), FILE), game_id + "\n")


def recorded(folder):
    """The id of the library in `folder`, or None."""
    try:
        with open(os.path.join(folder, FILE), encoding="ascii", errors="replace") as f:
            return f.read().strip() or None
    except OSError:
        return None
