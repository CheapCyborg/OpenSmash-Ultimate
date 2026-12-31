# Status

Where the project stands. This file says what is true now; history is in git, findings in [`research/`](research/), decisions in
[`adr/`](adr/). Last updated 2026-12-31.

## Objective

**OpenSmash Next** (working name): an independent successor to OpenSmash-Ultimate on a new foundation. The plan is
[`architecture/target-architecture.md`](architecture/target-architecture.md), accepted by the owner on 2026-12-30.

## Phase

**Phase A, the build foundation, and phase A2, shaders, are finished; A2 has not been run on other cards yet.** The owner accepted it on 2026-12-30:
[`architecture/shaders.md`](architecture/shaders.md), measured in [`research/2026-12-30-phase-a2-shader-measurements.md`](research/2026-12-30-phase-a2-shader-measurements.md).
**Phase B1, engine source organisation, is being done (the owner's go-ahead and answers: 2026-12-31).** Every build takes its
sources from `tools/source_inventory.py`. That changed the game id once, on purpose, to `1c0d182f780eefce`: the recompiler no longer names the
engine's folder, so moving files does not change the id again. The game's generated code is byte for byte what it was.
The benchmark baselines (build, startup, match) were taken again at `be4b0a2d`, after A2; the old ones were from before it.
A reference fight-hash log of the benchmark match (deterministic, two runs, identical) is in `work/reports/b1/`.

## Verified

On one Windows PC, 2026-12-30; numbers, methods and gaps in
[`research/2026-12-30-phase-a-build-foundation.md`](research/2026-12-30-phase-a-build-foundation.md):

- `dev setup`, `doctor`, `game`, `build`, `run`, `test`, `bench` and `clean` work ([`dev/building.md`](dev/building.md)).
- Clean engine build 7.3 s; nothing changed 0.4 s; one source 0.7 s.
- The game library is built from a real dump, carries an id, and a mismatched one is refused.
- The game starts and plays a CPU match on it: 600 frames, none late.
- Linux: the engine builds and loads a made-up game library, in a container. The real game was not run there.

Phase A2, on the same PC (RTX 4090), one run each:

- Preparation from nothing 146 s for 84,613 pipelines (163 s for 31,041 before); with nothing to do 4 s (66 s).
- No draw left out in menus and matches, also with 300 pipelines held back (553 before). Same fight hash as the old engine.
- A driver's cache that was emptied is noticed at the start and made again before the menus. What was prepared beside an open game is found again.
- In the desktop app (`dev app`, a test install of its own): preparation from nothing 152 s, then Play starts the game with nothing to compile.
  Opened again, it prepares nothing.
- A driver that keeps nothing, or another open game, does not make the game prepare again and again. A game that starts itself again finds what it prepared.

## Not verified

- **Shaders on AMD, Intel, a two-card laptop, Linux and the Steam Deck:** nothing of A2 was run there. It builds on Linux, but its last changes (`ready_lost`, `driver_keeps`) were not built there. NVIDIA installs need one new preparation after it.
- **macOS: never built with `dev`.** Only its commands were compared with the old build's.
- `.github/workflows/foundation.yml` has never run; its steps were run by hand on Windows and Linux.
- F5 debugging, `dev setup --accept-microsoft-licence`, and fetching the .NET SDK.

## Decisions

[0007](adr/0007-independent-successor.md) independent successor · [0008](adr/0008-one-build-tool-on-ninja.md) one build tool ·
[0009](adr/0009-repository-layout-and-dependency-rules.md) layout · [0010](adr/0010-one-table-of-settings.md) settings ·
[0011](adr/0011-the-game-is-complete-without-its-launcher.md) the game without its launcher ·
[0012](adr/0012-workspace-install-and-game-id.md) workspace and game id · [0013](adr/0013-explicit-runtime-lifetimes.md) lifetimes ·
[0014](adr/0014-performance-against-an-accepted-baseline.md) performance. All accepted; 0008, 0012 (developer's side) and 0014 exist, the
rest are plans. [0015](adr/0015-ready-is-asked-of-the-driver.md) to [0017](adr/0017-the-pipeline-list-is-computed.md), shaders: accepted and built. 0003 and 0006 (ranked) are paused, 0005 is superseded.

## Known issues

- **Two engine builds exist** until phase B4: `dev`, and the older scripts that packaging, the installers and the updater call.
- Slow tests: `tests/desktop` (13 minutes), `tests/core` and `test_rb_page_hash.py` (over 2 minutes each). To split in B3.
- Shaders: what is still open is at the end of [`architecture/shaders.md`](architecture/shaders.md); mods are the largest part of it.
- `tests/test_compact.py` fails now and then on a busy PC; not of A2.
- Vulkan, not Direct3D 11, is the Windows default on AMD, NVIDIA and Intel cards; section 8 of the architecture says otherwise.
- The ranked proof of concept is still in the engine, off unless `SSBU_COMPETITIVE=1`. It is not being worked on. Its open
  points are in [`research/2026-12-30-phase-1-first-ranked-matches.md`](research/2026-12-30-phase-1-first-ranked-matches.md).

## To decide

- Before a first release: must two players' game libraries come from the same compiler version (ADR 0012)?

## Next action

B1's moves: `runtime/` becomes `engine/`, then its folders, then the check of which folder may include which. The owner's answers: the app
knows an install by `engine/` alone, no fallback to `runtime/`; the folders stay simple; today's wrong includes go on a list, in batches, that may
only get shorter; Windows and Linux first, macOS kept in mind. Still open from A2: runs on an AMD card, a two-card laptop and a Steam Deck.
