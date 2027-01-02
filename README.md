<div align="center">

<img src="docs/assets/logo.png" alt="OpenSmash" width="140">

# OpenSmash Next

**Super Smash Bros. Ultimate as a native PC program. Recompiled, not emulated.**

[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-red)](LICENSE)
![Status: in development](https://img.shields.io/badge/status-in%20development-black)
![Windows, Linux, macOS](https://img.shields.io/badge/Windows%20%C2%B7%20Linux%20%C2%B7%20macOS-555)
[![Discord](https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white)](https://discord.gg/pkgyYGf3YB)

[What it is](#what-it-is) · [Progress](#progress) · [Features](#what-the-game-can-do) · [Requirements](#requirements) · [Build it](#build-it) · [Commands](#commands) · [Guides](#guides) · [Changelog](CHANGELOG.md) · [Contributing](#contributing) · [Credits](#credits)

</div>

> [!IMPORTANT]
> **This repository does not contain the game.** It holds no game files, keys, firmware or saves, and never will. You need your own copy of the game, version
> 13.0.5, dumped from your own Switch.

> [!NOTE]
> **Just want to play?** This branch has no release yet. Get the current version from
> **[OpenSmash-Ultimate](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/releases)**.

## What it is

The game's ARM64 code is translated into C once, ahead of time, and compiled for the PC. An engine written for this project stands in for the Nintendo Switch:
graphics, sound, controllers, saves and online play.

| 1. Your dump | 2. Translate | 3. Compile | 4. Play |
|:---|:---|:---|:---|
| Your own copy of the game, read on your PC | The recompiler turns its ARM64 code into C | A normal C compiler makes a PC library of it | The engine loads that library and runs it |

Every step happens on your own PC, and what it makes stays there. More: [how it works](docs/dev/how-it-works.md).

OpenSmash Next (a working name) continues [OpenSmash-Ultimate](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate), which joined WindowSmash and ssbu-recomp.
It keeps that project's features and history, takes in its new versions, and moves everything to a new foundation, one phase at a time.

## Why rebuild it

OpenSmash-Ultimate works, and it grew fast. That left it hard to change safely: several build scripts that did the same job, features wired into the core of the
engine, more than 600 switches that no list has, and three launchers.

The new foundation is there so that **a change is quick to build, easy to test, and does not break something far away.**

## Goals

- **One of everything:** one build command, one launcher, one table of settings, one renderer on Windows and Linux (Vulkan).
- **Features that plug in:** each in a folder of its own, removable without touching the engine.
- **Tests that play the game:** a short file for each and one command. Fight tests are in the fight three seconds after the start, menu tests skip nothing, and what has no test is listed ([how](docs/dev/played-tests.md)).
- **Smooth play:** no stutter from shaders, and every speed claim measured.
- **Online play that stays in step,** match after match, without restarting.
- **Updates without a new install:** people who already have OpenSmash keep their game, saves, settings and mods.
- **Long term, great mod support:** Switch mods that just work, and native mods with a kit for their authors ([proposal](docs/research/2026-12-31-mod-support.md), not decided).

## Progress

| | Phase | What it brings |
|:---:|:---|:---|
| ✅ | **A. Build** | One `dev` command. A clean engine build takes about 7 seconds on the reference PC |
| ✅ | **A2. Shaders** | Prepared once, kept, and checked with the driver; no draw left out in the test matches |
| ✅ | **B1. Engine source** | One folder per part of the engine, with rules for who may use what |
| ✅ | **C1. Start and stop** | One way in and one way out, so nothing is lost when the game closes |
| ✅ | **C2. Events** | The engine says what happened and features listen, so a feature can be added without touching the core |
| ✅ | **C3. Settings** | Every engine switch is in one table, and one `settings.ini` replaces a dozen files. Old settings are taken over by themselves |
| ✅ | **C4. Logs** | One way to write to the log, and crash reports that end with its last lines |
| 🧪 | **C5. Every match ends clean** | 20 matches in one run, rollback on or off, without a leak that grows. The rollback code itself is next |
| ⬜ | **B2 to B5** | The recompiler and tools sorted, faster tests, the older code removed |
| ⬜ | **D, E, F** | Features as plug-ins, one contract between launcher and engine, the largest files split |
| ⬜ | **G. Product** | Installer, updates, and the move of existing installs |
| ⬜ | **H, I** | Vulkan as the only renderer on Windows and Linux; online play without the launcher open |

What was measured, on which PC, and what is **not** verified yet: [status](docs/STATUS.md). The whole plan: [architecture](docs/architecture/target-architecture.md).
Why each decision was made: [decision records](docs/adr/).

## What the game can do

| Area | What you get |
|:---|:---|
| **The game** | Menus, every mode, DLC fighters and stages, movies and music |
| **Online** | Rollback netplay, rooms and arenas, Quickplay, room codes and LAN, Discord sign-in and Join |
| **Mods** | ARCropolis mods, Skyline plugins and movesets, a mod manager, native mods on Windows |
| **Graphics** | Vulkan (Direct3D 11 can still be chosen), Metal on macOS |
| **Controls** | Controllers with dead zones, GameCube adapters, keyboard |
| **Languages** | Launcher and menu in English, Simplified Chinese, Japanese, Korean, Spanish, French and German |

These come from OpenSmash-Ultimate; not each was tried again on this branch. Windows is the main system; Linux and macOS are experimental.

## Requirements

| | |
|:---|:---|
| **Game** | *Super Smash Bros. Ultimate* 13.0.5 and your console's keys, dumped from your own Switch. Firmware is optional |
| **System** | 64-bit Windows 10 or 11. Linux and macOS are experimental: [Linux](docs/player/linux.md), [macOS](docs/player/macos.md) |
| **Processor** | AVX2 recommended; SSE4.2 works and is slower |
| **Memory** | 16 GB is comfortable |

These are the current releases' numbers. How much disk space a build of this branch takes has not been measured.

## Build it

You need Git, Python 3.12 or newer, and on Windows Visual Studio or its Build Tools (with C++). Then, in PowerShell:

```powershell
git clone -b feat/opensmash-next https://github.com/CheapCyborg/OpenSmash-Ultimate.git OpenSmash-Next
cd OpenSmash-Next
.\dev setup                        # gets the pinned tools, about 0.6 GB
.\dev game --from <dump folder>    # makes the game library from your own dump, once
.\dev run                          # builds what changed and starts the game
```

- **On Linux, macOS and in Git Bash** it is `./dev`. Linux needs [a few packages](docs/dev/building.md#start) first.
- **You already play OpenSmash-Ultimate?** Its `dump` folder is the one to name: `.\dev game --from "C:\...\OpenSmash\dump"`. It is only read.
- **No dump?** `.\dev game --made-up` makes a stand-in that is enough to build and test the engine.
- **Something missing?** `.\dev doctor` says what, and the command that gets it.

Everything it makes stays in `work/`. It never touches a player's install, and a development build never talks to the official servers.

## Commands

One command does everything. `.\dev <command> --help` has the rest.

**Every day**

| To | Run |
|:---|:---|
| Build the engine, in seconds | `.\dev build` |
| Build and start the game | `.\dev run` |
| The same with another save | `.\dev run --profile two` |
| Follow the game's log in a second terminal | `.\dev log` |
| Build and open the launcher, as a player sees it (Windows) | `.\dev app` |
| Start again from clean | `.\dev clean engine` (or `game`, `runs`, `tools`) |

**Straight into a fight,** without title, menus or select screens (Windows, for a quick look at a change):

```powershell
$env:SSBU_SHORTCUT = "fight"
$env:SSBU_DEBUG_MATCH = "stage=battle_field,p1=mario,p1=human,p2=donkey,p2=cpu"
.\dev run
```

They stay set until that terminal is closed. Every setting of the match: [test runs](docs/dev/test-runs.md).

**Before a pull request**

| To | Run |
|:---|:---|
| Run the tests. No game files needed | `.\dev test`, or one file: `.\dev test tests/test_played.py` |
| Let the game play its own tests | `.\dev play-test fights`, `menus` or `whole` |
| See what no played test covers yet: a good place to start | `.\dev play-test --gaps` |
| Measure a match, and compare it with the last accepted numbers | `.\dev bench match`, then `.\dev bench compare` |

**Adding to the engine**

| To | Do |
|:---|:---|
| Add a source file | Put it in its folder under `engine/`. There is no list to edit |
| Add a setting | A row in `engine/include/engine/settings.inc`, then `python tools/repo/settings.py --write` |
| Write to the log | `LOG_I(tag, "...")`, from `engine/log.h` |
| Add a played test | A short file in `tests/play/` ([how](docs/dev/played-tests.md)) |

**Keys in the game:** <kbd>Esc</kbd> settings · <kbd>F1</kbd> frame rate · <kbd>F2</kbd> details · <kbd>F3</kbd> screenshot · <kbd>F11</kbd> full screen.
Controls: [playing](docs/player/playing.md).

## Guides

| For players | For developers |
|:---|:---|
| [Installing](docs/player/installing.md) | [Building and running](docs/dev/building.md) |
| [Playing: controls, window, saves](docs/player/playing.md) | [How it works](docs/dev/how-it-works.md) |
| [Multiplayer](docs/player/multiplayer.md) | [Test runs](docs/dev/test-runs.md) |
| [DLC and unlocks](docs/player/dlc-and-unlocks.md) | [Played tests](docs/dev/played-tests.md) |
| [The 13.0.5 update](docs/player/game-version.md) | [Mods and Skyline plugins](docs/dev/skyline-plugins.md) |
| [Linux](docs/player/linux.md) · [macOS](docs/player/macos.md) | [The launcher](docs/dev/launcher.md) · [Translations](docs/dev/translations.md) |
| [If something goes wrong](docs/player/troubleshooting.md) | [Architecture](docs/architecture/target-architecture.md) |

The players' guides describe OpenSmash-Ultimate's releases.

## Getting help

Questions and other players: [Discord](https://discord.gg/pkgyYGf3YB). A problem with a release: [OpenSmash-Ultimate's
issues](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues), with its `play.log`. A security problem: privately, as [SECURITY.md](SECURITY.md) explains.

> [!WARNING]
> Never post game files, keys, saves or generated game code. Read logs before posting them: they can hold folder names, player names and internet addresses. A crash
> report's `.dmp` file holds part of the game's memory; share it only privately, with someone who asked for it.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) has three rules, for every change: **nothing derived from the game in the repository, clean sources only, every claim measured.**

Much of this project is written with AI coding assistants, directed and checked by its maintainers. They work by the same rules, and [AGENTS.md](AGENTS.md) is their
guide. Say in your pull request what you checked yourself.

The commands to run before you open one are [above](#commands).

## Credits

OpenSmash Next stands on other people's work. What was taken from whom, with each licence, is in **[NOTICE.md](NOTICE.md)**.

**The projects this one continues**

- [**OpenSmash-Ultimate**](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate) and [everyone who contributed to it](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/graphs/contributors): nearly all of what runs here.
- **WindowSmash** by SNO2207, and [**ssbu-recomp**](https://github.com/Denkishi/ssbu-recomp) by Denkishi: the two projects it was made from.

**Code and ideas in the engine**

| Project | What it gave |
|:---|:---|
| [osu-dragoon](https://github.com/AlephZeroChill/osu-dragoon) by AlephZeroChill | The store marks that rollback uses to know what changed |
| mkw-neo by seedds, through [mkw-recomp](https://github.com/adriadam10/mkw-recomp) | Switch 2 controllers over Bluetooth |
| [HayBox](https://github.com/JonnyHaystack/HayBox) by JonnyHaystack | Leverless keyboard controls |
| OpenSmash Mod Manager by TRLLZR | Ideas for the mod manager |
| yuzu, suyu, Eden and Ryujinx | Public knowledge of the console, the yuzu rooms' format, open fonts, and data named in the notices |
| Slippi and [GGPO](https://github.com/pond3r/ggpo) | The public design of rollback play |

**Libraries and tools:** [SDL](https://www.libsdl.org/), [LLVM](https://llvm.org/), [Ninja](https://ninja-build.org/), [Avalonia](https://avaloniaui.net/),
libvpx, Opus, ENet, Zstandard, HDE64, glslang, SPIRV-Tools and the Vulkan headers, vkd3d and DXVK.

**Recompilations we learned from** while planning the new foundation: [mkw-recomp](https://github.com/adriadam10/mkw-recomp),
[TotK Recomp](https://github.com/valentderah/totk-pc-recomp), [LAS Recomp](https://github.com/peiikai/LASRecomp), [Kalamar](https://github.com/CyriacFR/Kalamar),
[Recompia](https://github.com/Dittobyte/Recompia), [Longshot](https://github.com/Recomper/Longshot) and [Savage Wind](https://github.com/Revivedx/SavageWindRecomp).

And the Smash modding community, whose research and tools (ARCropolis and Skyline among them) made mods for this game possible.

Is your work used here and not named, or named wrongly? Tell us on [Discord](https://discord.gg/pkgyYGf3YB) and it will be put right.

## License

Free software under the GNU General Public License, version 3 or any later version (**GPL-3.0-or-later**): [LICENSE](LICENSE). Third-party parts keep their own
licenses: [NOTICE.md](NOTICE.md). [`ssbu-recomp/`](ssbu-recomp/) keeps its history, so that `git log` still shows who wrote what.

The license covers this project's own source. It gives no rights to Super Smash Bros. Ultimate, its files, or anything built from them.

## Legal

This is an independent project. It is not affiliated with, endorsed by or sponsored by Nintendo or any other owner of the game or its characters. *Super Smash
Bros. Ultimate*, *Nintendo Switch* and related names are trademarks of their owners and are used only to say what the program works with.
