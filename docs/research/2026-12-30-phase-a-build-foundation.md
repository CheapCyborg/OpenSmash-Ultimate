# Phase A: the build foundation, as built and measured

2026-12-30. Question: can one command replace the three engine builds, with a game library kept apart and identified, and what does
it cost and give?

**Answer: yes on Windows, and on Linux as far as it can be tried without the game. macOS is untried.** The old builds are still there
for packaging and go in phase B4.

PC: Ryzen 7 7800X3D (16 threads), RTX 4090, 32 GB, Windows 11. Linux: Ubuntu 24.04 in a container on the same PC. Compiler: LLVM 23.1.3 from
`toolchain.toml`. Sources: `60975c4b` with phase A's changes, not committed.

## Measured

| | Windows | Linux |
|---|---|---|
| Engine from nothing | 7.3 s (110 sources; two runs, 7.1 and 7.4) | 6.7 s (117 sources; one run) |
| Nothing changed | 0.43 s | 0.5 s |
| One source changed | 0.72 s | 0.7 s |
| The widest header changed (`host.h`) | 6.3 s | — |
| `dev build --release`, from nothing | 9.2 s | built, not timed |
| `dev game`, from an extracted dump, nothing cached | 1.4 min; 910 objects, 967 MB, 98 modules | not tried |
| New game id, same generated code | 12 s, nothing compiled | — |
| Start to first frame | 2.5 s (3 runs) | — |

A CPU match of 10 s (Mario and Fox, Vulkan, hidden window; one run, 600 frames): frame times p50 16.67, p95 16.91, p99 17.34 ms; none late, no
stutter, no wait for a shader, 2 pipelines compiled in play, 3,780 MB committed. The run takes 40 s in all.

What the engine does with a library: same id, runs; side file with another id, refused; library with another id, refused; interface 2,
refused; no side file, runs; `SSBU_GAME_ID_CHECK=0`, runs. On Linux, with the made-up game: match, mismatch and missing library behave the same.

## Tests

Compared with a clean export of `60975c4b`, the same files with the same Python.

- **Python:** 308 files. Failures caused by phase A, all fixed: four files that expected the old interface number, table or source text, and one new
  log line that had to be classed as free of player names. Failures that were there before: four files whose stand-in lacked a function
  the ranked proof of concept added (fixed), one that did not find its own process inside a virtual environment (fixed).
- **C#:** `tests/core` 1,694 checks, `launcher_settings` 1,146, `launcher_yuzu_ui` 55, `launcher_localization` 47, `desktop-native`: all pass. `tests/desktop` 4,773, in
  13 minutes: all pass (run before the last one-line change to `OpenSmash.Core/BetaClean.cs`; `tests/core` was run after it).
- **Final run through `dev test`:** 308 Python files, 274 passed (2,768 tests), 34 skip themselves on this PC (made for macOS or Linux, or
  asking for a package or a program it does not have), none failed; about 2 to 3 minutes.
- **The CI job's steps by hand on Linux:** set-up, doctor, release build, 45 tests with `--strict`: pass.

## What was learned

- **An id must not come from Python's syntax tree.** It differs between Python 3.12 and 3.14, so two PCs with the same sources disagreed. The id is
  now made from the text without comments, docstrings and blank lines.
- **A PC has several Pythons.** `dev` started from one shell found 3.14 and from another the Microsoft Store's 3.12, and the second ignored the
  project's environment, because its receipt named the Python that made it. It now depends on the package list alone.
- **Ninja's `-t clean` fails silently** when flags come after the targets. The first clean-build number was therefore wrong and was thrown away.
- **The case of a drive letter is part of a path** to Ninja: `g:\` and `G:\` rebuilt everything. Paths go through `realpath`.
- **LLVM's archive needs a 1 GB zstd window,** which the usual reader refuses.
- **A benchmark on an empty save measures the unlock screens.** The owner saw it. New profiles now start from a completed save.
- **`subprocess.run(timeout=…)` ends the program, not what it started,** and a runner that reports only at its end loses ten minutes of results when it
  is stopped. `dev test` ends the whole tree and writes its report as results come.
- **A test must ask for the workspace's compiler.** `dev` first gave its compiler to every test, and six files that set up made-up compilers of their
  own failed. Now only a test that declares `NEEDS = ("cc",)` gets it.
- **One value tied the engine to the dump** (the kinds' room). In the library's table it lets CI build the real engine with no game files.

## Different from the plan

- The three old builds are not deleted: installers, updater and packages call them, and the Linux and macOS flags are read from them (B4).
- `asan` and `werror` go to B3, `dev impact` to B2, `dev package` to G.
- The game's own objects are not built by Ninja: the ladder that retries a file needs decisions Ninja does not make.

## Not verified

- macOS: nothing was run. Its commands were compared with the old build's: the same 115 sources, the same flags, except two generated files that now
  get the stricter warnings.
- `foundation.yml` on GitHub; F5 debugging; `--accept-microsoft-licence`; fetching the .NET SDK; Linux with the real game and a real window.
- Whether two compilers' game libraries stay in step online.
- The benchmarks' spread: the match was run once, so `compare` can only use its fixed limits until there are more runs.
