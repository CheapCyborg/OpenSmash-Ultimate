# Phase B1: what moving the engine's files showed

2026-12-31. 282 files moved from `runtime/` to `engine/`, in groups, with a script that also rewrote what names them. Base: `be4b0a2d`.

## Measured

| | Before | After |
|---|---|---|
| Fight hash of the benchmark match (deterministic, 259,316 bytes, SHA-256) | `F6F2C9ED57DAE230` | the same |
| Generated C, 742 files | | the same, but for `game_tables.c`, which holds the game id |
| Clean build / one header | 7.27 s / 5.91 s | 7.54 s / 6.47 s |
| First frame | 2.35 s | 2.38 s |
| Match p50 / p99, late frames | 16.66 / 16.97 ms, 0 | 16.67 / 17.23 ms, 0 |

One run each; the build's are the middle of three.

## What to know next time

- **The game id hung on the folder's name:** the recompiler's messages said `runtime/`, and so did comments in the interface headers, which are hashed whole.
- **The nesting of the exported wraps followed the folder walk.** Files are now taken in the order of their names, so a move cannot change it.
- **`upper_halves.h` is part of the game library's interface:** the library's own table file includes it. It is in `include/engine/`, but not in the id.
- **Some includes are meant to be found by the search path.** `platform/posix/include/windows.h` takes `windows_base.h` from DXVK on Linux and from us on
  macOS. Written as a path it takes the wrong one, and Windows cannot show it.
- **Tests that list a folder flat check less after a move, and still pass.** Three did (log tags, the shaders' folder reads, who writes the rollback setting); they walk the tree now.
- **A folder's name hides in patterns:** `(?:runtime|tools)/` in C# was missed by every search for `runtime/`. Only the core tests found it.
- **`ssbu-recomp` has a `runtime/` of its own,** and comments and one test meant that one.
- **Windows alone is not enough:** the Linux container took minutes and found the include above, the processor check's flags and six tests' commands.
  The commits between the platform folders and the last one therefore do not build on Linux; the last one does.
