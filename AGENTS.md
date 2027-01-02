# Guide for AI-assisted work in this repository

For any coding assistant, and useful to people too. Keep it short: it points to the documents that hold the detail.

## What this is

**OpenSmash Next** (working name), an independent successor to OpenSmash-Ultimate: a static recompilation of *Super Smash Bros.
Ultimate* for PCs, being moved to a new foundation phase by phase. It keeps no compatibility with upstream or with old installs;
an update is to convert those (ADR 0018).

## Read first, in this order

1. [`docs/STATUS.md`](docs/STATUS.md): the phase, what is verified, what is waiting for approval, the next action.
2. The part of [`docs/architecture/target-architecture.md`](docs/architecture/target-architecture.md) you will touch, and its
   decision record in [`docs/adr/`](docs/adr/).
3. [`docs/dev/building.md`](docs/dev/building.md): the `dev` command.
4. `git status` and `git log -5`: what is uncommitted and what came last.

Do not read the whole repository or every document.

## Rules

- **The three rules of [`CONTRIBUTING.md`](CONTRIBUTING.md) hold:** nothing derived from the game in the repository; clean sources
  only; every claim is measured. "Works" means it was run, and the report says how.
- **Do only the phase that was approved.** `docs/STATUS.md` says which. Ranked play is not being worked on.
- **Never touch the official servers from a development build:** not the lobbies, not the ranked ladder, not the accounts service.
- **Never write to a player's real install.** `dev run` has data of its own.
- **Stop only the programs you started.**
- **A move and a change of logic are never in the same commit.**
- **Organise by responsibility and by who may use what,** not by length. 1,500 lines is a question to ask, not a limit.
- **No README in every folder.** Say it once, in `docs/architecture/`, `docs/dev/` or an ADR.
- **Direct3D 11 is being replaced:** fix crashes and wrong pictures in it, build new things for Vulkan.
- **Commit and push only when asked.** A visual feature never changes the fight (ADR 0001).

## Where things are

Today's layout; the target is in section 6 of the architecture.

| Path | What |
|---|---|
| `dev`, `tools/dev/cli.py`, `tools/build/` | The build: workspace, pinned tools, Ninja, game id, runs, tests, benchmarks |
| `toolchain.toml` | Every outside tool, with its checksum |
| `work/` | Everything generated. Not in git |
| `engine/` | The engine (C), one folder per subsystem. Includes are written from here (`"core/host.h"`); `tools/repo/includes.py` says which folder may use which. Only `game/` knows its features: they listen to `core/events.h` |
| `tools/*.py` | The recompiler, setup, mods. `tools/recomp.py` makes the game's code |
| `OpenSmash.Avalonia/`, `OpenSmash.Core/` | The desktop app, and its logic without a window |
| `docs/` | `player/` guides, `dev/` how it is built and works, `architecture/`, `adr/`, `research/`, `reference/` |
| `OpenSmash.Launcher/`, `ssbu-recomp/` | Older. Not removed before phase B4: files of both are still compiled |

## Commands

| To | Run |
|---|---|
| Get the tools, see what is missing | `dev setup`, `dev doctor` |
| Build and run | `dev build`, `dev run`; in the desktop app: `dev app` |
| Test what you changed | `dev test tests/<file>`; everything: `dev test`; the last run's results again: `dev test --last` |
| Test it in the game itself | `dev play-test fights` or `menus` ([which, and how to add one](docs/dev/played-tests.md)); `--gaps`: what has no test |
| Add a switch to the engine | A row in `engine/include/engine/settings.inc`, then `python tools/repo/settings.py --write` |
| Say something in the log | `LOG_I(tag, "...")` (`engine/include/engine/log.h`); a new tag: a row in `log_tags.inc` |
| Compare performance | `dev bench match`, `dev bench compare` |

## Before you finish

1. Run the tests that cover what you changed, and say which ran and which did not.
2. A change to rendering, rollback, the CPU layer or the recompiler states its benchmark comparison.
3. Update `docs/STATUS.md`. It describes the present; do not append a log.
   A bug fixed, however small, a feature, or other behaviour gets its entry in [`CHANGELOG.md`](CHANGELOG.md), under Unreleased, in the same commit.
4. A decision that changes the architecture gets a record in `docs/adr/`, `proposed` until the owner accepts it.
5. A finding that cost real effort, a failed approach included, goes in `docs/research/`.
6. Say what you did not verify.
