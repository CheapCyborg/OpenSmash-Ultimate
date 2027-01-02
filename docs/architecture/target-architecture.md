# Target architecture: the new foundation

Status: **accepted** by the owner on 2026-12-30, with eight refinements that are worked into the text. **Phase A
(section 21) is implemented**; what it left out is listed there. The rest is a plan: a line that is not marked
"exists" describes the target. How phase A was built and measured:
[`../research/2026-12-30-phase-a-build-foundation.md`](../research/2026-12-30-phase-a-build-foundation.md).

Evidence is cited as `path:line`. Paths that start with a project name (`mkw/`, `totk/`, `kalamar/`, `las/`,
`sw/`, `recompia/`, `longshot/`, `brawlonline/`) are in the local clones under `G:\Projects\opensmash-references\`; the commits
inspected are listed in section 2. All other paths are in this repository as it is today.

Names used here: **engine** (the C program that runs the game: `engine/` → `ssbu.exe`), **game library**
(the recompiled game, today `ssbu_game.dll`, 1 GB), **recompiler** (the Python tools that turn the player's
dump into C and objects), **app** (the desktop launcher), **workspace** (everything generated on a PC).

---

## 1. Executive summary

The project works, and its foundation does not scale. The measurements:

| Fact today | Where |
|---|---|
| The engine is 110 C files in one flat folder; seven of them are over 3,000 lines (11,000 the largest) | `runtime/gpu_vk.c`, `hle_rb_core.c`, `gpu_d3d11.c`, `gpu_menu.c`, `hle_rb_state.c`, `net_relay.c`, `host.c` |
| Which files are built is decided by a file-name pattern, copied in four build scripts | `tools/recomp.py` ~1874, `tools/linux/build_linux.py:298`, `tools/mac/build_mac.py`, `tools/linux/wintest.py:36` |
| There are three separate build programs, one per system, and no real header tracking | the same three files |
| The engine reads 612 different settings straight from the environment; the app and tools name 258 | `getenv("SSBU_…")` across `runtime/*.c` |
| Logging is 3,153 `printf` and 1,649 `fprintf(stderr)` calls, with no levels | `runtime/*.c` |
| The engine ends itself from 73 places | `ExitProcess` / `exit(` across `runtime/*.c` |
| Linux and macOS build by imitating Windows: a `windows.h` of our own, and `_WIN32` tests in 63 files | `runtime/linux/win32.c`, `runtime/linux/include/windows.h` |
| A player's install *is* a source checkout with generated files, settings, mods and the dump mixed in | the install's folder: `OpenSmash.Core/`, `build/`, `config/`, `dump/`, `mods/` side by side |
| `tools/` holds 120 files at its top level: recompiler, installer, mods, updater, tests, all together | `tools/` |
| 129 Python tests read engine sources as text by exact path, so moving a file breaks them | `tests/*.py` |
| 13 CI workflows, 6 C# test projects, 3 launchers (Avalonia, WinForms, a Python web one), 26 root files of which 17 are start scripts | `.github/workflows/`, `tests/`, `OpenSmash.Launcher/`, `tools/weblauncher/`, the root |
| Server names, the accounts project and the update source are compiled in, in 7 and more files | `runtime/net.h:67-76`, `OpenSmash.Core/OfficialLobby.cs`, `Updates.cs:18` |

**The decisions, in one place:**

1. **One command, `dev`, replaces every build, install and test script.** It is Python, it writes a Ninja file,
   Ninja runs the compilers. No CMake.
2. **Three products with hard boundaries:** `engine/` (C), `recomp/` (Python), `app/` (C#). They meet only
   through `contracts/`: generated schemas and one documented launch interface.
3. **The engine is organised by subsystem, not by file-name prefix,** with a rule that game-specific features
   live in `engine/game/` and register themselves; no subsystem calls a feature by name.
4. **The game library is always separate from the engine** and carries an identity the engine checks. The
   one-program build goes away.
5. **One table of settings** generates the engine's accessors, the app's schema and the documentation.
6. **Everything generated lives in one workspace folder**, never in the source tree and never in the install's
   program folder. An install stops being a checkout.
7. **No service address is compiled in.** One endpoints file names every outside service; each has an interface
   and today's provider behind it.
8. **Tests mirror the source tree and declare what they need**; one runner; four CI workflows.
9. **The game is a complete program once started.** The app signs in, installs, configures and launches; it may then be
   closed. Session, online play, profiles, statistics and leaderboards belong to the engine (section 12).
10. **State has a named lifetime** (application, guest runtime, player, online session, mode, match), each with its
    own start, cleanup and reset, so modes and matches change without ending the program (section 8).
11. **Performance is measured by a command and compared with an accepted baseline** (section 14).

Decision 1 and decision 4 exist. Measured on the reference PC: clean engine build (110 sources) **7.3 s**; one source
changed **0.7 s**; the widest header changed **6.3 s**; nothing changed **0.4 s**.

---

## 2. The seven reference projects

| Project | Commit | Licence | Lineage | Build | What it does best | What to avoid from it |
|---|---|---|---|---|---|---|
| **mkw-recomp** (Mario Kart World) | 6373597e | MIT | from totk | Python → Ninja (`mkw/tools/build/build.py`) | Engine layout by subsystem; recursive source list (`:185-191`); objects mirror paths (`:530`); game id (`:198-209`); `compile_commands.json` for engine files only (`:729-740`); versioned plugin interface (`runtime/plugin/mkw_plugin.h:29,208`); tests mirror the tree, checked (`tools/tests/layout.py`); CI builds the engine with no game files | Its own features bypass its plugin interface (`core/boot/boot.c:417-424`); tests that cut functions out of source text |
| **totk-pc-recomp** (Zelda) | b0bafd03 | MIT | from LASRecomp | Python → Ninja with compiler-written dependency files (`totk/tools/build_game.py:524,572`) | Recompiler cache: output in chunks, each with a key over everything that shaped it (`recomp/gen.py:1100`); patch files that verify the original instruction; test table with declared needs → SKIP (`tests/run_all.py:34-48`); setup events without text (`installer/events.py`) | Flat engine folder; 10,537-line files |
| **Kalamar** (Splatoon 3) | 854d015d | MIT | fork of totk | as totk | The app ↔ engine contract as a versioned document (`engine/docs/launcher-interface.md`); status file replaced atomically (`engine/runtime/auto_match.c:191-211`); the app removes every variable it owns before launch (`launcher/src-tauri/src/launch.rs:43`); pinned, resumable setup (`installer/portable.rs:32-79`); signed updates with trial and rollback (`docs/releasing.md:60-110`); "the service never talks to a game" (`docs/architecture.md:86-102`); no server built in | Settings listed twice, by hand (`cfg.c` and `settings-schema.json`); its engine cannot be compiled without the game's layout |
| **LASRecomp** (Link's Awakening) | f637469b | MIT | origin of the family | Makefile | Lifecycle: `launcher → boot → run → teardown` in one process (`runtime/main.c:177-194`); reset hooks placed by the linker (`runtime/hle.h:28-44`); crash-safe build cache (`runtime/build_cache.cpp`) | Makefile without dependency files; 8,914-line renderer |
| **SavageWindRecomp** (Wind Waker HD) | 7931b278 | MIT | from LASRecomp | 1,454-line Makefile | A real command line with documented exit codes (`docs/cli.md`); JSON-lines channel to a launcher (`runtime/launcher_channel.h:1-31`); one command table for socket and console (`docs/CONTROL.md`); problem report zip | ~100 feature files flat in `runtime/`; a 1,707-line hand-written settings file |
| **Recompia** | 4abf6f41 | GPL-3.0 | separate design, C++ | CMake | The game boundary: shared code names no game (`runtime/docs/GAME_BOUNDARY.md`); features as a table of `install/remove/frame` with hooks they own (`core/pkp_feature.h:25`, `pkp_game.cpp:121-148`); one settings table generating docs and schema (`apps/settings_doc.cpp`); log with levels and tags (`log.h:57`); `diag/` folder; swappable online backends (`runtime/src/net/lobby.h:96-122`, `services/ldn_backend.h:21-35`); paired `init`/`shutdown` (`src/core/runtime.cpp:39,131`); prepare/adopt/revert of a game build | ~45 scripts that edit generated code as text; no automated tests in its build |
| **Longshot** | fa2cc03a | GPL-3.0 | fork of mkw | Python | Objects cached by content (`nx2/build.py:600`); release in content-addressed parts, only changed parts downloaded (`scripts/make_setup_parts.py`); the tag is the only version (`docs/versioning.md:6`); tests declare needs in the file | ~730 `getenv` lines; its own note that text-cut tests break on renames |

Our licence is GPL-3.0-or-later, so ideas and code from all seven are usable with attribution in `NOTICE.md`.
None of the seven has rollback netcode, a ranked mode, or a separate desktop app as large as ours: those parts
are ours to design, with the two projects below to measure them against.

### Two references for the product (2027-01-01)

The seven above say how to build it. These two say what it should be for the people who play: both are a rollback
service for a Smash game with accounts, ranked play and a launcher, which none of the seven has. The owner named
them on 2027-01-01. They are for the goals; the seven stay the references for the structure.

| Project | What it is | Seen at | Licence | What it does best for a player |
|---|---|---|---|---|
| **Brawl Online** ([site](https://brawlonline.net), `sarahkittyy/brawlonline.net`) | Rollback and servers for Project+ (a mod of Brawl) on a Dolphin of its own, on a real Wii, and on a recompiled Brawl started from the same launcher. Open since October 2026; its own report of 2026-11-12 counts over 150,000 matches and over 100 updates | commit `9930460d` (about 6,400 commits in three months) and the site, both on 2027-01-01 | Each part its own: Dolphin and the server GPL-2.0-or-later, the launcher GPL-3.0, the game's code MIT, the Wii's app GPL-3.0-or-later. `NOTICE` names none for `core/`, `harness/`, `docs/`, `tools/` and `website/` | **Everything in one place:** the launcher sets the game up and holds play, rooms, ranked, the leaderboard, replays, history, watching and profiles. **Every online game is kept** as a replay, its best moments are found for the player, and a set and its games are one row. **Ranked** is sets of best of three with a plain rating; a rank with tiers is drawn from the rating and changes nothing else. **Live games can be watched** from the players' inputs, through the server. **It tells what it measured:** a frame of input delay less, in milliseconds, and how much faster a rollback got |
| **4Glory** ([site](https://4glory.gg)) | Rollback for Smash 4 (Wii U) in a native PC program, with matchmaking, rooms and ranked. A closed alpha by invitation, Windows first | the site alone, six pages, on 2027-01-01. Its repository (`skierrz/4glory`, named in the site's footer) answers "not found"; the site says the source is to be public at launch | The site says GPL-3.0-or-later; there is no source to read | **The way in is short and checked:** a player reserves a connect code on the site before there is anything to download, and the launcher checks the player's own game files against a checksum before the first start. **Mods have ladders of their own:** every player's active mod files are compared before a game, and a modded setup is ranked apart from the plain game. **The rules are written before the doors open:** fair play, what a ban is and how to appeal, what is stored about a player, that nothing of the game is hosted, and that coding tools are used |

What both have that ours can be measured against (none of it is decided here, and ranked play is not being worked on):

- **Two games play an online match on one PC with nobody at the controls, and their states are compared, as a test.**
  Brawl Online's harness (`harness/`, 229 files; `docs/harness-protocol.md`) starts the game, holds the controllers,
  reads memory, hosts and joins a rollback match and compares the two sides. Ours did that once (2026-12-31, a private
  room between two games, 8,260 frames compared), but `dev play-test` starts one game that plays both sides
  (section 13). So every phase since reports an online match as not played.
- **Every online match is kept.** Both save it without being asked, as a file of inputs that plays back the same,
  which only a game that runs the same on two PCs can do. Ours has the game's own replays, saved by hand after a
  match; one of a rollback match was not tried here.
- **The player sees a set, a rating and a history in one place,** in the launcher and on a page of the site.
  Section 12 puts results, rating and leaderboards in the game; that work rests with ranked.
- **The public pages exist:** what to own, what is free, the rules, what is stored, who to write to. Ours are in the
  guides of `docs/player/` (what to own, and "Logs and privacy" in the multiplayer guide); there is no page of rules.

What not to take: Brawl Online runs an emulator, so its save and load of a whole machine and its Dolphin code do not
fit a recompiled game; its launcher is a fork of another project's and grew one feature at a time, which its own
redesign document says. Neither shows how it pays for its servers. Code or text may be taken from Brawl Online only
out of a part whose licence `NOTICE` names and ours allows, with attribution in `NOTICE.md`; from the parts without
one, and from 4Glory, ideas alone.

**How far this was read.** Brawl Online: `README.md`, `NOTICE`, `CONTRIBUTING.md`, the list of its 12,182 files, the
first page and the headings of 13 of its 63 design documents, and four pages of the site. Its code was not read; it is
cloned beside the seven as `brawlonline/`, without its submodules, to be read and never built or run. 4Glory: the six pages; nothing could be tried, the leaderboard and the rooms ask
for a sign-in, and the site gives no number of players or matches. What each claims of its netcode is its own claim:
nothing of either was run or measured here.

---

## 3. Adoption matrix

"Ours today" names where it is now. "Adopt" is the decision.

| Subsystem | Ours today | Strongest reference | Adopt | Makes unnecessary |
|---|---|---|---|---|
| Build system | 3 Python programs, own scheduling, digest of top-level headers | mkw / totk: Python writes Ninja | Python `dev` → Ninja, compiler-written dependencies | `recomp.py` `link()`, `build_linux.py`, `build_mac.py`, `objcache.py` for engine objects, `runtime_compile_check.py` |
| Source discovery | name pattern ×4 | mkw: recursive, by folder | By place: exists as `tools/source_inventory.py` | the four patterns, the `LEFT_OUT` tables |
| Toolchain | `cc.py` searches 5 places; `msvc_deps.py` downloads | Kalamar: pinned with SHA-256; SW/LAS: one pinned compiler on all systems | One data file of pins, `dev setup` fetches into the workspace | PATH searches, `find_python.*`, `python_path.txt` |
| Game library | optional (`--game-dll`), interface number + struct sizes (`runtime/game_dll.h:29`) | mkw: content id + side file | Always separate; id = hash of generator + CPU interface headers; checked before loading | the one-program build and its link path |
| Generated code cache | per-module stamps (`modcache.py`), object keys (`objcache.py`) | totk: per-chunk keys; LAS: atomic publish | Keep our keys, make every input explicit, publish a finished game build atomically | stale-object classes of bug |
| Game patches | `tools/hooks.txt`, wraps by address in C | totk: patch files that verify the original word | Sites in data files under `recomp/game/`, original bytes verified | hand-kept address lists |
| Engine layout | flat, prefix names | mkw (C), Recompia (game boundary) | Subsystem folders + `engine/game/` | the name-pattern rule itself |
| Features / extensions | `HLE_WRAP` scattered; features called by name from `host.c:3096` and from inside rollback (`hle_rb_core.c:1844`) | Recompia feature table; LAS linker sections; mkw plugin interface | `FEATURE()` registration, hooks owned by the feature, events from core systems | calls into features from core files |
| Settings | 612 env names, ~14 files in `config/`, `SettingCatalog.cs` | Recompia: one table → schema + docs | One table → C, JSON schema, docs | `SettingCatalog.cs`, `SettingDefaults.cs`, per-file readers |
| Lifecycle | `main` at `host.c:2958`, 73 exits | Recompia init/shutdown; LAS reset hooks | Ordered stages, one exit path, reset hooks | scattered `ExitProcess` |
| Logging / diagnostics | `printf`; `debug_*.c` | Recompia levels+tags, `diag/`; mkw flight recorder | `log.h` with levels and tags; `engine/diag/` | raw prints |
| Platform layer | Win32 imitated on Linux/macOS | mkw `platform.h` (`plat_*`) | `engine/platform/` with one header, three folders | `runtime/linux/win32.c` (in time) |
| App ↔ engine | env variables in, log text out | Kalamar interface document | Launch file in, status file out, exit codes, capability probe | text scraping of `play.log` |
| Online boundaries | names compiled in | Kalamar (service), Recompia (in-engine backends) | Endpoints file + backend interfaces | 7 copies of the lobby names |
| Setup | `build_game.py` 2,539 lines + 3 installers | Kalamar/totk: fingerprinted, resumable steps, events | Steps with keys and typed progress events | `install_*.ps1`, `install-*.sh`, `rebuild-all.ps1` |
| Updates | GitHub releases, whole tree | Kalamar signed manifest; Longshot parts | Signed manifest, content-addressed parts, behind an interface | `Updater.cs`'s rewrite of lobby files |
| Tests | 308 flat Python files, 55 C tests in `tools/dev/`, 6 C# projects | mkw mirror; totk/Longshot needs | Mirror the tree, declared needs, one runner | text-reading tests |
| CI | 13 workflows | mkw `ci.yml` | 4 workflows | 9 workflows |
| Versioning | `release_version.txt`, `source_version.txt`, `version.ini`, `build_commit.txt` | Longshot: tag only | One `VERSION` file, checked against the tag | the other three |

---

## 4. Assessment of what exists

**Genuinely good, keep (section 20 lists them):** the lifter and its register passes; our own code compiler for
cold functions (no reference has one); the compile ladder; the rollback engine's behaviour; the Vulkan and
Direct3D 11 renderers' behaviour; the NEX and relay code; the Avalonia app; the game-library loader's checks.

**Structural problems:**

1. *No boundaries.* `host.c` starts features by name (`competitive_start(); ranked_start();`, 3096-3097).
   The rollback core closes the program for the ranked mode from 7 places (`comp_close`, `hle_rb_core.c:1844`).
   A feature cannot be added without editing core files.
2. *The file name is the build system.* A file named `rank_x.c` is silently not built; a file in a subfolder is
   refused by a checker (`tools/dev/runtime_compile_check.py`).
3. *Three builds.* Each system has its own source rule, object naming and staleness rule; Linux links every
   object in the folder, stale ones included.
4. *Settings have no owner.* 612 names, each read where it is used, defaults in the code, documentation by hand,
   and the app keeps its own list.
5. *Install = checkout.* Updating means changing sources under a player's generated files; our data folder is
   shared with upstream's (`%LOCALAPPDATA%\OpenSmash`).
6. *Competing implementations:* three launchers; two mod front ends (`tools/modmanager` web UI, the app's Mods
   page); two staging conventions (`build/`, `build/run/`); the older project `ssbu-recomp/` (604 files) kept
   whole for one source file and four small tool modules.
7. *Tests police text.* 129 tests open engine sources by path; a reorganisation breaks them without any
   behaviour changing.

---

## 5. Technology stack

| Area | Choice | Why |
|---|---|---|
| Engine language | C17, Objective-C for Metal, small C++ only where a dependency demands | It is what exists and works; a rewrite to C++ buys nothing |
| Recompiler, build tool | Python 3.12+, standard library only for `dev` itself | Already the language of the recompiler; players already get a Python |
| Build executor | **Ninja** | Section 9 |
| Compiler | **Clang, one pinned version on all three systems** (clang-cl mode with the Windows SDK on Windows) | One compiler means one set of generated-code behaviour to validate, which rollback determinism depends on |
| App | C# / .NET, Avalonia | Exists, cross-platform, 32,000 lines of working UI |
| In-game UI | The engine's own menu code, moved under `engine/ui/` | Exists; no reason to add a UI library now |
| Settings file | One INI file, written line-preserving | Simple to parse in C and C#; players can edit it; mkw and Recompia do the same |
| Contracts | JSON Schema, generated | Read natively by C# and Python |
| Tests | Python `unittest` under one runner; C unit tests built by `dev`; `dotnet test` | No new dependency needed |
| CI | GitHub Actions, replaceable: every job is one `dev` command | Independence: CI holds no logic |

**Not chosen: CMake.** Only Recompia uses it, and Recompia still needs ~45 scripts around it. Our build's hard
parts are things CMake does not help with: 1 GB of generated C in thousands of chunks with content keys, a
second compiler of our own, a per-file fallback ladder, and running on players' PCs with a toolchain we ship.
CMake would add a dependency to every player's setup and a second language to maintain, to gain project-file
generation we do not need (the editor support comes from `compile_commands.json`, which Ninja writes).

**Not chosen: Make** (LAS, SW): no Windows story without MSYS2, no compiler-written dependencies in theirs.

**Not chosen now: Zig as the C compiler** (LAS, SW, Recompia) or llvm-mingw (Kalamar). Attractive, because
one download cross-compiles everywhere. But it changes the Windows ABI and runtime library under a renderer and
a rollback engine validated on clang-cl. Recorded as a later experiment behind the toolchain file, not a
foundation decision.

---

## 6. The target repository

```
/
├── dev  dev.cmd                 the one command (thin starters for tools/dev)
├── README.md  LICENSE  NOTICE.md  CONTRIBUTING.md  SECURITY.md  AGENTS.md
├── VERSION                      the only version number
├── toolchain.toml               every outside tool and library: version, URL, SHA-256, per system
├── .clangd  .editorconfig  .gitattributes  .gitignore  .mailmap
│
├── engine/                      the C program that runs the game
│   ├── include/engine/          headers other products may read: cpu.h, game_abi.h, plugin.h
│   ├── core/                    boot (main, stages, shutdown), settings, log, events, feature registry
│   ├── cpu/                     guest CPU state, dispatch, exceptions/unwind, fibers
│   ├── kernel/                  threads, sync, handles, svc; memory/ (guest address space)
│   ├── loader/                  game library loading and checks, NRO modules, rtld
│   ├── sdk/                     replacements of the console SDK the game calls
│   │   ├── libc/  fs/  hid/  applet/  nv/  time/  …
│   ├── services/                console services over IPC (vi, audio, …)
│   ├── gfx/
│   │   ├── common/              guest GPU state, shader translation, texture decode, display pacing
│   │   ├── vk/  d3d11/  metal/  one folder per back end, behind gfx/backend.h
│   ├── audio/
│   ├── input/                   pads: usb, bluetooth, GameCube adapter, calibration
│   ├── net/
│   │   ├── link/                datagram transports: direct, relay, STUN, UPnP
│   │   ├── lobby/               lobby back ends behind lobby.h: own lobby (NEX), rooms, direct
│   │   ├── nex/                 the NEX protocol
│   │   └── endpoints.c          reads the endpoints file; the only place addresses enter
│   ├── rollback/                save/restore of state, input sync, session, statistics. No policy
│   ├── ui/                      in-game menus and overlay
│   ├── diag/                    crash reports, watchdog, profiler, perf sessions, flight recorder
│   ├── mods/                    players' mods: file mods, Skyline plugins, material fixes
│   ├── game/                    everything that knows it is Smash, one folder per feature
│   │   ├── fighters/  select/  mastery/  movie/  fight_test/  online_delay/  competitive/  …
│   ├── platform/
│   │   ├── platform.h           the only way engine code asks the system for anything
│   │   ├── windows/  linux/  macos/
│   └── third_party/             small sources compiled into the engine (hde, zstd, tex_decode)
│
├── recomp/                      Python package: the player's dump → C → objects
│   ├── formats/                 nca, nsz, nso, nro, arc, prc, msbt, romfs
│   ├── analysis/                function discovery, exception tables, coverage (cold code)
│   ├── lift/                    AArch64 → C, register and vector passes
│   ├── occ/                     our own code compiler for cold functions
│   ├── emit/                    chunking, keys, generated tables (game functions, modules)
│   ├── game/                    this game's data: versions, patch sites, hooks, fighter kinds
│   └── shaders/                 ahead-of-time shader compile
│
├── app/
│   ├── Core/                    logic without a window
│   │   ├── Services/            interfaces + providers: identity, lobby directory, updates, ladder
│   ├── Desktop/                 the Avalonia app
│   └── App.slnx
│
├── contracts/                   what products agree on; mostly generated, all checked in
│   ├── settings.schema.json     generated from engine/include/engine/settings.inc, THE table of settings
│   ├── launch.schema.json  status.schema.json  result.schema.json
│   ├── endpoints.schema.json
│   └── INTERFACE.md             app ↔ engine: launch file, status file, exit codes, probes. Versioned
│
├── tools/
│   ├── dev/                     the `dev` command: doctor, setup, game, build, run, test, package
│   ├── build/                   ninja writer, source inventory, toolchain, object keys, ladder
│   ├── setup/                   the steps a player's setup runs (shared with `dev game`)
│   ├── mods/                    mod installation and conversion
│   ├── release/                 packaging, manifest, signing
│   └── repo/                    checks of the repository itself (layout, licence inventory, docs links)
│
├── tests/                       mirrors the tree above
│   ├── engine/…  recomp/…  tools/…  contracts/…
│   ├── app/                     Core.Tests, Desktop.Tests
│   ├── integration/             tests that run the built engine (need: game)
│   └── _lib/                    harness: needs, C unit test helper, lobby stand-in
│
├── assets/                      fonts, icons, media, locales/
├── third_party/                 vendored libraries built separately (enet, opus, libvpx, vulkan-headers)
├── docs/
│   ├── player/                  install, playing, multiplayer, mods, per-system notes
│   ├── dev/                     building, debugging, testing, releasing
│   ├── architecture/            this document, then one page per subsystem as it lands
│   ├── adr/                     decisions
│   ├── research/                dated findings
│   └── reference/               generated: settings, command line, exit codes
└── .github/workflows/           ci.yml  release.yml  nightly.yml  site.yml

(not in git)  work/              the workspace on a developer's PC: see section 9
```

**Who may depend on whom** (checked by `tools/repo/`):

```mermaid
flowchart TD
  contracts --> engine
  contracts --> app
  contracts --> recomp
  recomp -- "game library (objects)" --> engine
  engine_include["engine/include"] --> recomp
  tools --> recomp
  tools --> engine
  tools --> app
  app -. "starts, per INTERFACE.md" .-> engine
```

Inside the engine:

```mermaid
flowchart BT
  platform --> core
  core --> cpu --> kernel --> loader
  kernel --> sdk & services
  core --> gfx & audio & input & net
  net --> rollback
  gfx & input & sdk --> ui
  rollback & ui & net & sdk & mods --> game
  core --> diag
```

Rules: arrows point from what is used to what uses it. `platform` uses nothing of ours. Nothing outside
`engine/game/` includes a header from `engine/game/`. Only `engine/platform/<system>/` includes a system header.
`engine/rollback/` knows no mode (casual, ranked): it publishes events.

Folders do not get a README each. What a subsystem is for, what it owns and what it may use is one page per
subsystem in `docs/architecture/`, written when the subsystem has something to say that its headers do not.

---

## 7. Migration matrix

Actions: **K** keep in place · **M** move · **S** split · **C** consolidate · **R** reimplement · **X** remove after
verification.

### Root files

| Today | Action | Destination |
|---|---|---|
| `README.md`, `LICENSE`, `NOTICE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.gitattributes`, `.gitignore`, `.mailmap`, `AGENTS.md` | K | root (rewritten for the new identity) |
| `Build Launcher Linux.sh`, `Build Launcher Windows.bat`, `Build Launcher macOS.command` | X | `dev build app` |
| `Install OpenSmash.command`, `Install WindowSmash.command`, `install-opensmash.sh`, `install-windowsmash.sh` | X | the packaged app's setup |
| `Play SSBU.command`, `play-ssbu.sh`, `OpenSmash Launcher.command`, `OpenSmash Launcher.desktop`, `opensmash-launcher.sh`, `Mods.command` | X | the packaged app (desktop entry generated by packaging) |
| `online_server.txt` | X | a setting + the endpoints file |
| `recomplauncher.json`, `recomplauncher-prepare.cmd` | M | `tools/release/recomplauncher/` (generated at packaging; keep if we still want that store) |
| `requirements.txt` | C | `toolchain.toml` (Python packages pinned with hashes) |
| `OpenSmash-Engineering-Proposal.md`, `OpenSmash-Claude-Prompt.md` | M (done) | `docs/research/` |

### Top-level folders

| Today | Files | Action | Destination |
|---|---|---|---|
| `runtime/` | 273 | M + S | `engine/…` (table below) |
| `tools/` top level | 120 | S | `recomp/`, `tools/{build,setup,mods,release}` (table below) |
| `tools/dev/` | 117 | S | 55 C tests → `tests/engine/…`; runners → `tools/dev/`; research scripts → `tools/research/` or removed |
| `tools/linux/`, `tools/mac/` | 63 | C | build parts → `tools/build/`; packaging → `tools/release/`; system setup → `tools/setup/` |
| `tools/modmanager/` | 14 | C then X | logic → `tools/mods/`; its web UI replaced by the app's Mods page |
| `tools/weblauncher/` | 6 | X | the app |
| `tools/coverage/`, `spirv_tools/`, `skyline_seed/`, `ports/` | 11 | M | `recomp/analysis/`, `recomp/shaders/`, `recomp/game/` |
| `tools/release/` | 3 | K | `tools/release/` |
| `OpenSmash.Avalonia/` | 202 | M | `app/Desktop/` |
| `OpenSmash.Core/` | 73 | M | `app/Core/` (services split out, section 12) |
| `OpenSmash.Launcher/` | 63 | X | 4 files still compiled (`OpenSmash.csproj:25-30`): `SettingCatalog.cs`, `SettingDefaults.cs` replaced by the generated schema; `StickCalibration.cs`, `ShaderCache.cs` → `app/Core/` |
| `launchers/` | 21 | X | app pages or `dev` commands |
| `tests/` top level | 310 | S | `tests/<mirror>` ; text-reading tests rewritten or removed (section 13) |
| `tests/{core,desktop,desktop-native,launcher_*}` | 6 projects | C | `tests/app/Core.Tests`, `tests/app/Desktop.Tests` |
| `ssbu-recomp/` | 604 | X | take `runtime/tex_decode.c` → `engine/third_party/`; the modules `fighter_kinds.py`, `ladder.py`, `menu_sounds.py`, `nsz.py`, `mac/icon.py` read → into `recomp/`; the rest stays in git history |
| `third_party/` | 397 | K | `third_party/` (+ `engine/third_party/` for the small compiled-in ones); `fonts_open` → `assets/fonts/` |
| `docs/` | 29 | S | `docs/{player,dev,architecture,adr,research}` (section 17) |
| `media/`, `locales/`, `notices/` | 22 | M | `assets/media/`, `assets/locales/`, `assets/notices/` |
| `.github/workflows/` | 13 | C | 4 (section 13) |

### `runtime/` → `engine/`

| Today | Action | Destination |
|---|---|---|
| `host.c` (3,133) | S | `core/boot/` (main, arguments, stages), `loader/game_library.c` (2798-2905), `core/settings`, `diag/` |
| `kernel.c` (2,725) | S | `kernel/{thread,sync,handle,svc}.c`, `kernel/memory/` |
| `cpu_check.c`, `hle_setjmp`, `hle_unwind`, `hle_fiber`, `recomp.h` | M | `cpu/`, `include/engine/cpu.h` |
| `hle_rtld`, `hle_ro`, `hle_native`, `game_dll.h` | M | `loader/`, `include/engine/game_abi.h` |
| `hle_libc`, `hle_fs` (2,385), `hle_env`, `hle_init`, `hle_applet`, `hle_album`, `hle_web`, `hle_settings`, `hle_pl`, `hle_nv`, `hle_zstd` | M (+S `hle_fs`) | `sdk/<area>/` |
| `ipc_*.c` (6) | M | `services/`; `ipc_audio.c` → `audio/` |
| `gpu.c`, `gpu_shader.c` (2,882), `gpu_display.c`, `gpu_backend.c`, `gpu_window.c`, `gpu_watch.c` | M | `gfx/common/` |
| `gpu_vk.c` (11,000) | S | `gfx/vk/{device,swapchain,pipeline,texture,draw,memory,cache}.c` |
| `gpu_d3d11.c` (7,772) | M | `gfx/d3d11/`, whole: it is replaced, not improved (section 8) |
| `macos/gpu_metal*.m/.h` | M | `gfx/metal/` |
| `gpu_menu.c` (5,342), `gpu_overlay.c`, `gpu_news.c` | S | `ui/{menu,overlay,news,widgets}/` |
| `hle_pad.c` (2,235), `hle_padusb`, `hle_padble`, `hle_hid`, `hle_input`, `macos/gcadapter.c` | M (+S) | `input/` |
| `net_relay.c` (3,314) | S | `net/link/{relay,stun,punch,direct}.c` |
| `net_nex_core.c`, `net_nex_match.c` | M | `net/nex/` |
| `hle_net.c`, `net.h` regions, `net_region.c`, `net_yuzu.c`, `hle_online*.c` | S | `net/lobby/` back ends, `net/endpoints.c`; delay tuning → `game/online_delay/` |
| `hle_rb_core.c` (7,786), `hle_rb_state.c` (4,903), other `hle_rb_*`, `hle_rollback.c`, `hle_latency.c` | S | `rollback/{session,sync,inputs,save,restore,checksum,stats,test}.c`; mode decisions leave (events) |
| `hle_competitive.c`, `competitive_rule.h`, `net_ranked.c`, `net_results.c` | M | `game/competitive/` |
| `hle_fighter_*`, `hle_select`, `hle_mastery*`, `hle_movie*`, `hle_fight*`, `hle_offline`, `hle_paramconfig`, `hle_bench` | M | `game/<feature>/` |
| `hle_skyline.c` (2,122), `hle_mod_*`, `hle_hooks`, `hle_detour` | M (+S) | `mods/` |
| `hle_each_frame.c`, `hle_frame.c` | R | `core/events` (the frame event features subscribe to) |
| `hle_config.c`, `hle_build.c` | R | `core/settings` (generated), `core/boot/version.c` |
| `debug_*.c`, `linux/profile.c`, `macos/profile.c` | M | `diag/`, `platform/<system>/` |
| `linux/*`, `macos/*` | M | `platform/linux/`, `platform/macos/`; `linux/win32.c` kept until section 8's platform step retires it |
| `difftest.c`, `functest.c`, `smoke.c` | M | `tests/engine/` |
| `hde/`, `zstd135/` | M | `engine/third_party/` |

### `tools/` top level (120 files)

| Group today | Action | Destination |
|---|---|---|
| `a64.py`, `lift.py`, `lift_simd.py`, `regcache.py`, `vcache.py`, `marks.py` | M | `recomp/lift/` |
| `occ*.py`, `occ_opt.c` | M | `recomp/occ/` |
| `funcs.py`, `eh.py`, `plugin_eh.py`, `coldcode.py`, `coverage/` | M | `recomp/analysis/` |
| `nca`, `nsz`, `nso`, `arc`, `prc`, `msbt`, `aes_ctr`, `romfs_hash`, `nro_repair` | M | `recomp/formats/` |
| `recomp.py` (2,364) | S | `recomp/emit/` (generation) + `tools/build/` (compile and link: replaced by Ninja) |
| `game_dll.py`, `modcache.py`, `objcache.py`, `ladder.py`, `cc.py`, `isa.py`, `codec_libs.py`, `glslang_lib.py`, `vkd3d_lib.py`, `source_inventory.py` | C | `tools/build/` |
| `hooks.txt`, `fighter_kinds.py`, `paramconfig*.py`, `game_version.py`, `std_plugins.py`, `hdr_pin.json` | M | `recomp/game/` |
| `shader_aot.py` (3,335), `shaderaot.c`, `shader_ready.py`, `shader_prewarm_list.py`, `spirv_*`, `hlsl_spirv.h` | M + S | `recomp/shaders/` |
| `build_game.py` (2,539), `update.py`, `gamefiles.py`, `msvc_deps.py`, `disk_room.py`, `drives.py`, `progress.py`, `data_location.py` | S + R | `tools/setup/` as steps with keys and typed events |
| `mods.py` (3,271), `os_mods.py`, `skyline.py`, `port_plugin.py`, `hdr*.py`, `fighter_mod.py`, `fighter_skin.py`, `csk.py`, `css_layout.py`, `miis.py` | M + S | `tools/mods/` |
| `install_*.ps1`, `launcher.ps1`, `build_launcher.ps1`, `build_avalonia.*`, `rebuild*.ps1/.py`, `find_python.*`, `yuzu_client.ps1`, `Configure-Game-Data.ps1`, `Unlock-All-Fighters.ps1`, `recomplauncher_prepare.ps1` | X | `dev` commands and the app |
| `launcher_fetch.py`, `runtime_fetch.py`, `discord_fetch.py`, `https.py`, `certs.py` | C | `tools/setup/fetch.py`, reading `toolchain.toml` and the endpoints file |
| `publish_avalonia.py`, `make_recomplauncher_zip.py`, `release/`, `build_commit.py`, `release_version.txt`, `source_version.txt` | C | `tools/release/`, `VERSION` |
| `tidy.py`, `trim.py`, `compact.py`, `copied.py`, `own_copy.py`, `bigdir.py`, `patient.py`, and the remaining one-purpose scripts | review each | most disappear with the workspace model; the rest → `tools/setup/` |

Duplication this removes: 4 source rules → 1; 4 scans for game functions → 1 (exists); 3 build programs → 1;
3 launchers → 1; 2 settings lists → 1 generated; 4 version files → 1; 7 copies of lobby names → 1 file;
5 fetchers → 1; 17 root start scripts → 0.

---

## 8. Engine architecture

### Lifecycle

Built in phase C1. The program starts through the stages of one list, in its order, and ends through one function, in reverse:

```c
/* engine/core/host.c */
static const RtStage STAGES[] = {
    /* name       start            stop           within, ms   after a failure too */
    {"log",       0,               stop_log,      2000,        1},
    {"kernel",    start_kernel,    stop_kernel,   2000,        0},
    {"picture",   start_picture,   stop_picture,  95000,       0},
    ...
```

- **`rt_exit(code, reason)`** (`engine/core/exit.h`) stops the stages that were started, writes the reason to the log (`[exit] ...`) and ends the process.
  The first thread to call it counts. The guest's threads run on meanwhile, so a stop only saves, says and gives back; the system takes the rest.
- **Each stop has a time limit.** One that takes longer is left, said in the log, and the next one's turn comes. The launcher waits 2 s after it has
  closed the window, 95 s once the log says that shaders are being saved, so the picture is stopped before what waits for a router.
- **After a failure** (`rt_exit_failed`, by `rt_fatal`) only the log, the lobby and the router's port are seen to: what failed may hold any lock,
  and a closed picture would count as Vulkan doing well.
- **Exceptions**, each with its reason, are in `tools/repo/exits.txt`: crash handlers, the processor check before `main`, the system layer, a restart by
  `exec`, tests that play a crash. `tools/repo/exits.py` checks that no other comes in; the tests run it.
- **Exit codes** are in `exit.h` until `contracts/INTERFACE.md` exists (phase E). The launchers read them.

**Not a linker section,** as was first planned here: one list in one file can be read from top to bottom. Phase D may change that, when a feature must be
removable by deleting its folder. Settings and log become stages of their own in C3 and C4.

### Lifetimes

Stages say in which order the program starts. Lifetimes say how long a piece of state is valid. Today there is one
answer for everything, "until the process ends", which is why leaving a match in a hurry is an `ExitProcess`.

| Lifetime | Begins | Ends | Owns, for example | Reset without ending the one above |
|---|---|---|---|---|
| **Application** | `main` | `rt_exit` | window, graphics device, audio device, pads, settings, log | — |
| **Guest runtime** | game library loaded, `nnMain` entered | the guest program is torn down | guest memory, guest threads, modules, saves mounted, guest GPU state | No, at first: see below |
| **Player** | a player is chosen or signs in | sign out, change of player | account session, profile, preferences that follow the player | Yes |
| **Online session** | connected to a lobby | left or lost | lobby connection, ticket in use, relay, region | Yes |
| **Mode** | a mode is entered from the menus | back to the menus | the mode's rules, locks, queue, screens | Yes |
| **Match** | the peers agree to start | verdict, abort, or a peer leaves | rollback session, inputs, checksums, statistics, result | Yes |
| **Fight** (proposed with C5's first part) | the fight's first frame | its report is written | what it counted, its hashes, the pads of its frames | Yes |

A match has one fight, or two when a sudden death follows a tie. Its frames are numbered anew, so what belongs to frames lives for the fight.

Player and online session sit beside the guest runtime, not inside it: a sign-in outlives a lost connection, and a
player can play with neither. A mode sits in the guest runtime; a match sits in a mode, and in an online session when
it is played online.

```c
/* engine/core/lifetime.h */
SCOPE(match, mode) = { .begin = match_begin, .end = match_end };   /* its parent is `mode` */
IN_SCOPE(match, stats, stats_reset);                                /* run at match end, newest first */
```

Rules:

- State that belongs to a lifetime is a structure owned by it, zeroed at `begin`. A file-level `static` that a match
  writes is a defect, because it reaches the next match.
- Ending a scope ends the scopes inside it first. Ending is safe to repeat, and safe from a scope half begun.
- A failure ends the smallest scope that contains it: a lost peer ends the match, a lost lobby the online session, a
  refused ticket the player's session. Only a failure of the application or the guest calls `rt_exit`.
- A mode asks for a transition (`mode_leave(reason)`); it is carried out at a frame boundary, on the guest's frame
  thread. No worker thread ends a match.
- The test is a repetition: begin and end each scope many times in one process, and compare handles, memory and the
  rollback checksum of a recorded match with those of a fresh process.

**The guest runtime cannot be restarted in one process today.** Guest code holds addresses into guest memory, its
threads are ours, and nothing puts either back. Restarting it stays a restart of the program until someone shows the
need. The other five are in reach, and returning to the menus from a match goes through the game's own path.

### Events instead of calls by name

Core systems publish; features subscribe in their own file (`ON_EVENT(EV_MATCH_END, 30, ranked_match_end)`), so a feature's file taken out
takes the feature out. `engine/core/events.h` lists the events, what each carries and on which thread it comes. A subscriber runs at once, in a
fixed order, and must not wait. The rollback engine raises `EV_MATCH_END` with what it saw of the match; it does not know that a ranked mode exists.

Three things are not events:

- **A question** ("is a fight on?", "does the game run alone, without mods?", "does a test play?") is a value core owns and whoever knows writes:
  `core/play_state.h`.
- **Each frame, with the game's registers:** `core/frame_hooks.h`.
- **The end of the program:** a stage's stop (`core/exit.h`).

`tools/repo/events.py`, run by the tests, fails when a file outside `game/` names something that `game/` defines (also when it declares it by hand, which
the include rule cannot see), when two subscribers have the same order, and when an event is raised or heard by nobody. Run by hand it lists who listens.

### Settings, logging, diagnostics

- Settings: section 11.
- `engine/include/engine/log.h`: `LOG_E/W/I/D/T(tag, fmt, …)`; level per tag from settings; one sink that writes the log
  and keeps the last lines in memory for crash reports (Recompia `log.h:57`; mkw `flight.c`). "Phase C4 as built" says what exists.
- `engine/diag/`: crash handler, watchdog, profiler, perf session, the flight recorder, and a "problem report"
  bundle (SW `problem_report.c`).

### Platform

Today the Linux and macOS programs compile the Windows code against an imitation of `windows.h`. That made the
ports quick and makes every file Windows-shaped. Target: `engine/platform/platform.h` declares `plat_*`
functions (files, memory mapping, threads, time, dynamic libraries, windows, sockets), implemented in three
folders (mkw: `runtime/platform/platform.h`, 615 lines, with `win32_*.c` and `linux_*.c`). This is the longest
conversion and is done subsystem by subsystem **after** the move; until a subsystem is converted it keeps
using the imitation, which moves to `platform/linux/win32_compat/` and shrinks as users leave.

### Source organisation

What decides where a line of code goes, in this order: one responsibility per file; code that changes together stays
together; includes only point the way section 6 draws them; a reader can find it. **1,500 lines is a guideline**, a
question to ask in review ("is this two things?"), not a check that fails. A cohesive 2,500-line file is better than
three files that share their private state through a header. The seven files over 3,000 lines are split because they hold
several responsibilities, and only along those.

### Renderers

Windows has two complete back ends (Direct3D 11 is the default, `gpu_backend.c:11`; Vulkan optional), Linux
runs the Direct3D one through DXVK, macOS has Metal. **Decided:** Vulkan becomes the one renderer for Windows and
Linux (native on Linux, no DXVK and vkd3d in the toolchain). Metal stays for macOS.

Until then Direct3D 11 is **isolated, not improved**:

- It moves to `gfx/d3d11/` as it is, in one file, behind `gfx/backend.h`. It is not split and not restructured.
- It gets fixes for crashes and wrong pictures only. A new graphics feature is written for Vulkan (and Metal).
- `gfx/common/` is shaped by what Vulkan needs. If Direct3D 11 needs an exception, the exception lives in its folder.
- The work goes into Vulkan: its structure, correctness, compatibility across drivers, and performance.

**Direct3D 11 is removed when Vulkan meets all of these**, each measured or listed by name:

| Criterion | Measured by |
|---|---|
| Frame time: p50, p95, p99 no worse than Direct3D 11 beyond the noise of the benchmark | `dev bench match`, both renderers, same route |
| Stutter: no more late frames, no more pipelines compiled during play, with a cold and with a warm cache | the same, cache removed and kept |
| Picture: no open difference on the reference scenes | a list of scenes, captured with both and compared |
| Compatibility: NVIDIA, AMD and Intel on Windows; Mesa on Linux, Steam Deck included | a named list of PCs, each with a report |
| Memory: committed memory and video memory no worse than 10% above | `dev bench match` |
| A release in which Vulkan was the default and Direct3D 11 the fallback, with no unresolved report that needs it | the issue list |

---

## 9. Build and recompilation architecture

### The workspace

Everything generated goes to one folder, outside the sources. For a developer `work/` in the checkout
(ignored by git); for a player, the app's data folder.

```
work/                                  (or the folder OSN_WORK names)
├── toolchain/<name>-<version>/        exists: fetched by `dev setup`, verified against toolchain.toml
├── downloads/                         exists: the archives, by hash
├── game/                              exists: one recompiled game
│   ├── dump/  build/                  extracted files; generated C and objects, by content key
│   └── ssbu_game.<dll|so|dylib> + .id
├── engine/<system>-<config>/          exists: build.ninja, obj/<mirrored path>, gen/, the program
├── compile_commands.json              exists: the last engine build's, read by .clangd
├── app/                               dotnet output
├── run/<profile>/                     exists: a run's own data; never the player's
├── reports/                           exists: test and benchmark reports, accepted baselines
└── dist/                              packages (phase G)
```

One recompiled game is kept, not one per id: a game build is 1 GB of library and several of objects, and nearly all
of its objects survive a change of id (measured: a new id with the same generated code relinked in 12 s, compiling
nothing).

### From a clean checkout to a running game

```mermaid
flowchart LR
  A[git clone] --> B[dev doctor]
  B --> C[dev setup<br/>toolchain.toml → work/toolchain]
  C --> D[dev game --from dump<br/>extract → lift → compile → game library]
  C --> E[dev build engine<br/>inventory → build.ninja → ninja]
  C --> F[dev build app<br/>dotnet]
  D --> G[dev run]
  E --> G
  F --> G
```

1. `dev doctor`: checks system, disk room, Python, what `toolchain.toml` needs; prints what is missing and the
   command that fixes it. (No reference has this as a command; totk's `installer/hostcheck.c` is closest.)
2. `dev setup`: downloads the pinned tools (clang, Ninja, .NET SDK, SDKs, codecs' sources) into
   `work/toolchain`, each checked by SHA-256 (Kalamar `installer/portable.rs:32-79`). No administrator rights,
   no PATH change.
3. `dev game --from <folder>`: the recompiler, as resumable steps each with a key (totk `installer/steps.py`).
4. `dev build engine`: seconds. Section below.
5. `dev build app`.
6. `dev run`: starts the engine from `work/run/dev/` with its own settings; never the player's install.

### Engine build

- **Sources:** `tools/source_inventory.py` (exists). Every
  source under `engine/` is built unless it is in another system's `platform/` or `gfx/` back-end folder. No name
  rule, no left-out lists: where a file is says what it is for.
- **Ninja file:** written by `tools/build/ninja.py` from what `tools/build/engine.py` decides (exists). One `cc` rule with
  the compiler's own dependency output (`deps = msvc` with `/showIncludes` on Windows, `deps = gcc` with
  `-MD -MF` elsewhere; totk `tools/build_game.py:524,572`). Objects mirror the source path. Generated files
  (function table, kind room, game functions) are written only when their content changes.
- **Configs:** `dev` (default: optimised, with symbols) and `release` exist. `asan` (SW runs tests under
  sanitizers, `tests.yml:198`) and `werror` (mkw `--runtime-only --werror`) come with phase B3.
- **`compile_commands.json`:** `ninja -t compdb`, engine files only; `.clangd` in the root points at it (exists).
- **Three systems, one tool.** The differences are data: flags, libraries, the platform folder. Until phase B4 the
  Linux and macOS flags are read from `build_linux.py` and `build_mac.py`, so there is one copy of them.
- **What Ninja does not build:** the game's own objects. The recompiler's driver keeps its compile ladder and our
  second compiler, which decide per file what happens after a failure; Ninja has no such notion.

### Game library

- **Always separate.** The engine links in seconds because the 1 GB is not in it.
- **Identity** (exists): `game id` = 16 hex digits of a SHA-256 over what shapes generated code: the processor level, the
  sorted names of the functions the engine replaces, the flags of the register passes, the text of the generator's
  sources, and the interface headers (`tools/build/identity.py`). Comments, docstrings and the driver's own functions
  are left out, and the text is compared rather than Python's syntax tree, so the id is the same on every system and
  Python version. The compiler's version is **not** in it: it is recorded beside the library.
- **Three copies:** in the library, in a side file `ssbu_game.id`, and in the engine. The engine reads the side file first,
  so a mismatch is reported without mapping 1 GB, then checks the library's own copy, the interface number, struct sizes
  and import names (`runtime/host.c`). `SSBU_GAME_ID_CHECK=0` lets a developer load a mismatched library.
- **The engine needs nothing from the game to build.** The one value it took from the dump (the kinds' room)
  is now in the library's table (interface 3), so CI builds the real engine with no game files.
- **When the id changes**, `dev build` and `dev doctor` say so, and the engine refuses the library with the command that
  rebuilds it. A report of how many chunks a change invalidates (Recompia `rebuild_impact.py`) comes with phase B2.

### Recompiler

- A package, `recomp/`, with a command line of its own (`python -m recomp …`) that `dev game` drives.
- **Chunk keys** (totk `recomp/gen.py:1100`): each generated file's key covers the generator version, the
  module's bytes, the function ranges, and the patch sites inside the range. Our `modcache.py`/`objcache.py`
  already do most of this; the change is one explicit list of inputs with a test per input
  (totk `tests/lift_cache_test.py`), so "it did not rebuild" cannot happen silently.
- **Patch sites as data:** `recomp/game/<version>/sites.txt`, each line naming a module, an offset and the
  original instruction word, which the generator verifies (totk `patches-v110.txt`). Engine code refers to a
  site by name, never by address: `HOOK(name)`. Today addresses are in C (`HLE_WRAP(hexaddr)`, 53 of them) and in
  `tools/hooks.txt`.
- **Atomic publish** (LAS `runtime/build_cache.cpp`; Recompia `pkp_build.py --prepare/--adopt/--revert`): a
  game build is made beside the current one and swapped in when complete; a failed or interrupted build leaves
  the working one untouched.
- Our own compiler and the ladder stay as they are, moved.

### Packaging and CI

- `dev package`: engine + app + recompiler + pinned toolchain parts for the system, no generated game code
  (checked, as SW's `dist` target does), a manifest of files with hashes.
- CI (section 13) runs the same `dev` commands.

---

## 10. Native extension architecture

Three tiers, each with a different promise.

**Tier 1 — features (ours, in the engine).** One folder per feature under `engine/game/`. A feature is:

```c
/* engine/game/mastery/mastery.c */
FEATURE(mastery) = {
    .init = mastery_init,            /* subscribe to events, add hooks */
    .reset = mastery_reset,
    .settings_changed = mastery_settings,
    .shutdown = mastery_shutdown,
};
```

- `FEATURE` registers through a linker section; boot starts features in a declared order and stops them in
  reverse (Recompia `pkp_game.cpp:121-148`).
- A feature adds guest hooks through its own set: `hook_entry(&set, SITE(name), fn)`, `hook_wrap(…)`. Removing
  the feature removes its hooks (Recompia `hooks.h:31-34`, `HookSet`).
- A feature talks to core systems only through their public headers and events. **Checked rule:** no file
  outside `engine/game/` includes from it.
- The test of the design: the ranked mode must be addable and removable by adding or deleting one folder, with
  no edit to `rollback/`, `net/` or `core/`.

**Tier 2 — players' mods of the game** (file mods, Skyline plugins): exists, moves to `engine/mods/` and
`tools/mods/`. Skyline plugins are recompiled on the player's PC as today.

**Tier 3 — native plugins (later, not in the first phases).** A versioned interface on mkw's model:
`engine/include/engine/plugin.h`, a struct that starts with `size` and `version` and only ever grows
(`mkw/runtime/plugin/mkw_plugin.h:208-210`), named sub-interfaces through `extension(name, version)`.
Improvement over every reference: **our own features are written against the same hook and event calls the
plugin interface exposes**, so the interface is exercised daily (mkw's own features bypass theirs,
`boot.c:417-424`). Rollback makes this delicate: a plugin that changes the fight must be identical on both PCs,
so plugins declare `affects_simulation`, and online play requires matching sets.

**A goal of the owner's since 2026-12-31:** very good support for both kinds, Switch mods and native ones. [The proposal](../research/2026-12-31-mod-support.md) would
change tier 3: a native mod that changes the fight is ARM64 code recompiled on the player's PC, as the Switch's plugins are, and no DLL, because rollback does not save
a DLL's variables. Not decided yet.

---

## 11. Configuration architecture

One table and one `config/settings.ini`, built in phase C3 ("Phase C3 as built" says how they differ from this section). As planned:

```
#  key                 type   default  range/values   scope    apply    doc
S( video.renderer,     enum,  vulkan,  vulkan|d3d11,  player,  restart, "Which renderer draws the game" )
S( net.input_delay,    int,   2,       0..8,          player,  live,    "Frames of input delay online" )
S( dev.rb_test_time,   int,   0,       0..3600,       dev,     restart, "Shorten matches (tests)" )
```

`dev build` generates from it:

- `work/build/…/gen/settings.h/.c`: typed accessors (`cfg.video.renderer`), parser, change notification;
- `contracts/settings.schema.json`: what the app reads to draw its settings pages and validate;
- `docs/reference/settings.md`.

Rules:

- **Order of sources:** command line > environment (`<PREFIX>_VIDEO_RENDERER`, derived from the key, for tests
  and scripts) > the launch file > `settings.ini` > default (Recompia `config.h:5-10`).
- **One file,** `settings.ini`, saved by changing only the edited lines (mkw `cfg_save_to`). It replaces
  `display.ini`, `launcher.ini`'s engine part, `online_*.txt`, `server_region*.txt`, `netplay_*.txt`.
- `scope`: `player` (shown in the app), `dev` (never shown; refused in a release build unless a developer
  switch is on), `session` (passed per launch, never saved).
- **No mode has a copy of a setting.** Ranked adds only what has a meaning there alone, under `[ranked]` in the same file (0010).
- `apply`: `live` or `restart` (mkw's `LIVE|RESTART`).
- `getenv` outside `engine/core/settings` and `engine/platform` fails a repository check.

The 612 names are migrated by tool: a scan lists each with its file, default and reader; most become `dev`
rows; names nobody sets are deleted.

Secrets (the account session) are never settings and never in the launch file: section 12 says where they are.

---

## 12. Networking and service boundaries

**Rule 1: no address in code.** One file, `endpoints.json` (schema in `contracts/`), shipped with a release
and replaceable by the operator:

```json
{ "version": 1,
  "lobby":    { "regions": [ { "id": "eu", "host": "…", "port": 39421 } ] },
  "identity": { "provider": "supabase", "url": "…", "public_key": "…" },
  "updates":  { "provider": "github", "repository": "…" },
  "ladder":   { "url": "…" },
  "stun":     [ "…" ],
  "news":     { "url": "…" } }
```

A build with no file has no online services and says so; it still plays offline and by direct connection
(Kalamar: "no server is built in", `docs/servers.md:5-6`). A development build reads `work/run/<profile>/
endpoints.json`, which `dev` writes pointing at this PC only.

**Rule 2: each service has an interface and a named provider behind it.**

| Service | Interface | Lives in | Provider today | Later |
|---|---|---|---|---|
| Lobby | `net/lobby/lobby.h`: connect, list, create, join, leave, events, `link()` (shape of Recompia `lobby.h:96-122`) | engine | the lobby server's protocol with NEX inside | our lobby |
| Transport | `net/link/link.h`: send, receive, state | engine | direct UDP, relay, hole punching | our relay |
| Rooms (yuzu-compatible) | a second `lobby.h` back end | engine | `net_yuzu.c` | — |
| Identity and session | `services/session.h`: sign in, sign out, state, ticket for a named audience | app: signing in and out; engine: keeping the session while it runs | Supabase project shared with another product | our accounts |
| Competitive | `services/ladder.h`: queue, report result, standings, history | engine | none in production | our referee |
| Profile, statistics, leaderboards | `services/profile.h` | engine | none | ours |
| News, community | `services/news.h` | engine; the app may show the same feed | fetched feeds | ours |
| Updates | `IUpdateSource`: latest manifest, fetch part | app | GitHub releases | our CDN |

**Rule 3: who talks to whom.**

```mermaid
flowchart LR
  subgraph PC
    App -- "launch file" --> Engine
    Engine -- "status, result files" --> App
    App <-. "one session store, one lock" .-> Store[(Session store)]
    Engine <-.-> Store
  end
  App -- HTTPS --> Updates
  App -- "HTTPS: sign-in page" --> Identity
  Engine -- HTTPS --> Identity & Competitive & Profile & News
  Engine -- "UDP/TCP" --> Lobby & Relay
  Engine -- UDP --> Peer[Other player's engine]
```

**The game must be complete without the app.** The first version of this document gave the app everything with HTTPS
and accounts. That was wrong for the goal: the game would lose its session whenever the launcher closed. This is how it
is today:

| Held today by | What | Consequence |
|---|---|---|
| App (`OpenSmash.Core/Account.cs`) | Sign-in, the refresh token (DPAPI on Windows, an owner-only file elsewhere), refreshing it | The engine cannot renew anything |
| App (`OpenSmash.Core/OnlinePass.cs:119`, `KeepFresh`) | Renewing the lobby ticket at half its life, into a file | Close the launcher and online play ends when the ticket does |
| Engine (`runtime/net_relay.c:281`, `net_discord_core.c`) | Reading that file at most every 5 s | — |
| Engine (`gpu_news.c`, `net_discord.c`, `net_results.c`, `net_ranked.c`) | HTTPS already, each with its own code; Discord even keeps and refreshes a token | HTTPS in the engine is not new, only unowned |

Target ownership:

- **One owner of the session while the game runs: the engine.** `engine/services/session` refreshes the account session
  and asks for tickets. **Signing in happens in the app**, once; the game starts signed in.
- **Nobody is sent back to the app to play again.** Queueing, rematches, results, rating and leaderboards are in the game,
  whether the app is open or not.
- **One session store**, a file in the data folder protected by the system (DPAPI, Keychain, Secret Service, or an
  owner-only file), whose format is in `contracts/`. The provider's refresh tokens can be **used once**: if both programs
  refreshed, one would be signed out. So refreshing needs the store's lock, reads the store again after taking it, and
  writes the new token before it is used. While the game runs, the app does not refresh; it reads the state.
- **Tickets are for one audience and short-lived.** A lobby gets a lobby ticket, the ladder a ladder ticket. The account
  session goes to the identity service and nowhere else.
- **When a session cannot be renewed** (signed out elsewhere, revoked), the game says so, offers to open the app to sign in, and picks
  up the new session without a restart. That is the only reason to go back. Neither program sees a password: the app signs in
  through the system's browser (PKCE), as today.
- **One HTTPS client in the engine** (`engine/platform`: WinHTTP, libcurl, NSURLSession): certificate checks always
  on, time limits, never on the guest's threads, repeated only when the request is safe to repeat. The four copies end.
- **Contracts are shared, code is not.** Requests and answers are schemas in `contracts/services/`; C and C# types are
  generated or tested against the same recorded examples. Every contract has a version and tolerates unknown fields.
- **The competitive service judges; the engine reports.** The engine sends signed facts (inputs' hash, checksums,
  verdict) and shows what the service answers. It never computes a rating that counts.
- **Offline is a state, not an error.** Each service has `off`, `connecting`, `ready` and `failed(reason)`; the game plays
  on without it, and a result that could not be sent waits in the data folder.

The app keeps what must work when the game does not: setup, updates, repair, settings, mods and launching.

None of these services is implemented yet. They come after phases C (lifetimes, settings) and D (boundaries), on
which they stand.

Things to change with the boundary: an override lobby currently counts as official and receives account
tickets (`net_relay.c:274-278`): tickets go only to a lobby the endpoints file marks as trusted. The updater
no longer rewrites lobby configuration (`Updater.cs:392-402`). The data folder gets the new product's name.

Not built in this initiative: any server.

---

## 13. Testing architecture

- **Layout mirrors the source:** `tests/engine/rollback/test_sync.py` tests `engine/rollback/sync.c`. Checked
  (mkw `tools/tests/layout.py`).
- **Every test declares what it needs,** in the file: `NEEDS = ("cc",)`, `("game",)`, `("gui",)`, `("net-local",)`.
  The runner skips with the reason; `--strict` makes a skip a failure (totk `tests/run_all.py:34-48`;
  Longshot). CI without game files runs everything that needs none: today that separation is by workflow.
- **C unit tests are built by the build:** `tests/engine/**/x_test.c` is compiled and linked against the objects
  of the subsystem it names, with stubs from `tests/_lib/`. Today 55 such programs in `tools/dev/` each include
  engine sources by relative path (`#include "../../runtime/x.c"`).
- **No test reads source text to assert behaviour.** 129 do today. Each becomes a behaviour test, a
  repository check in `tools/repo/` (when the thing checked really is the text, e.g. "no `getenv` outside
  settings"), or is deleted. Longshot's own contributor notes record why (17 tests broke on one file's rename).
- **Integration:** `tests/integration/` starts the built engine with a launch file and reads the status file:
  the same interface the app uses, so the contract is tested by use. Short by rule: a boot-to-menu smoke test,
  a two-engine local match of seconds.
- **Played tests** (accepted, built for Windows but for `online/`, [0019](../adr/0019-a-test-starts-in-the-fight.md)): `tests/play/{menus,fights,whole,online}/<name>.toml` says what to play and what must be true;
  one runner plays it. Only `fights/` may skip screens, and a match played both ways shows that skipping changes nothing. Until the launch file exists (phase E) the runner starts the engine as `dev run` does.
- **Runner:** `dev test [path] [--needs …] [--strict]`; runs tests in parallel; chooses by path.
- **C#:** two projects, `Core.Tests` and `Desktop.Tests`.

CI, four workflows:

| Workflow | Does |
|---|---|
| `ci.yml` | on every change, filtered by path: repository checks; Python tests; engine build with warnings as errors on Windows, Linux, macOS (no game files); C unit tests; app build and tests; contracts regenerated and compared |
| `nightly.yml` | sanitizer builds; packages for three systems; rebuild-impact report |
| `release.yml` | on a tag that equals `VERSION`: package, sign the manifest, draft release |
| `site.yml` | documentation site |

---

## 14. Performance engineering

A change to a renderer, the rollback engine or the recompiler is judged by numbers from the same command each time.

| Area | What is measured | Command | State |
|---|---|---|---|
| Build time | clean, unchanged, one source, widest header | `dev bench build` | exists |
| Startup | game library loaded, `nnMain`, first frame shown | `dev bench startup` | exists |
| Frame time | p50, p95, p99, late frames, stutters, over a scripted match with a fixed route | `dev bench match` | exists |
| Shader compilation | pipelines compiled during play, waits for a shader and their time | `dev bench match` | exists; a run that starts with an empty cache does not |
| Memory | committed memory at the end of the match | `dev bench match` | exists; video memory does not |
| Input latency | from a pad's report to the frame that shows it | — | planned: below |
| Networking | rollbacks and their depth, delay in frames, bytes per second, time to join | — | planned: below |
| Game build | time per step, chunks recompiled | `dev game`'s log | the log exists, not a benchmark |

**Repeatable** means: a scripted route in the run's own data folder from a completed save, a fixed renderer, a hidden
window, a warm-up that is not counted, the same length. A report records the commit, whether the tree was changed, the
config, the compiler and the game id; it names neither the PC nor its user. **A number means something only on the PC it
was taken on**, so a baseline is local (`work/reports/`), not in git.

**In the workflow:**

1. `dev bench <what>` writes a report. `dev bench accept` makes the latest the baseline of this PC.
2. `dev bench compare` prints each number beside the baseline and fails if one is worse by more than its threshold. A
   threshold has a relative and an absolute part, so 0.02 s on a 0.4 s build is not a regression, and a change inside
   twice the spread of the runs counts as none.
3. A change to `gfx/`, `rollback/`, `cpu/` or the recompiler states the comparison in its description.
4. CI has no game and shared machines. It records build times as a trend and never fails on them. Comparisons that gate a
   change need a reference PC with a game, when there is one.
5. Releases keep their reports in `docs/research/`, so a slow drift over many small changes is visible.

**Input latency, planned.** Three clocks inside the engine: the pad report's arrival, the guest frame that reads it, that
frame's presentation. It measures everything except the pad's cable and the display. Checked once from outside, with a
high-speed camera, so the inside number can be trusted.

**Networking, planned.** Two engines on this PC and a stand-in lobby, with delay, jitter and loss added between them from
a fixed seed. The rollback engine already counts most of what is needed (`runtime/hle_rb_*`); it needs a report.

---

## 15. Installation and distribution

- **An install is a product, not a checkout.** Program folder (replaceable whole): engine, app, recompiler
  with its Python, pinned compiler. Data folder (the player's): `game/`, `settings.ini`, `mods/`, saves, logs,
  caches. An update never touches the data folder except through migrations with a version number.
- **Setup inside the app:** steps with keys, resumable, each emitting typed events (`start/step/progress/
  warning/error/end`, ids not text; totk `installer/events.py`). The same steps are `dev game` for developers.
- **Updates:** a manifest of content-addressed parts, signed with an offline key (Kalamar
  `docs/releasing.md:60-70`; Longshot's parts). The app downloads only changed parts, starts the new version
  once on trial and returns to the previous one if it does not come up (Kalamar `:91-110`). Before applying,
  it says whether game code must be rebuilt, from the game id.
- **Version:** `VERSION` at the root, compiled into engine and app, equal to the tag (checked in
  `release.yml`).
- **Channels:** stable and preview, a field of the manifest.
- **Old installs are converted by an update** ([0018](../adr/0018-an-update-converts-an-old-install.md); until 2026-12-31 this said "fresh installs
  only"). If we are released to upstream's players, Update in the launcher or in RecompLauncher carries them over: saves, mods and the
  extracted game stay where they are, the program and the compiled game are made new beside them, and the player is told first what takes how long and
  which settings are reset. In such an install the data folder is the install's own folder, with the program in one folder inside it.

---

## 16. Developer workflows

`dev setup`, `doctor`, `game`, `build`, `run`, `test`, `bench` and `clean` **exist** (`docs/dev/building.md`). `dev package`,
`dev run --pair`, `dev impact` and `work/local.toml` do not.

| The developer wants to | Runs | What happens |
|---|---|---|
| Start | `git clone …`, `dev doctor`, `dev setup` | Needs only Git and Python 3.12. Everything else is fetched, pinned, into `work/toolchain` |
| Set their environment | nothing | No PATH, no variables. `work/local.toml` holds optional choices (dump folder, default profile) |
| Generate game code | `dev game --from <dump folder>` | Extract, lift, compile, link the game library. Resumable. First time: tens of minutes; later: only changed chunks |
| Build the engine | `dev build engine` | Seconds (7.3 s clean, 0.4 s unchanged) |
| Build the app | `dev build app` | `dotnet build` |
| Build everything | `dev build` | Engine, app, contracts; says if the game library's id no longer matches |
| Change one subsystem | edit under `engine/net/`, `dev build engine`, `dev test tests/engine/net` | Only changed files and their users compile |
| Run | `dev run [--profile p2] [-- settings…]` | Own data folder per profile; local endpoints only |
| Run two players | `dev run --pair` | Two profiles, local lobby stand-in |
| Test | `dev test`, `dev test tests/engine/rollback`, `dev test --needs game` | One runner for Python, C and C# |
| Debug | `dev build engine --config dev`, then F5 in VS Code | Checked-in `.vscode/launch.json` starts the engine on `dev run`'s data; symbols on; `.clangd` gives navigation |
| Measure a change | `dev bench match`, `dev bench compare` | Numbers beside this PC's accepted baseline (section 14) |
| Make a release | `dev package` | `work/dist/<system>/` + manifest; refuses if generated game code is inside |

What happens when…

- **…one header changes:** Ninja recompiles exactly the sources whose last compile read it (6.3 s for
  the widest one). If it is one the game's code is compiled against (`recomp.h`, `module.h`, `hookable.h`, `game_dll.h`),
  the game id changes and `dev build` says the game library must be rebuilt.
- **…generated code is outdated:** `dev build` and the engine both see the id mismatch. `dev game` rebuilds the
  chunks whose keys changed. The engine refuses to load a stale library with a one-line reason.
- **…only UI code changes:** `dev build app`; engine and game untouched. In-game UI (`engine/ui/`): an engine
  build of seconds.
- **…the recompiler changes:** the generator's fingerprint changes → the game id changes; `dev game` regenerates;
  unchanged output files are not rewritten, so only chunks whose C really changed are recompiled;
  `dev impact` shows the count before starting.
- **…a setting is added:** one line in `engine/include/engine/settings.inc`; the accessor, the app's page entry and the
  documentation are generated.

---

## 17. Documentation and research

```
docs/
├── README.md            index by reader: players, contributors, operators
├── player/              install, playing, multiplayer, mods, linux, macos, troubleshooting
├── dev/                 building (exists), testing, releasing, adding a feature, adding a setting
├── architecture/        overview (this document, kept current) + one page per subsystem
├── adr/                 NNNN-title.md, status proposed/accepted/superseded
├── research/            YYYY-MM-DD-title.md; references.md (the seven projects, commits, licences)
└── reference/           generated: settings, command line, exit codes, interface
```

- `docs/STATUS.md` stays as the one page that says where the work stands.
- Generated reference replaces hand-kept lists (`dev/how-it-works.md`'s settings, `dev/test-runs.md`'s variables).
- **Three kinds of document, no more:** architecture pages written by hand, reference generated from the source, and a
  subsystem page where one is needed. A README in every folder is not one of them: it repeats what file names say and
  goes out of date first.
- Decision records of this architecture: 0007 independent successor; 0008 one build tool on Ninja; 0009 repository
  layout and dependency rules; 0010 settings table; 0011 a game complete without its launcher, and its services;
  0012 workspace, install and game id; 0013 lifetimes; 0014 performance measured against a baseline.
- Documents that describe the other product's service or upstream's processes (`ARENA.md`, `YUZU_*`) move to
  `research/` or go.

---

## 18. Diagrams

Products and artifacts:

```mermaid
flowchart TB
  dump[(Player's game dump)] --> recomp
  subgraph Repository
    contracts
    recomp
    engine
    app
    tools
  end
  recomp -- "generated C + objects" --> gamelib[Game library + id]
  engine --> exe[Engine program]
  contracts -- "settings.inc" --> engine
  contracts -- "schemas" --> app
  app --> desk[Desktop app]
  desk -- "launch file" --> exe
  exe -- "status / result files, exit code" --> desk
  exe -- "loads, checks id" --> gamelib
  desk -- HTTPS --> updates[(Updates)]
  exe -- HTTPS --> services[(Identity · Competitive · Profile)]
  exe -- UDP --> online[(Lobby · Relay · Peers)]
```

A frame and a match inside the engine:

```mermaid
sequenceDiagram
  participant Game as Game library
  participant Core as core/events
  participant RB as rollback
  participant F as game/competitive (a feature)
  participant App
  Game->>Core: frame hook
  Core->>RB: EV_FRAME
  RB->>RB: sync inputs, save / restore
  RB->>Core: EV_MATCH_END(result)
  Core->>F: EV_MATCH_END(result)
  F->>App: result file (atomic)
  F->>Core: request return to menu (not exit)
```

Build:

```mermaid
flowchart LR
  inv[tools/source_inventory.py] --> nj[build.ninja]
  def[engine/include/engine/settings.inc] --> gen[gen/*.c,h]
  gen --> nj
  tc[toolchain.toml] --> nj
  nj --> ninja((ninja)) --> objs[obj/ mirrored paths] --> exe[engine]
  ninja -. "deps log" .-> ninja
```

---

## 19. Replace entirely

| What | With |
|---|---|
| `recomp.py`'s compile/link path, `build_linux.py`, `build_mac.py`, `runtime_compile_check.py`, `wintest.py`'s source rule | `dev build` → Ninja |
| The file-name source rule | Source inventory by place (exists) |
| The one-program (no game library) build | Always-separate game library with id |
| `getenv` settings, `SettingCatalog.cs`, `SettingDefaults.cs`, the `config/*.txt` files | `engine/include/engine/settings.inc` and what is generated from it |
| Environment variables and log scraping between app and engine | Launch, status and result files per `INTERFACE.md` |
| `printf` logging | `log.h` |
| Scattered exits and start-by-name | Stages, events, `rt_exit` |
| `HLE_WRAP(address)` in C and `hooks.txt` | Named sites in `recomp/game/` |
| Install scripts, rebuild scripts, root start scripts, `launchers/` | The packaged app and `dev` |
| `OpenSmash.Launcher/` (WinForms), `tools/weblauncher/`, `tools/modmanager/ui` | `app/Desktop` |
| Whole-tree GitHub updates | Signed manifest with parts, behind `IUpdateSource` |
| Compiled-in service names | `endpoints.json` |
| Text-reading tests | Behaviour tests and repository checks |
| 13 workflows, 4 version files, 5 fetchers | 4, 1, 1 |
| `ssbu-recomp/` | Five files taken in; the rest removed |

## 20. Preserve

| What | Why |
|---|---|
| The lifter and its passes (`lift.py`, `a64.py`, `regcache.py`, `vcache.py`, `lift_simd.py`) | Correct on the whole game; determinism validated |
| Our own code compiler (`occ*.py`, `occ_opt.c`) and cold-code coverage | Cuts the player's build time; no reference has an equivalent |
| The compile ladder (`ladder.py`) | No single file can stop a player's build |
| Object and module keys (`objcache.py`, `modcache.py`) | Already content-based; made explicit, not rewritten |
| The game-library loader's checks (`host.c:2831-2905`) | Stronger than most references; gains the id |
| Rollback behaviour (`hle_rb_*`) | Works at 60 fps with no desyncs; reorganised along its seams, logic unchanged |
| Renderers' behaviour, shader translation and cache | Years of fixes; split by file, not rewritten |
| NEX, relay and hole-punching code | Works; goes behind `lobby.h` / `link.h` |
| File mods and Skyline plugin support | A differentiator |
| The Avalonia app and `OpenSmash.Core` logic | Working, with its own C# test projects |
| The formats code (`nca`, `nsz`, `nso`, `arc`, …) | Correct, self-contained |

---

## 21. Roadmap

Each phase ends with something measurable about the system it modernises. Order follows the dependencies:
the build must understand folders before files can move; files must move before boundaries can be enforced;
settings and the interface must exist before the app can drop its copies.

| Phase | Work | Done when |
|---|---|---|
| **A. Build foundation** (done, see below) | `dev` command; `toolchain.toml`; engine built by Ninja on all three systems; workspace folder; game library always separate, with id; `compile_commands.json`; benchmarks | Clean engine build under 15 s and unchanged under 1 s on the reference PC; one header change rebuilds only its users; engine and game library boot and play a match |
| **A2. Shaders** (next) | Preparation that is true, repeats nothing without need, and makes a missed pipeline cheap; Vulkan only. [Brief](../research/2026-12-30-phase-a2-shader-brief.md) | No late frame from a shader on a first-use route after "ready"; an update prepares only what is new |
| **B1. Engine source organisation** (done, see below) | `runtime/` → `engine/` subsystem folders, moves only, no logic; include rules checked; Direct3D 11 moved whole | The game id is unchanged or changed once, on purpose; benchmark within thresholds; no file-name rule in the engine build |
| **B2. Recompiler and tooling organisation** | `tools/` → `recomp/` and `tools/*`; explicit list of inputs per chunk; `dev impact` | A game build from the moved recompiler has the same generated C, byte for byte |
| **B3. Testing infrastructure** | Tests mirror the tree and declare needs; text-reading tests become behaviour tests or repository checks; C tests built by Ninja; `asan` and `werror` | `dev test` is the only runner; no test opens an engine source by path |
| **B4. Legacy consolidation and removal** | `build_linux.py`, `build_mac.py`, `recomp.py`'s engine link, `runtime_compile_check.py`; `ssbu-recomp/`; WinForms and web launchers; install scripts | One engine build, one launcher; what was removed is listed with what replaces it |
| **B5. Root cleanup and documentation** | Root scripts, `assets/`, `docs/{player,dev,architecture,adr,research,reference}` | Root as in section 6; no dead link in the documents (checked) |
| **C. Engine core** | Stages and `rt_exit`; lifetimes (section 8); events; `log.h`; settings table with generated accessors (migration tool for the 612 names); `diag/` | No `getenv`, raw print or direct exit outside the allowed folders (checks); a match begins and ends 20 times in one process with no growth; settings reference generated |
| **D. Boundaries** | Features (`FEATURE`, hook sets); rollback publishes events and knows no mode; `lobby.h`/`link.h`; `endpoints.json`; named patch sites | The competitive feature can be removed by deleting its folder and the engine still builds and plays; no address in code (check) |
| **E. Contracts and app** | `INTERFACE.md`, launch/status/result files; app moves to `app/`, reads generated schema; `IUpdateSource` in `app/Core`; C# tests consolidated | The app launches the engine with no environment variables of its own; integration tests use the same interface |
| **F. Split the giants** | `gpu_vk.c`, `hle_rb_core.c`, `gpu_menu.c`, `hle_rb_state.c`, `net_relay.c`, `host.c` along the seams of section 7; begin `platform.h` conversion per subsystem | Each file has one responsibility that its header states; a recorded match replays identically before and after each split |
| **G. Product** | Setup as steps with events; packaging; signed manifest updates; install/data folder model; conversion of old installs (0018); identity and naming; four CI workflows | A fresh PC goes from installer to menu with no script; an update replaces the program folder and keeps the data folder; a v0.6.7 install is carried over by Update, from our launcher and from RecompLauncher, and stopped at each step loses nothing |
| **H. One renderer** | Vulkan made the default on Windows, native on Linux; measured against Direct3D 11; Direct3D 11, DXVK and vkd3d removed | Every criterion of section 8's table; `gfx/d3d11/` gone |
| **I. The game on its own** | Session, identity, competitive, profile and news services in the engine; signing in stays in the app; screens in the game for queue, results, rating and leaderboards | After one sign-in in the app, the game queues, plays and queues again for longer than a ticket's life with no app running |
| **Later, separately decided** | Mod support as a goal of its own: Switch mods that just work, and native mods with a kit for their authors ([proposal](../research/2026-12-31-mod-support.md)); our own servers | — |

A, A2, B1 and C are strictly ordered. B2 to B5 follow B1 and are independent of one another, except that B4 needs B3's tests.
D and E can run side by side once C lands. F can start after B1 and continues in the background. H depends only on B1. I
needs C and D. Recompiler changes that alter the game id (named sites, phase D) are batched so players'
game code is rebuilt once.

### Phase C in parts (2026-12-31)

Phase C is five parts, each approved on its own:

| Part | Work | Done when |
|---|---|---|
| **C1. Start and stop** | Start-up as named stages in a fixed order, shutdown in reverse; `rt_exit(code, reason)` | The engine ends only through `rt_exit`, but for a list of exceptions with reasons; a check run with the tests |
| **C2. Events** | `engine/core/events.h`; the includes marked "events" | Features subscribe; core systems name none of them |
| **C3. Settings** | One table, generated accessors, the 612 names moved; each setting's old file and name in the table (0018) | No `getenv` outside the allowed folders; the reference is generated |
| **C4. Logs and diagnostics** | `log.h`, `diag/` | No raw print outside the allowed folders |
| **C5. Lifetimes** | Section 8, "Lifetimes" | A match begins and ends 20 times in one process with no growth and the same checksums |

C5 needs C2: a match's end is an event. It is likely the largest part: `rollback/` alone has about 600 variables that live until the program ends,
`net/` and `game/` about 250 more, and one that is missed is a desync in the next match.

#### C5's work on `rollback/`, in parts (2027-01-01)

Counted from the sources by a script that reads text, so roughly: 1,080 variables outside functions and 240 inside them. 110 of the latter are switches, read once, and stay.
The table has the rest, but for some 50 of the safe point and its hooks. Each part is approved, built and compared on its own.

| Part | Variables | Lives for |
|---|---|---|
| **1. What a fight counted**, for its report and the lines once a second | 150: 73 of them done, the rest are settings or belong to what parts 2 to 6 move | a fight |
| **2. What the two games found of each other**: hashes, resync, what a desync's report is made of | 65: 46 of them done, the rest are buffers, switches or belong to other parts | a fight; after a tie until the sudden death begins or none came |
| **3. The fight as it is played**: pads, pace, the last catch-up | 50: 34 of them done, the rest have a lock of their own or belong to other parts | a fight; after a tie until the sudden death begins or none came |
| **4. Before and after**: the wait for GO!, sudden death, a player gone, the results | 60, all done; the rest are switches or belong to part 5 | four stretches of a match, each its own: set-up to GO!, a fight to the next, a tie to its sudden death, a fight to the next set-up |
| **5. The match agreed on**: handshake, rules, panels, arena, the watcher | 120; 56 of them done in two pieces (13 in 5a, 43 in 5b), the rest stay outside: other threads read them, or they are the session's or the link's | a match, some the online session |
| **6. The states and the copy of memory** | 450 | the program (buffers, threads, locks); the rest a fight, or one save or load |
| Last, or left alone: the link, run-ahead, test tools, films | 270 | |

Part 1 as built:

- **`FightCounts` in `hle_rb_core.c`:** 69 counts in one structure. Nothing that decides how a fight goes on reads it, so a mistake in it is a wrong line in the log, not a desync. Its fields keep the variables' names,
  so that a change from upstream still finds them.
- **Two events,** `EV_FIGHT_START` and `EV_FIGHT_OVER`, raised by the rollback core's safe point; the second comes after the fight's report. The events of a match did not fit: `EV_MATCH_START`
  is not raised for a sudden death, and `EV_MATCH_END` is raised for online matches alone, before the report.
- **No `core/lifetime.h`.** One structure and two subscribers need none. Part 4 or 5, with a lifetime inside another, will show whether it is wanted.
- **Found by it:** the pad reads "in this fight", the saves held up by a thread, and the rollbacks from the wait for the display were never cleared: each line said the sum since the program's start.
- **Kept out on purpose:** `net_desyncs` and `net_resyncs`. The match's report reads them, which after an expected sudden death that does not come is written long after the fight's end. Part 2.

Part 2 as built (2027-01-01):

- **`FightFound` in `hle_rb_core.c`, its variable `FF`:** 46 variables in one structure, under their names. The resync, the hashes compared, and what a desync's report is made of. Unlike `FightCounts` it has a say in the
  fight: `net_resync` and `net_rollback` go by it. Not in it: `net_key0`, `net_got` and `net_low`, the fight as it is played (part 3), and `net_resync_deep`, a switch read once.
- **It begins where it began, in one place.** `found_begin`, at the net's first step of a fight, instead of a line for each and four functions. Not `EV_FIGHT_START`. The plan's reason, that messages may be taken in between,
  does not hold: in net mode a fight counts as one only once its match is set up, so that step is in the event's own safe point. It stays there because the fight's pads and buffers begin there too, and that is part 3.
- **It ends at `EV_FIGHT_OVER`, unless the match's report is still to come.** After a tie the structure stays; a sudden death clears it as it begins, as every fight does, and if none comes `sd_hold_end` does, after the report.
- **Nobody misses it between two fights.** The other game's messages are taken in a fight alone, so a late one is neither counted nor compared, then as now. Only `SSBU_RB_TEST_SPLIT`, a switch for tests, looks at
  `net_resyncs` outside one: it would hold the stick again if the logic frame of a loading or a results screen lay in its window.
- **The buffers stay the program's** (`net_final`, each player's `net_peer_check`, `in_recs`: 8 MB and more); the hashes are wiped as a fight begins. The structure is cleared in place: a guest thread's stack has no room for a copy.
- **What a match reports does not change.** With a sudden death it has the second fight's desyncs and hashes alone, as before (Known issues, `docs/STATUS.md`).
- **What is written between two fights is said:** one line as a fight begins, with how many bytes. In 20 matches with rollback and the three `pairs/` tests it was never said: nothing writes there.
- **Not checkable here, read in the code:** the match's report of an Online match, and the wait for a sudden death that does not come. The second is built alone in `tests/test_rb_fight_found.py`, with a made-up report.

Part 3 as built (2027-01-01):

- **`FightPlay` in `hle_rb_core.c`, its variable `PL`:** 34 variables in one structure, under their names. Where the fight began and how far it is (`net_key0`, `net_t0`, `net_low`, `net_done`, `we_sp_*`), the pads and who has
  them (`net_last_*`, `net_live_pad`, `early_key`, `net_acked_by`, `net_heard`, `net_sent_*`, `net_adv_*`), the wait for a player (`lw_*`, `net_arrived_ms`), the pace (`pace*`), and the catch-up under way (`catch_*`).
- **What it leaves, each for a reason:** the pad tape and the pause (`tape`, `rb_sampling`, `pz_*`: other threads write them under a lock of their own, and a fight already begins them); the input delay (`net_delay`:
  agreed for the match, part 5); the save spacing (`net_save_every`, `net_sp_*`: kept from fight to fight on purpose); the I/O barrier (`io_*`, `late_key`: other threads, its own lock); `pending_fast`, which the ring
  test uses too; and `net_got`, the program's buffer, wiped as a fight begins.
- **This part plays the fight, so nothing it does may change.** Part 2's state only judged the fight; this one decides which pad a frame gets and when a game waits. The proof is the same fights, line by line and
  hash by hash, before and after: `docs/STATUS.md` has the runs.
- **It begins in one function,** `play_begin`, beside `found_begin` at the net's first step of a fight. The step's own test of "a fight starts" is not touched.
- **It ends with `FightFound`, by the same rule:** at `EV_FIGHT_OVER`, or after a tie once the match's report is written, which reads `net_key0`. One function ends both (`fight_over`), one flag says both are kept.
- **At rest it is not all zeros.** `net_done` is 1 outside a fight: it is what keeps the fight's report from being written twice. `lw_p` is -1. They are written once (`play_rest`), so the structure is the same at rest before the
  first fight and between two. No other field's "nothing" differs from 0.
- **Who uses it outside a fight, read in the code:** on the game's thread nobody, but for the verdict and the reports in the fight's last frame, which come before the clear. Another thread's pad read can write `net_last_*` and
  `net_live_pad` in the moment between a fight's start and the net's first step; the beginning clears them, as before. The display's thread reads `net_key0` (`rb_online_match_now`), for a watched match that is being left alone,
  and that match is over by then or kept after a tie. Seven fields were not cleared as a fight began and are now (`net_last_key`, `net_sent_ms`, `lw_gap`, `we_sp_key`, `catch_from`, and the times of the last catch-up): each is
  written in the fight before it is read.
- **Early pad reads:** a fight's pad reads before the net's first step had gone one way in the first fight, and in every later one asked the last fight's pads. All go the first fight's way now, by the fight's number (`PL.fight`
  in `net_pad_for`), a sudden death's too. The line "pad read before
  the fight's first safe point" can be seen in every fight now, before only in a first one. It is in no log: not in the pairs' seven fights, nor in 40 matches. So no fight here needed the change; it is proven by a test built alone.
- **What is written between two fights is said:** one line as a fight begins. None was in any run.
- **Not checkable here, read in the code:** an Online match, three and more players, a game that leaves in the fight, the relay.

Part 4 as built (2027-01-02):

- **Four structures in `hle_rb_core.c`, not one,** as it is not one lifetime but four stretches of a match. 60 variables, under their names:

  | Structure, its variable | Holds | Begins | Is gone |
  |---|---|---|---|
  | `BeforeFight`, `BF` | the frames from a set-up to GO!, counted and stepped with the other games: `pre_*`, `ready_from`, `all_ready`, `sm_pre_*`, `dcd_pre_on`, the keep-alive's `last`, the settle wait's three counts | `net_pre_reset`, at a set-up and as a tie's hold begins | once the fight has begun and said its GO! line, or when a hold ends with no fight (`before_over`) |
  | `LostPlayers`, `LO` | who is gone from the fight, and since when: `net_gone_*`, `net_pads_heard_ms`, `net_self_cut`, `net_fight_t0`, `net_pre_left*`, `net_left_heard_*` | `net_gone_reset`, as a fight begins, a sudden death too | with the next fight's beginning: the penalty, the match's report, the arena's verdict and the quit watch read it after the fight |
  | `TieHold`, `TH` | the wait for a sudden death: `sd_*` | `sd_hold_arm` | with the sudden death's first line (`sd_hold_fight`), or when none came (`sd_hold_end`) |
  | `AfterFight`, `AF` | the results, and the A and B passed between the games: `net_results*`, `net_menu_*`, `menu_heard_ms`, and what was `static` inside `net_results_frame` and `results_skip` | `after_begin`, at the first frame after a fight, by one copy of the fight's number | at the next set-up (`after_clear`) |

- **Each is cleared whole,** in one function, and is all zeros at rest. What was cleared nowhere before is cleared with the rest: five of `pre_*`, the keep-alive's clock, the settle wait's counts, `net_left_heard_*`, and the last A seen on the results.
- **What can be noticed:** a fight with no set-up of its own no longer says the last match's "GO! at frame", nor sends the others its "at GO!". The settle wait's line (`SSBU_RB_NET_SETTLE_MS`, off) counts since the set-up, not since the start.
- **Two flags are promises to others,** a state map asked for (`sm_pre_armed`) and pages kept committed (`dcd_pre_on`). The fight takes both over before `before_over` runs, and ends them; with no fight `sm_pre_reset` and `dcd_pre_drop` take them back.
- **`pre_left` is handed over:** who gave up on this game while it loaded is copied to `LostPlayers` as the fight begins, and read there by the first check of who is gone.
- **`sd_lf0` is given to the beginning:** `sd_hold_begin` finds the frame the fight ended at, `sd_hold_arm` gets it. A fight that is no tie leaves `TieHold` alone.
- **What the pad threads read** (`net_results`, `net_menu_*`) is written with `Interlocked*` in the clear too, `net_results` first. The plain clear begins behind them.
- **What is written to one at rest is said,** in one line as its use begins (`rest_look`): for `BeforeFight`, `TieHold` and `AfterFight`. `LostPlayers` is never at rest: a LEFT comes after a fight too. With `SSBU_RB_PRE_BARRIER` (research, off) a READY that comes before this game's own set-up would be said.
- **What differs from the plan:**
  - `BeforeFight` has one field more, `begun`: a set-up given up for another is no writing at rest. `LostPlayers` has one more, `net_pre_left`. `AfterFight` has two fewer: the second copy of the fight's number, and `rm_last`, which nothing read.
  - A hold that ends with no fight turns the state map off at once. Before, with `SSBU_RB_SHADOW_DROP=0`, it stayed on until the next set-up.
  - Offline, run-ahead uses `sm_pre_*` for its own frames before a fight, and nothing ends them there, as before. Ending them as its fight begins could ask for the state map again in the menus, where its frames before a fight go on after one.
- **What stays outside, each for a reason:** the switches read once (`sm_pre`, `pre_hold`, `pre_hold_max_ms`, `barrier`, `popup_ms`, `sm_wait`, the test's stall, the symbols' addresses); `net_countdown`, which the pad threads read at every read; `net_gone_last_check`, kept from fight to fight on purpose when `SSBU_RB_WAIT_NOTE` is off; `net_armed`, `net_armed_at`, `net_leftover` and `net_panel0`, the match agreed on (part 5); `rb_kept_path` and the box's text, the program's.
- **Nothing of a fight changes** but its first frame (the GO! line, the handing over). The runs: `docs/STATUS.md`. They were made in two sets, to iterate faster: a quick one after each commit, and a full one once when the part was whole.
- **A piece before it, tests alone:** `pairs/one-leaves` (one game is closed in the fight) and `pairs/slow-loading` (one game is held before it), played on the engine before the part and after each step.
- **Read in the code, not played:** the four functions that take a message around a fight (`net_pre_take`, `net_ready_take`, `net_left_take`, `net_menu_take`) run on the game's thread alone. A stale LEFT could not reach the verdict on a Quickplay opponent's quit before either: it takes only one from the fight's last two seconds and within 30 frames of its end.
- **A sudden death with a lost player was wrong, and was mended after the part, as a piece of its own:** both records of who is gone began anew with it (`net_gone_after`, and `rbn_gone` in `hle_rb_net.c`), so the lost player counted as never heard from. The game stood still for 30 s at the sudden death's first frame, then wrote a second report and showed a second box. Now `net_gone_reset` is told that it is the same match: who was gone stays gone (`net_lost_before`), and `rb_net` is told as its record begins. `pairs/sudden-death-alone` plays it.
- **`core/lifetime.h`: still not.** These four stretches end by being taken over (the fight takes the copy and the state map, the report reads what a tie left), which `SCOPE` and `IN_SCOPE` do not say. What is missing is smaller and belongs to part 5: the rollback core has no one place where a match ends. It ends in `net_results_frame` (three ways), in `sd_hold_end`, and at the next set-up. Part 5 makes that place, and the ends of part 4 move to it.
- **Not checkable here:** the results of an Online match and their countdown, a Quickplay opponent's quit, three and more players, a tie in rules without sudden death. The results and such a tie were built alone (`tests/test_rb_around_fight.py`).

Part 5 as planned (2027-01-02, approved by the owner the same day; both pieces are built, and differ in places: "Part 5a as built" and "Part 5b as built", below):

- **It is two pieces, by what can be played here.** A development build never touches the official lobby, so nothing of an Online match (Quickplay, an arena, a room, a watcher) is played by any test. A match between two games directly is
  played by all six `pairs/` tests. So the piece that a played test reaches gets a move and a logic commit as every part before, and the piece that none reaches is moved only.

  | Piece | Structures | Variables | Commits | Proof |
  |---|---|---|---|---|
  | **5a. The set-up, and where a match ends** | `MatchSetUp` (`MU`) | about 30 | move, then logic | the script's comparison, `pairs/`, the 20 matches, the benchmarks |
  | **5b. What the games agreed, and the Online match** | `Handshake` (`HS`), `OnlineMatch` (`OM`), `Watched` (`WA`) | about 65 | move only | the script's comparison, the test files built alone, the same `pairs/` runs |

- **The structures, under the variables' own names:**

  | Structure | Holds | Begins today | Is gone today |
  |---|---|---|---|
  | `MatchSetUp`, `MU` | what one set-up left for its match: `net_armed`, `net_armed_at`, `net_leftover`, `net_panel0`, `record_caller`, each game's choice (`ch_*`), the host's rules (`rules_*`), the set-up said to the other game (`su_*`), the name tags given (`tag_given`, `tag_kept`, `tag_nkept`, `tag_mine_slot`) | piece by piece in `record_before_steps`, at player 1's record | in five places: after the fight's report, in `online_forget`, at the next set-up, and for the tags at the fight's end and the results' end |
  | `Handshake`, `HS` | who the games are to each other and what they agreed: `hs_*` (15), `net_delay_how`, `path_*`, `peer_runs`, `comp_refused` | `net_hello`, `net_join` | **directly: never.** The seed and the input delay are agreed once and stay for every match of the program's run. Online: `online_forget` |
  | `OnlineMatch`, `OM` | a match of the Online mode: `online_match`, `online_lw`, `online_agreed_ms`, `online_reported*`, `online_arena_decided`, `online_hdr*`, `online_panel`, `online_rec*`, `ring_*`, `online_peer_ip`, `online_own_pad`, `online_mods*` | `online_setup_try` | `online_restore` (the fight's end) and `online_forget` (the results' end), each a part of it |
  | `Watched`, `WA` | a match watched: `net_watching`, `watch_*` | `online_watch` | `online_forget` |

- **5a's logic: one place where a match ends, in two steps,** as a match ends twice:
  - **`match_decided(why)`:** its last fight is over and no sudden death follows. Today that is written twice, in another order each time: in the safe point when a fight ends with no tie, and in `sd_hold_end`. Both give the game's own set-up back and
    report the match (`online_restore`), tell the others that this game's pads end (`net_left_send`), take the other players' name tags out (`tag_restore`), and let the fight's structures go. One function does it, in the safe point's order.
  - **`match_left(why)`:** the results are over, the scene is gone, a new match is set up, or a fight comes with no set-up of its own. Today: three ways in `net_results_frame`, one in `fight_on`, and the next set-up. It clears `AfterFight`
    and `MatchSetUp`, and for an Online match forgets the players (`online_forget`). `net_armed = 0`, written beside three of the calls today, goes into it.
  - `MatchSetUp` begins whole at player 1's record of a set-up, and a line says if something wrote to it at rest, as in part 4.
  - The ends of part 4 move to these two: `fight_clear` after a tie and `before_over` to `match_decided`, `after_clear` to `match_left`.
- **What must not change, and how it is seen:** the fights, line by line and hash by hash, in the six `pairs/` tests and the 20 matches; the order of the lines at a fight's end in the log; the benchmark fight byte for byte.
  What may change and is to be said: the order of the four steps after a tie that no sudden death follows, which becomes the safe point's.
- **5b is a move and no more,** because its logic could only be read. A structure that is cleared wrongly there is a Quickplay match that does not start or a report the lobby refuses, and no run here would show it.
  `online_forget` keeps its lines as they are, with the structures' names in front. Its logic waits for something that can play an Online match: a stand-in for the lobby in `pairs/`, or the test build between two people.
- **What stays outside, each for a reason:**
  - `MS`, what was seen of the match for its report: a structure already, with a beginning (`ms_fight_start`) and an end (`rb_match_take`). The game's own netcode uses it too (`ms_gn`), outside any rollback match.
  - The quit watch (`quit_*`, 16): its own lock, a thread of its own, and a hook in the game. It outlives the match on purpose.
  - What this game says to the lobby between matches (`online_up`, `online_left`, `here_*`, `online_here`'s clocks): the Online session's, not a match's.
  - `net_local`, `net_n`, `net_pending`, `net_mode`, `net_online`, the ports, `ping_hist`: the link's. Last, with the link, as the table above says.
  - `net_delay`: read by the fight at every frame and by other files; it is agreed by the handshake but changed in the fight (`path_trip`). It stays a variable, and `HS` says who sets it.
  - `net_countdown` (the pad threads read it), `net_gone_last_check`, `rb_kept_path`, the switches read once, the buffers (`online_rec`, `online_panel` stay in `OM` as they are small; `net_hello`'s packet buffer and `tag_find`'s table stay the program's).
- **To read before building, as the plan may be wrong there:**
  - Whether `tag_restore` may run once in `match_decided` and again in `match_left` as today (it is called at four places; the second call finds nothing).
  - The block after `net_report` that forgets the choices and the rules: it runs after every fight, a tied one too. If a sudden death never reads them it can move to `match_decided`; if not it stays and the plan says so.
  - `online_restore` is reached with `online_match` already 0 after a room's match (`online_lw`): `match_decided` must not depend on it.
  - A fight with no set-up of its own in a direct match (`net_armed` stays 1 from the set-up before): which end it has today.
- **A question found by the inventory, not part of this part:** directly, the match seed is agreed once and every later match of the run has the same one. `pairs/three-matches` plays that. Whether three matches should have three seeds is the owner's to decide; part 5 keeps it.
- **The checks,** in the two sets of part 4. Quick, after each commit: the move compared by script, the part's new test file (`tests/test_rb_match_ends.py`), the test files of the folder, the benchmark fight byte for byte with no late frame,
  and `pairs/three-matches` (three matches, so two ends of each kind) with `pairs/sudden-death`. Full, once when 5a and 5b are both in: all of `pairs/`, the 20 matches, the rollback benchmark and `dev bench compare`, Linux in a container.
- **`core/lifetime.h`:** decided after 5a. If `match_decided` and `match_left` are all that a match's end needs, it stays unwritten and the ADR says why.
- **Not checkable here, and so read only:** every line of 5b; in 5a an Online match's results and the rematch with no set-up of its own.

Part 5a as built (2027-01-02):

- **`MatchSetUp` in `hle_rb_core.c`, its variable `MU`:** 13 variables in one structure, under their names, where the plan had 22. `net_leftover`, `net_panel0`, this game's own choice (`ch_mine`, `ch_have_mine`), `rules_note`, the set-up said to the other
  game (`su_*`), and the name tags given (`tag_given`, `tag_kept`, `tag_nkept`, `tag_mine_slot`). All of it is the game's own thread's. It begins whole in one function (`set_up_begin`), is all zeros at rest, and a line says if something wrote to it there.
- **What stays outside, each for a reason:**
  - `ch_peer`, `ch_have_peer`, `rules_blob`, `rules_id`, `rules_have`, `rules_chunks`: **the plan was wrong here.** They are not what this game's set-up left but what the other games say of theirs, and that comes first when the other game is ahead: in
    `pairs/three-matches` the joiner has the host's rules and choice 15 lines of the log before its own set-up. Cleared at the set-up they would be lost, asked for again and waited for. Their life goes from one fight's report to the next one's, where they are
    forgotten in one block, and in `online_forget`. A structure of their own fits 5b. `rb_slot_remote_gc` also reads the first two for the controllers, on another thread.
  - `net_armed` and `net_armed_at`: the pad threads and the overlay's thread read them. `match_left` turns `net_armed` off, and a record of a match's set-up turns it on, nothing else.
  - `record_caller`: it belongs to each record, whoever builds it, offline too.
- **`match_decided(why)`: the last fight is over and no sudden death follows.** `online_restore`, `net_left_send` in net mode, `tag_restore`, and after a tie `fight_clear` and `before_over`. Called in the safe point and in `sd_hold_end`, which keeps what is the hold's own: the tie, the
  countdown, the pages, its line, and the copy of memory given back.
- **`match_left(why)`: nothing of the match is wanted any more.** `after_clear`, the set-up's end with its tags put back first (`set_up_over`: `MU` holds their copies), `online_forget`, `net_armed = 0`. Called at four places: Online when the results are over, when the scene is gone or two minutes have passed, and
  when a fight comes with no set-up; and always at the next set-up.
- **A direct match is left at the next set-up alone.** The plan had "the results are over" for every match. Directly, and through a relay, `net_armed` stays on after them today: the results are still watched for 15 s, and a fight with no set-up of its own would still be rollback's. Leaving there would
  change both, so it does not.
- **The order after a tie that no sudden death follows,** the one order that changed:

  | | 1 | 2 | 3 | 4 | 5 |
  |---|---|---|---|---|---|
  | Before | the match's report and the game's set-up back | the fight's structures go | LEFT to the others | the name tags back | the frames before a fight end (the state map off) |
  | Now | the match's report and the game's set-up back | LEFT to the others | the name tags back | the fight's structures go | the frames before a fight end (the state map off) |

  Before and after these steps nothing moved. No step reads what another one clears.
- **What else moved, all of it outside a fight:**
  - In the safe point LEFT and the name tags go out two calls earlier than before: `match_decided` stands where `online_restore` did, ahead of the state map's end and run-ahead's. So an Online match's report and its set-up come at the same moment as before, which no test here plays, and what moved is what a direct
    match plays. It may move: LEFT only reads the logic frame and sends, run-ahead is never on in net mode, and a write to a page the state map holds opens that page (`sm_fault`), as it did for `online_restore`'s own writes there. After a tie the tags went back with the map on already.
  - At a new set-up the last match is left before the other game is asked for rollback, not after it. So a set-up given up is cleaned up even if the next one is refused: before, the friend's name tags stayed in this PC's list then.
  - This game's own choice from a set-up given up is forgotten before the waits for the seed and the rules, not after them: in between it could be sent to a game that asked.
  - What the other game said of its set-up (`su_peer`, `su_colours`) is cleared before those waits too, where it was after them. **Nothing comes of it, in the log either:** both are written by `setup_heard` alone, and that is called at the other player's own panel, after the waits. What can be heard in the waits is the
    choice itself (`ch_peer`), which stays outside and was not cleared there before.
  - `AfterFight` is at rest once an Online match is left, not only at the next set-up. `online_forget` is called for a new set-up by `match_left`, no longer in `online_setup_try`.
- **The four questions the plan left to read:**
  - `tag_restore` may run in both ends. The second finds nothing; it is there for a set-up that never had its fight. The call as the results end is gone: no tag can be out by then.
  - The block after `net_report` **stays where it is.** A sudden death does read one thing of it: the other player's controller (`rb_slot_remote_gc` reads `ch_have_peer` at any moment). See what was found, below.
  - `match_decided` does not ask whether the match is Online. After a room's match `online_match` is 0 and `online_restore` has done its part.
  - A direct fight with no set-up of its own has no end of its own. It is played with rollback on the last match's set-up, as before.
- **Found wrong by the played test, and mended before this was written:** `fight_kept` ("a tie left its fight for the report") stayed 1 through the sudden death itself. Nothing minded before. `match_decided` goes by it, so the sudden death's fight was gone before its own report was written, in both games.
  `pairs/sudden-death` failed on it ("1 fights' reports for 2 fights"); the test built alone had taken for granted that it was 0. It is 0 now once the sudden death begins (`found_begin`), and `tests/test_rb_fight_found.py` has the case.
- **Found in the code, not part of this piece:** the other player's GameCube controller is forgotten after every fight, so in the sudden death and on the results this PC takes it for a Pro Controller, while on its own PC it stays a GameCube controller. Whether the sudden death comes apart by it was not played.
- **`core/lifetime.h`: still not.** The two ends are all that a match's end needed.
- **Read only:** every Online line of this piece, a match through a relay, the tags of a real save, a rematch with no set-up. They are built alone in `tests/test_rb_match_ends.py`.

Part 5b as built (2027-01-02):

- **A move and nothing else.** 43 variables of `hle_rb_core.c` are in three structures, under their names, where the plan had about 65. With the structures' names taken off, only declarations and comments differ. No line changed its place, no clear was gathered,
  and `online_forget` and `online_restore` do what they did, line by line.

  | Structure, its variable | Variables | Holds |
  |---|---|---|
  | `Handshake`, `HS` | 22 | the seed and who has it (`hs_seed`, `hs_agreed`, `hs_agreed_by`), the other games (`hs_join_id`, `hs_slot_id`, `hs_heard_ms`, `hs_peer_cost`, `peer_runs`, `comp_refused`), the round trips (`hs_delay_ready`, `hs_peer_t*`, `hs_rtt_*`) and the way they go (`path_*`) |
  | `OnlineMatch`, `OM` | 18 | what the game set up, to be put back (`online_hdr*`, `online_panel`, `online_rec*`, `ring_*`), what is said of the match to the lobby (`online_lw`, `online_agreed_ms`, `online_reported*`, `online_arena_decided`), the two games' mods (`online_mods*`) |
  | `Watched`, `WA` | 3 | `watch_host`, `watch_key`, `watch_fight` |

- **Where each begins and where each part of it is cleared** is in the comment above it. In short: `HS` has no end in a direct match or a relay's, and Online ends in `online_forget` but for eleven fields that stay. `OM` ends in two halves, `online_restore` and `online_forget`, and ten of its fields nothing clears: the next match writes over them.
  Of `WA`, `online_forget` clears `watch_fight`.
- **Whoever clears them whole one day must know three things:**
  - `hs_join_id` and `path_losses_seen` outlive a match on purpose: by the first the host knows a joiner again, and the second is a place in a count of `net_relay.c` that never goes back.
  - A room's match keeps `ring_on` and `online_hdr_rb_have` at its fight's end; its results run on rollback's set-up.
  - `online_reported_path` is used in direct matches too, and a set-up that looks for the other player at another address carries `ring_on` over an `online_forget`.
- **What stays outside, each for a reason:**
  - Another thread reads it: `net_delay_how` (the overlay, `rb_net_ping_view`), `online_match` (the vsync thread, `rb_online_match_now`; and whoever asks the time, `rb_net_fixed_clock`), `watch_cut` (the vsync thread), `net_watching` (any pad read, `net_early_send`),
    `online_own_pad` (the pad threads, `rb_slot_phys`), `online_peer_ip` (the quit watch's thread, and it outlives the match there).
  - **`ch_peer`, `ch_have_peer` and `rules_*` get no structure of their own.** 5a thought that one would fit. But the first two are read by another thread (`rb_slot_remote_gc`, for the kind of controller) and would stay outside, so the six, which are forgotten in one block, would be split. And on the host `rules_*` are not what
    another game said: they are its own rules, read at its set-up. Once the other player's kind of controller is kept by itself, which the known issue about it asks for anyway, the six are the game's own thread's and the structure can be made.
- **Seen in a run:** the record builder, the two functions of the game that an arena's match hooks (`0x7101789230`, `0x7101ee9990`, the one that builds the VS screen) and the fight's safe point are on one thread, in a fight against the loop's bot. So `ring_*` are that thread's alone.
- **Read only:** every line that an Online match, an arena or a watcher runs. The Online step, which asks for `online_reported` and `online_arena_decided`, is taken for the game's own thread, as the code around it does; no run here shows it.
- **Found in the code, not part of this piece, left as it is** (when each is mended: "To decide" in `docs/STATUS.md`):
  - A joiner that takes a slot given up is not measured: `net_forget_player` forgets that all agreed, and that player's trips, but `hs_delay_ready` stays, so the input delay is still the one chosen for who was there before.
  - With three or more players `path_trip` puts every player's round trips into one ring, and compares their median with one player's trip.
  - A watcher's match sets no `online_reported` (`online_report_match` returns before it). If the arena scene's own end is not taken, or `SSBU_RB_ARENA_END=0`, "over" is asked, and the watcher would report the match to the lobby as one of the game's own netcode.
- **Part 5 is whole with it:** 56 variables in four structures. What is left of its logic, one clear for an Online match, waits for something that can play one.

### Played tests, before the rest of C5 (accepted 2027-01-01; T1 to T3 built, [how to use it](../dev/played-tests.md))

B3's part that plays the game, taken early: C5's large part is checked by playing many matches after each step. Each part is approved on its own.

| Part | Work | Done when |
|---|---|---|
| **T1. The runner** | One command, presses that follow the screen's name, the list of gaps; a first file for `menus/`, for `whole/` and for `fights/` (C5's 20 matches) | The three pass, the 20 matches with rollback off and on, with no run lost in the menus; a menu file that asks for a shortcut is refused; the seven tools' own presses are gone |
| **T2. Straight to Smash** | The engine asks for the Smash sequence after start-up | No title and no main menu in a fight test; the same match by hand and by the shortcut is the same line by line |
| **T3. Straight to the fight** | No select screens between matches (the results are pressed through: they belong to a match's end) | Time outside the fights under half of today's 39 %: **missed, it is 25 %** (20 matches with rollback, speed 4), nearly all of it the results screens; no fighter loaded that does not play; the same comparison passes |
| **T4. The fight again** | The fight's first frame from a saved state | The same fight begins again in under a second, the same line by line |

| **T5. Two games** (built 2027-01-01, before part 2 of `rollback/`) | A kind `pairs/`: two games on this PC play a rollback match with each other over the direct link on 127.0.0.1, bots on the pads, a slow link made up (`SSBU_NET_SIM`) so that rollbacks happen. No lobby, no relay, no server | `dev play-test pairs/three-matches` passes: the two games' fights are the same line by line, neither reports a desync or refuses a rollback, each writes its fight's report, three matches follow one another, both close, nothing is left running. A fault put in on purpose makes it fail |

T4 is wanted when a fight itself is worked on. T5 comes before the rest of C5's work on `rollback/`: parts 2 to 5 there
hold what one game knows of the other, and the loop mode has no other game. It is the one test that starts two games;
what it measures of speed or memory of a frame counts for nothing, the two share the processor and the card. It does
not cover the relay, a lobby, a room entered by its code, or the game's Online mode, which needs the official servers
and is never started from here. Recorded menu tests and pictures of our own menu come later, as needed.

T5 as built (`tools/build/pair.py`), where it differs from what was thought:

- **Through the menus, not by the shortcut.** In net mode the handshake reads from the select screen's panels who this game's player is, before the shortcut has filled them, and both games wait for the other for good.
  A change of the engine could mend that; none was made.
- **What is compared is the final hashes,** which the engine writes at each fight's end for the frames that ran on real pads (`build/rb_net_<n>.txt`), not `SSBU_FIGHT_HASH`'s lines: those count a frame run again as
  one more, and each game runs others again. A frame run again in the middle of a catch-up has no hash, so 62 to 73 % of the frames are in both, with no gap over 7.
- **The input delay is fixed at 1.** The one the handshake takes for 60 ms, 5 frames, hides the lag: 0 and 1 rollbacks in a minute.
- **Another seed in one game is no fault:** the handshake gives both the host's. The fault on purpose is `SSBU_RB_TEST_SPLIT` with `SSBU_RB_TEST_SPLIT_KEEP=1`, which the engine has for it.
- **`pairs/sudden-death`** came with it: two calm bots tie, and the sudden death is a second fight of the same match in both games.
- **`pairs/split-and-resync`,** asked for by the owner as the "before" of part 2: the games are split on purpose in each fight and a resync joins them again.

### Phase A as built

- **Exists:** everything in its row, plus `.vscode/` tasks and launch, a CI workflow for three systems, a completed-save
  helper so that runs start in the game and not in its unlock screens.
- **Differs from the plan:** the old engine builds are **not deleted**. Packaging, the installers and the updater still
  call them, and the Linux and macOS flags are read from them; they go in B4 with their callers.
- **Later than planned:** `asan` and `werror` (B3), `dev impact` (B2), `dev package` (G).
- **Not verified:** listed in the phase A record; above all macOS, which has never been built with it.

### Taken early from B5 (2026-12-31)

- **Root:** section 7's scripts are removed, before their replacement in phase G: nothing is released from this branch until then. What the app
  starts on Linux and macOS is in `tools/linux/` and `tools/mac/`. Left: `online_server.txt`, `requirements.txt`, `recomplauncher*`.
- **`launchers/`** is removed. **`docs/`** is sorted; `docs/reference/` holds two written pages until the generated ones exist.

### Phase B1 as built

- **Exists:** `engine/` with section 6's folders and nothing loose at its top. Which system's program a source is in, its
  processor flags, and which changes make a player's build stale all follow from its folder (`tools/source_inventory.py`),
  in every build. `tools/repo/includes.py` checks section 6's directions; the tests run it.
- **Folders section 6 does not have,** each for a reason the build needs: `posix/` (what Linux and macOS share), `gfx/win32/`
  (the window, overlay and write watch, which Linux has through its Win32 layer and macOS does not), `cpu/x86_64/` (compiled
  for the plain processor), and a system's folder inside a subsystem (`diag/linux/`, `input/macos/`).
- **Simpler than section 6:** `sdk/` is one folder until an area of it has several files; `game/` has a folder only for a feature of
  several files; `net/link/` waits for `net_relay.c` to be split. Nothing was renamed and nothing split (phase F).
- **Its own rule:** `mods/` may use `loader/` and `sdk/`. Section 6's drawing does not say.
- **Not clean yet:** 78 of the engine's 445 includes went the wrong way (66 since C2). They are in `tools/repo/include_breaks.txt`, in batches, with the phase
  that ends each.
- **The game id changed once,** because the recompiler and the interface headers named the engine's folder; they no longer do.

### Phase C1 as built

- **Exists:** the stages, `rt_exit`, the check. 69 places ended the program or put another in its place, and 9 exit handlers ran at some ends; 22 are left, all listed.
- **Changed for players:** closing the window, Quit, a restart and the game's own exit do the same now: shaders saved, the session's summary
  written, the lobby told, the router's port given back. Out of memory in the online session is a stop with its reason (code 3), not a crash.
- **Left as it was:** what runs before `main` (about ten constructors, one of which reads settings: C3), and the other programs in the same file
  (`--warm-shaders`, `--write-dump`, `--drawing-card`, `--game-library`), which return from `main`.
- **Not covered by a time limit:** Windows' own end of the process, which tells every library.
- **The list of includes that go the wrong way did not get shorter:** `host.c` still reads the picture and the pads for code that phase F moves out.

### Phase C2 as built

- **Exists:** the events, `play_state.h` and the check. No file outside `game/` names anything in `game/`: not by an include, not by a declaration of its own.
- **Not made:** `EV_PEER_LEFT`, `EV_DESYNC` and `EV_SETTINGS_CHANGED` have no listener today, so nothing raises them. Each comes with its first one.
- **What the includes marked "events" turned out to be:** those to `game/` are gone, and the notices are events. The other 46 are no announcements:
  the renderer draws the menu, the window gives it keys, and settings or states are read from beside. C3 (settings) and F (the split of the large
  files) end those; `include_breaks.txt` says which.
- **Moved for it:** `net_nex_ranked.c` to `net/nex/` (it is the game's own online protocol, no feature), `perf_fight.h` and `fixed_seed.h` to `core/`.
- **Left:** rollback's handshake still says "competitive" in its messages and in the name of one field. It compares a number and knows no rule.
- **Changed in the log:** two lines about a match's start and its report begin with `[results]`, not `[rb]`.

### Phase C3 as built

**The switches (first half)**

- **Exists:** the table, with 671 switches and 40 saved settings; `engine/include/engine/setting.h`, through which the engine reads the switches; the check
  `tools/repo/settings.py`, run by the tests; the generated page [`../reference/settings.md`](../reference/settings.md). A switch without a row does not compile.
- **The table is in the engine, not in `contracts/`.** C reads it as it is, so no step generates code for the engine. `platform/` asks
  too, which is why it is in `include/`. The app's whole schema, with its texts and choices, comes from it in phase E.
- **Names are as they were** (`SSBU_RENDERER`, not `video.renderer`). Tests, scripts and the app keep working, and a merge from upstream is converted by `--convert`.
- **Left, small:** `dev` switches still work in a release build; the 229 names that nothing outside the engine mentions are kept.

**One `config/settings.ini` (second half)**

- **It holds only what the player set.** A setting without a line is at its default, so a default can change later, and no default is written in two places. The
  first launcher start writes `server = auto`, so the file is there from then on.
- **Everything reads and writes it the same way:** the engine (`core/saved.h`), the app (`OpenSmash.Core/SavedSettings.cs`), the Python scripts and the web launcher
  (`tools/saved_settings.py`), the start scripts of Linux and macOS, and the Windows installer for the online name. The app's and the scripts' names, old places
  and defaults are generated from the table. A change touches only its own line. Everything after the `=` is the value, so a name may have a `#` in it.
- **Old files are carried over once,** by whoever changes or starts something first: the game's start, or the first change in a launcher or script. They then lie in
  `config/old/`. Until then they are read where they are; if `settings.ini` cannot be written, they go on being read. An older OpenSmash does not read
  `settings.ini`: going back to one means putting `config/old/` back, which phase G's way back (0018) has to do.
- **Stays a file of its own:** `controllers.ini` (its own sections, written by both), `launcher.ini` (what only the launcher remembers), `server_region_auto.txt` (a measurement,
  not a setting), the app's own on/off files, and `online_server.txt` in the install's folder: the lobby a download comes with, used while none is set.
- **Not carried over:** values of `display.ini` that are the default (the game wrote that file full of them, so they are no choice of the player's), `runahead`, which was not read any more, and `renderer_menu`, whose value became `renderer`'s where an old launcher had overwritten it.
- **Left:** `tools/launcher.ps1`, the PowerShell window nothing starts any more, still writes the old files; it goes in B4. The launch file and `scope` are phase E's.

### Phase C4 as built

**The log (first half)**

- **Exists:** `engine/include/engine/log.h` and its tags, `log_tags.inc` (100); the sink, `engine/core/log.c`; the check `tools/repo/log.py`, run by the tests. A tag without a
  row does not compile. What may still print by itself (`--yuzu-client-check`, the graphics card's question in a process of its own, what is said before the log is
  there, a profile with no file) is in `tools/repo/log_raw.txt`, each with its reason.
- **The words did not change.** The app, the scripts and the tests read the log by its words until phase E gives them files of their own. So the engine does not open `play.log`
  itself either: whoever starts the game still says where its output goes.
- **One way out, one write to a line.** Everything goes to standard error at once. Half of it used to go to standard output, which was written out once a second: lines
  were out of order, and a game that was killed lost its last second.
- **The last 4 MB are kept in memory,** with the time of each line. A crash's report, and the one of a game that stopped itself, ends with the last 200 lines; the rollback's report takes its own from there
  (it had a memory of its own). If the thread that crashed was inside the log, the report says none and is written all the same. A freeze's report has a writer of its own (`debug_watchdog.c`) and no such lines yet.
- **Names in those reports:** a pre-release hid names only in lines that begin with their tag, and a report's lines begin with the time. So a name in a
  rollback report was not hidden before this. It is now (`BetaClean.cs`).
- **Levels:** an error or a warning where the words said so when they were converted; nearly all is information, as before. `SSBU_LOG_LEVELS` sets them. The many switches that turn on
  a part's details (`SSBU_RB_LOG`, `SSBU_NET_LOG`) stay.

**`diag/` (second half)**

- **Moved as it was:** the crash handlers of the three systems, their reports, the minidumps, the stack walks the freeze report and the `[status]` lines read, `rt_fatal`, and the
  crash on purpose are in `engine/diag/crash.c`. Compared by line with what was in `core/host.c`: four names changed (`rt_phase`, `rt_guest_of`, `rt_guest_of_frame`, `rt_marks_fault`: two files use
  them now), no other line of code. `host.c` has 2,290 lines left of 3,260.
- **The line between the two** is `engine/core/crash.h`: the start calls the stage "crash reports" and `--write-dump`; the crash handler asks the loader which guest function a host
  address is in, what the start is at, and whether a fault is the store marks' own. `core/` no longer includes anything of `diag/`.
- **Stays in `host.c`:** naming a guest address (it is the loader's table) and the memory of the store marks, until `loader/` exists.
- **Not as planned:** one file for three systems, not one per system: they share the report, and taking them apart is a change of its own. The camera hunt
  (`SSBU_DEBUG_CAMERA_HUNT`, a research tool) came along, as it lives on the same faults. A "problem report" and the flight recorder's own file are not built.

### Decided by the owner (2026-12-30)

1. **Name:** working name **OpenSmash Next**; data folder `OpenSmashNext`, separate from upstream's
   `OpenSmash`. It is a working name: it lives in one place (`VERSION`'s neighbour, `product.toml`) so that
   changing it before phase G is one edit.
2. **Vulkan is the only renderer** on Windows and Linux. Direct3D 11 is removed once Vulkan's measurements
   match it, and with it DXVK and vkd3d on Linux. macOS keeps Metal (it has no Vulkan of its own).
3. The two briefing files are in `docs/research/` (`2026-12-30-engineering-proposal.md`,
   `2026-12-30-engineering-brief.md`).
