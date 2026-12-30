---
status: accepted
date: 2026-12-30
---

# One command, `dev`, builds everything; Ninja runs the compilers

`dev` (Python, standard library only) replaces every build, setup and test script. For the engine it writes a Ninja file and
Ninja does the rest, on Windows, Linux and macOS. Every outside tool is pinned with its checksum in `toolchain.toml` and
fetched into the workspace. There is no CMake.

Accepted by the project's owner on 2026-12-30 with phase A.

## Why this is not obvious

CMake is what most C projects use. The hard parts of this build are not C projects: 1 GB of generated C with content keys, a
second compiler of our own, a ladder that retries one file with other flags, and running on players' PCs. The one reference
project on CMake still keeps about 45 scripts around it. Three of the others write Ninja files from Python.

## In practice

- A source is built because of the folder it is in (`tools/source_inventory.py`), not because a list or a name pattern has it.
- Which header reaches which source is what the compiler reported at the last build, never a list of ours.
- Ninja builds the **engine**. The game's own objects stay with the recompiler's driver, because of the ladder.
- The Microsoft C runtime and Windows SDK come from Visual Studio when it is there. Otherwise they are downloaded only
  after the person accepts Microsoft's licence with `--accept-microsoft-licence`. `dev` never accepts it by itself.
- Until phase B4 the older builds (`tools/recomp.py`, `build_linux.py`, `build_mac.py`) stay for packaging and the
  installers. The Linux and macOS flags are read from them, so that there is one copy.

## Considered

- **CMake:** a dependency on every player's PC and a second language, for project files nobody asked for.
- **Make:** no Windows story without MSYS2.
- **Keep three builds, share a source list:** fixes one of the differences between them.

Measured: `docs/research/2026-12-30-phase-a-build-foundation.md`.
