# Status

Where the project stands. This file says what is true now; history is in git, findings in [`research/`](research/), decisions in
[`adr/`](adr/). Last updated 2026-12-30.

## Objective

**OpenSmash Next** (working name): an independent successor to OpenSmash-Ultimate on a new foundation. The plan is
[`architecture/target-architecture.md`](architecture/target-architecture.md), accepted by the owner on 2026-12-30.

## Phase

**Phase A, the build foundation, is finished.** The owner put a **phase A2, shaders**, before phase B (2026-12-30): "ready" has to be true, and nothing
rebuilt without need. It has not begun; its brief is [`research/2026-12-30-phase-a2-shader-brief.md`](research/2026-12-30-phase-a2-shader-brief.md).
Its research and proposal may start; building it, and phase B, need the owner's go-ahead.

## Verified

On one Windows PC, 2026-12-30; numbers, methods and gaps in
[`research/2026-12-30-phase-a-build-foundation.md`](research/2026-12-30-phase-a-build-foundation.md):

- `dev setup`, `doctor`, `game`, `build`, `run`, `test`, `bench` and `clean` work ([`dev/building.md`](dev/building.md)).
- Clean engine build 7.3 s; nothing changed 0.4 s; one source 0.7 s.
- The game library is built from a real dump, carries an id, and a mismatched one is refused.
- The game starts and plays a CPU match on it: 600 frames, none late.
- Linux: the engine builds and loads a made-up game library, in a container. The real game was not run there.

## Not verified

- **macOS: never built with `dev`.** Only its commands were compared with the old build's.
- `.github/workflows/foundation.yml` has never run; its steps were run by hand on Windows and Linux.
- F5 debugging, `dev setup --accept-microsoft-licence`, and fetching the .NET SDK.

## Decisions

[0007](adr/0007-independent-successor.md) independent successor · [0008](adr/0008-one-build-tool-on-ninja.md) one build tool ·
[0009](adr/0009-repository-layout-and-dependency-rules.md) layout · [0010](adr/0010-one-table-of-settings.md) settings ·
[0011](adr/0011-the-game-is-complete-without-its-launcher.md) the game without its launcher ·
[0012](adr/0012-workspace-install-and-game-id.md) workspace and game id · [0013](adr/0013-explicit-runtime-lifetimes.md) lifetimes ·
[0014](adr/0014-performance-against-an-accepted-baseline.md) performance. All accepted; 0008, 0012 (developer's side) and 0014 exist, the
rest are plans. 0003 and 0006 (ranked) are paused, 0005 is superseded.

## Known issues

- **Two engine builds exist** until phase B4: `dev`, and the older scripts that packaging, the installers and the updater call.
- Slow tests: `tests/desktop` (13 minutes), `tests/core` and `test_rb_page_hash.py` (over 2 minutes each). To split in B3.
- Players report shaders prepared again without need, and hitches at a move's first use after "ready". Phase A2.
- The ranked proof of concept is still in the engine, off unless `SSBU_COMPETITIVE=1`. It is not being worked on. Its open
  points are in [`research/2026-12-30-phase-1-first-ranked-matches.md`](research/2026-12-30-phase-1-first-ranked-matches.md).

## To decide

- Before a first release: must two players' game libraries come from the same compiler version (ADR 0012)?

## Next action

Phase A2: research and measurements, then a proposal for the owner. After it, phase B1: `runtime/` into `engine/`'s folders, moves only.
