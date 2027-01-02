# Building and running, for developers

For players' installs see [the setup guides](../player/installing.md). This page is about the `dev` command (since phase A, 2026-12-30).
In PowerShell it is `.\dev`, in the old Command Prompt `dev`, in Git Bash, on Linux and on macOS `./dev`.

## Start

You need Git and Python 3.12 or newer. On Linux also (Ubuntu 24.04): `python3-venv bison flex libsdl2-dev libstdc++-14-dev fontconfig fonts-dejavu-core`
and `python3-pil`. On macOS: Apple's Command Line Tools.

```
dev setup                      the pinned compiler, Ninja, SDL and Python packages, into work/toolchain (about 0.6 GB on Windows)
dev doctor                     what is there, what is missing, and the command that gets it
dev game --from <dump folder>  the game library, from a dump/ folder set up before; it is only read
dev run                        builds what changed and starts the game, on data of its own
```

`dev setup` installs nothing on the system and changes no PATH. On Windows, Microsoft's C runtime and SDK come from Visual Studio
(or its Build Tools). Without it, `dev setup` stops and says so; `--accept-microsoft-licence` downloads them, if you accept
Microsoft's licence.

No game files? `dev game --made-up` makes a stand-in game library that the build's own tests use. The engine builds without any.

## Every day

| To | Run |
|---|---|
| Build the engine | `dev build` (`--release`: without debug information) |
| Build the desktop app | `dev build app` |
| Try it as a player does (Windows): the app, the shaders' preparation, Play | `dev app` |
| Run, with a save of its own per profile | `dev run --profile two`; `-- <arguments>` go to the game |
| See the game's log as it runs | `dev run` shows it; `--log all` or `off`, `--console`; `dev log` in a second terminal ([below](#what-you-see-while-it-runs)) |
| Test | `dev test`, or `dev test tests/test_rb_net.py`; `--strict` makes a skip a failure. Every run keeps what each file did in `work/reports/tests/` (the last 20); `dev test --last` tells the last one again and runs nothing |
| Test in the game itself | `dev play-test` ([played tests](played-tests.md)) |
| Measure | `dev bench build`, `startup` or `match`, then `dev bench compare`; `accept` makes the last reports the baseline |
| Remove generated files | `dev clean engine`, `game`, `runs`, `tools`, `made-up` or `install` |
| Debug (Windows, VS Code) | F5: builds, then starts the engine under the debugger |

Everything generated is in `work/`, or in the folder `OSN_WORK` names. A second checkout needs its own.

## What you see while it runs

- **`dev run`** shows the game's log in the terminal, with errors in colour. The lines about single shaders, hundreds in a match, are left out and counted at
  the end: `--log all` shows them, `--log off` shows nothing. The file, `work/run/<profile>/log.txt`, always has everything.
- **`dev run --console`** (Windows) puts the log in a window of its own, which stays until Enter. Ctrl+C there ends the game, as it does in `dev run`.
- **`dev log`** (`--profile two`, `--all`) follows the log of a game already running, and of the next ones, until Ctrl+C. It does not end the game.
- **`dev app`** shows the game's log once Play is pressed.
- **`dev test`** says what is running and for how long, and each file as it passes; one file alone is shown test by test. **`dev bench`** says which step it is at.

Only in a terminal: into a file or a pipe, `dev` says what it always said, without colours, and `dev run` shows the log only with `--log`. Git Bash's own window
counts as a pipe. `NO_COLOR=1` turns the colours off.

## What happens when

- **A source or header changes:** `dev build` compiles what the compiler itself said reads it.
- **A new source is added:** it is built because of where it is. No list to edit. A folder named for a system
  (`windows/`, `linux/`, `macos/`, `posix/`, `win32/`, `d3d11/`, `metal/`, `x86_64/`) is only for the systems
  `tools/source_inventory.py` gives it (run it to print the list).
- **An engine file includes another:** by its path from `engine/` (`#include "core/host.h"`), and only from a folder below its own.
  `python tools/repo/includes.py` checks it, and the tests run it. What already went the wrong way is in
  `tools/repo/include_breaks.txt`, in batches; that list may only get shorter.
- **The engine should end the program:** `rt_exit(code, reason)` (`core/exit.h`), and nothing else. What must be saved or given back then is a stage's stop, in the list
  in `engine/core/host.c`. `python tools/repo/exits.py` checks it, and the tests run it; `tools/repo/exits.txt` has the exceptions.
- **The engine needs a new switch:** a row in `engine/include/engine/settings.inc`, then `setting(SSBU_X)`, `setting_on` or `setting_number`
  (`include/engine/setting.h`) where it is read; `getenv` fails the check. `python tools/repo/settings.py` checks, `--write` makes the reference page again, and
  `--convert` turns the `getenv` calls that a merge from upstream brings into the new form.
- **The engine should say something:** `LOG_I(rb, "%d frames", n)` (`include/engine/log.h`) writes `[rb] 7 frames`, whole, to the log. `LOG_E` and `LOG_W` are for what
  failed and what is odd, `LOG_D` and `LOG_T` are not written unless asked for. A tag is a row in `include/engine/log_tags.inc`; a line that can name another player gets a tag
  that is in `Closed` in `OpenSmash.Core/BetaClean.cs`, which is what keeps names out of a pre-release's reports. `printf` fails the check, `python tools/repo/log.py`, run by
  the tests; `--convert` turns the prints that a merge from upstream brings into the new form.
- **More or less in the log:** `SSBU_LOG_LEVELS="warn"`, or by tag: `"rb=debug, net=warn"`.
- **Is it still the same fight?** `python tools/dev/fight_hash_diff.py` on two `SSBU_FIGHT_HASH` files. Not their checksums: a run can end a frame later.
- **"the game library was made for other sources":** you changed what the game's code is made of: the recompiler, or `recomp.h`,
  `module.h`, `hookable.h`, `game_dll.h`, or added or removed a function the engine replaces. Run `dev game`; only what really changed
  is compiled. `SSBU_GAME_ID_CHECK=0` loads the old one at your own risk.
- **A tool's version changes:** edit `toolchain.toml` (version, address, checksum) and run `dev setup`.

## Rules a development run keeps

Its own save and settings (`work/run/<profile>/`), Discord off, and no server but this PC: a setting that names another one is refused.
A new profile starts from a completed save, so that it begins in the game and not in its unlock screens.

`dev app` opens the desktop app on `work/install`, a test install with a save, settings and shaders of its own, brought up to date with the
checkout each time. Online play is off, and the official lobby, sign-in, updates, reports and downloads lead nowhere; SSBU Arena is not
looked for. Pages opened in the browser or under Browse mods do load. Close any other OpenSmash launcher first: only one opens at a time.
`dev clean install` takes it away, and the next `dev app` prepares the shaders from nothing. In PowerShell it is `.\dev app`.

## A test build for a friend

`python tools/release/make_test_build.py --name test-1` makes `work/dist/OpenSmash-Next-test-1-Windows-x64.zip`: the committed sources, `OpenSmash.exe`, and
`START HERE.txt`. Whoever gets it builds the game from their own copy, as with a release. It uploads nothing.

Its file `tools/test_build.txt` closes it: no official lobby, ranked play, sign-in, reports, updates or news, and nothing noted outside its own folder, so an OpenSmash already
on that PC opens as before. Two people play each other with **Private room** on the Play page; both need the same zip. Give a new name to each one you hand out.
Its tag on GitHub must not begin with `v`: that starts the release workflow.

## Not there yet

`dev package`; a Linux or macOS debugger set-up; sanitizer builds. Installers and packages still use the older scripts
(`tools/build_game.py`, `tools/linux/build_linux.py`, `tools/mac/build_mac.py`) until phase B4.
