# OpenSmash • Engineering foundation after the Ranked proof

**Fork proposal for developer discussion · December 30, 2026**

We have a working local Ranked proof of concept. The next milestone I’m proposing is to make that match repeatable while we clean up how OpenSmash builds, tests and organizes its code. That gives us a way to catch regressions before we put more competitive features on top.

**The first change I’d make is to teach the build tools how to find code in subdirectories.** Moving files today can change which functions the game can call. We should prove that the same code gets compiled, linked and exposed to the game before we start reorganizing it.

## Where we’re headed

Players should be able to start OpenSmash once, pick Ranked with a controller, finish a match, see the verdict and queue again. They should also be able to switch to competitive Unranked or ordinary Quickplay from inside the game. Returning to the desktop between matches should never be a required step.

| Experience | Rules | Progression |
| --- | --- | --- |
| Standard Quickplay | Ordinary play with the usual stage and item options | No competitive ladder changes |
| Competitive Unranked | Shared competitive rules | Practice without ladder changes |
| Competitive Ranked | Same competitive rules | A referee validates results for the ladder |

The game should own the active session. The desktop launcher can offer shortcuts, manage installation and mods, and show rank and history. Quickplay can handle pairing initially while we keep the choice of matchmaking system separate from rules and rating. The local ladder stays replaceable so a future server integration can take over.

This is an independent fork with its own installation. We can make breaking changes and skip migration from old clients. Keeping our changes easy to compare with upstream still matters if we want to pick up rollback, rendering or compiler improvements.

## What the source review covers

The fork owner reports the Ranked proof working locally. The comparison below covers public source snapshots. The unpushed Ranked changes, exact demo conditions and performance were outside this review. The first milestone captures those details. Nothing here commits the upstream team to adopting the fork.

| Reference | What to take from it |
| --- | --- |
| [OpenSmash base, 7ddc7d11](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/tree/7ddc7d11) and [later upstream, 651a4cb6](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/tree/651a4cb6) | Keep the existing game library, compatibility checks and synthetic build tests |
| [Mario Kart World, 6373597e](https://github.com/adriadam10/mkw-recomp/tree/6373597e) | Organize by subsystem and make build inputs predictable |
| [Kalamar, 854d015d](https://github.com/CyriacFR/Kalamar/tree/854d015d) | Separate each match from the longer session and report structured outcomes |
| [LASRecomp, f637469b](https://github.com/peiikai/LASRecomp/tree/f637469b) | Give game state a defined lifetime and keep runtime development fast |

## 1. Fix source discovery before moving code

At the OpenSmash base commit, the top level of `runtime/` contains 212 files, `tests/` has 309 and `tools/` has 120. The public [rollback core](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/runtime/hle_rb_core.c) alone spans 7,743 lines. Those counts help explain why navigation is difficult. The more consequential problem is that paths and filenames carry build instructions.

| Where | What can break during a move |
| --- | --- |
| [Windows build](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tools/recomp.py#L1893) | Top-level scanning and filename patterns decide which runtime C files compile. A nested or renamed source can disappear from the build. |
| [Linux build](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tools/linux/build_linux.py#L298) | It selects specific folders and derives object names from basenames. Two new files called `session.c` could map to one object. |
| [macOS build](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tools/mac/build_mac.py#L491) | It independently selects shared and platform-specific sources and headers. |
| [Game library generator](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tools/game_dll.py#L52) | A top-level scan collects HLE functions and wrappers for the generated interface. Compiling a moved file alone does not guarantee that the game can still call it. |
| [Runtime validation](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tools/dev/runtime_compile_check.py#L164) | The checker explicitly flags source folders outside its known set. That safeguard is worth keeping. |

Mario Kart World’s [build tool](https://github.com/adriadam10/mkw-recomp/blob/6373597e910628d6c7e921213f81198b76bfd4c8/tools/build/build.py#L185) walks the runtime tree recursively and filters sources by platform. Its [tests](https://github.com/adriadam10/mkw-recomp/tree/6373597e/tests/runtime) follow the runtime’s subsystem layout.

**Proposal.** Define one shared inventory of runtime sources and headers. Record platform, build role and whether each file contributes game-facing functions. Derive object paths from relative source paths. Keep test sources, generated code and third-party code out of production unless explicitly included. Preserve deterministic ordering and independent checks for missing files.

**First acceptance test.** Compare old and proposed source sets per target, linked objects and game-facing function names and addresses. Exercise a nested file, two identical basenames, a platform-only file and a changed nested header. Explain every difference. A green compile alone cannot establish equivalence.

## 2. Use the game library we already have

Mario Kart World [computes an identifier](https://github.com/adriadam10/mkw-recomp/blob/6373597e910628d6c7e921213f81198b76bfd4c8/tools/build/build.py#L198) from relevant headers and flags. Its [loader](https://github.com/adriadam10/mkw-recomp/blob/6373597e910628d6c7e921213f81198b76bfd4c8/runtime/core/boot/gamelib.c#L17) checks that identifier and the binary interface before accepting the game library.

OpenSmash already has [a separate game-library build](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tools/build_game.py#L1503) through `--game-dll`. Its [loader](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/runtime/host.c#L2848) checks interface version, structure sizes, instruction set and required functions. [Runtime CI](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/.github/workflows/runtime-compile.yml#L110) can compile against synthetic game modules and exercise the split build without a full game installation.

Before changing defaults, measure a clean build, a no-change rebuild, a one-file runtime change, a launcher-only edit and a shared-header change. Record elapsed time, files regenerated, objects compiled and binaries relinked. Compare the same local match under both configurations. Keep the split build as an option until the results justify making it the default.

LASRecomp’s [runtime-only target](https://github.com/peiikai/LASRecomp/blob/f637469b2d36ad392f7299983702b102fd54ba86/Makefile) and [cache tests](https://github.com/peiikai/LASRecomp/blob/f637469b2d36ad392f7299983702b102fd54ba86/tools/test_build_cache.py) are good precedents for fast feedback. Expose the checks OpenSmash already has through a small documented command set. Leave a build-system replacement and a public plugin API for a demonstrated need.

## 3. Preserve a match, then prove a second one

Kalamar’s [automatic match implementation](https://github.com/CyriacFR/Kalamar/blob/854d015de73a7fc10f2e1883b72da459dc65fdd7/engine/runtime/auto_match.c#L3112) clears round state separately from the active room. Its [next-round flow](https://github.com/CyriacFR/Kalamar/blob/854d015de73a7fc10f2e1883b72da459dc65fdd7/engine/runtime/auto_match.c#L3574) waits for an external command. We can reuse the reset idea and let the player choose **Play Again** in-game.

Its [status writer](https://github.com/CyriacFR/Kalamar/blob/854d015de73a7fc10f2e1883b72da459dc65fdd7/engine/runtime/auto_match.c#L203) replaces a temporary file on state changes. The [launcher parser and tests](https://github.com/CyriacFR/Kalamar/blob/854d015de73a7fc10f2e1883b72da459dc65fdd7/launcher/src-tauri/src/automatch.rs#L440) show how consumers handle different result formats. That’s a useful example of a small, explicit contract. We can choose transport later.

| Lifetime | What belongs there |
| --- | --- |
| Application | Window, renderer, input, shared settings |
| Online session | Identity, connection, region |
| Selected mode | Ruleset, queue eligibility, rating policy |
| Match | Opponent, match ID, stage, input and rollback state |
| Verdict | Result associated with a match ID, referee decision, rating change if any |

A late result from match one must never be applied to match two. A duplicate report must never award points twice. A normal launch must not inherit Ranked settings. Verify the earlier reported incompatible-opponent exit and one-sided disconnect verdict against the working fork before marking either fixed.

Some [OpenSmash rollback tests](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/blob/7ddc7d110e2f418abd320f94665fa43af32fc99d/tests/test_rb_online.py#L28) check for particular strings in C source. Keep useful checks while adding tests that observe player-visible behavior. The local two-instance demo is the best starting point.

## 4. Reserve heavier resets for later

LASRecomp’s [runtime teardown](https://github.com/peiikai/LASRecomp/blob/f637469b2d36ad392f7299983702b102fd54ba86/runtime/main.c#L177) stops guest threads and audio, runs reset hooks and resets guest memory. Its [randomizer interface](https://github.com/peiikai/LASRecomp/blob/f637469b2d36ad392f7299983702b102fd54ba86/runtime/rando.h#L10) applies a selection on the next guest boot. This supports switching configurations while retaining the native application, but the guest game still reboots.

For OpenSmash, try the least disruptive reset first. Clear match state for requeueing. Reinitialize online state only when mode switching requires it. Investigate an internal game reboot later for incompatible configurations. LASRecomp shows a possible technique. It does not establish that Smash can safely reuse it.

## 5. Proposed organization

These are ownership boundaries to work toward. Create folders when real code moves into them.

| Area | Responsibility |
| --- | --- |
| `runtime/` | Core, platform, graphics, audio, input, HLE, network transport and rollback |
| `game/` | Smash integration, sessions, mode selection, rulesets, competitive results and game UI |
| `apps/` | Desktop launcher and its supporting code |
| `recomp/` | Lifter, generator and version-specific patches after checking existing dependencies |
| `contracts/` | Formats shared by actual producers and consumers |
| `tools/` | Build, setup, development, analysis, packaging and release tasks |
| `tests/` | Mirror subsystem ownership and keep cross-system scenarios together |
| `docs/` | One entry point, current status, research, decisions and contributor workflows |
| `build/` | Generated code, object files, caches and local artifacts |

Keep generated output disposable. Keep competitive policy out of low-level rollback. Start with internal modules and narrow interfaces. Mario Kart World’s [plugin API](https://github.com/adriadam10/mkw-recomp/blob/6373597e910628d6c7e921213f81198b76bfd4c8/runtime/plugin/mkw_plugin.h) and [tests](https://github.com/adriadam10/mkw-recomp/blob/6373597e910628d6c7e921213f81198b76bfd4c8/tests/runtime/plugin/test_plugin.py) are useful references if external extensions later justify a stable API.

## 6. Recommended sequence

| Milestone | Evidence required to move on |
| --- | --- |
| Preserve the working proof | Record the exact fork revision, setup, two-instance commands and expected referee verdict. Reproduce the match before changing the build. |
| Modernize build discovery | Compare target inventories and game interfaces. Run synthetic checks and repeat the Ranked demo. |
| Move one low-risk subsystem | Keep the move mechanical. Verify headers, cache invalidation, tests and ordinary game launch before expanding. |
| Clean up tools and docs | Trace script callers in CI, installation and release workflows. Publish one contributor path for setup, build, run, test and the Ranked demo. |
| Separate runtime and competitive state | Keep the existing match working. Add two consecutive matches, a failed pairing and a retry, with no stale inputs or duplicate verdicts. |
| Expand the product | Add in-game mode selection and competitive Unranked. Evaluate the current launcher as an in-game design reference and Launcher V2 as the desktop client. |

After each material change, rerun the baseline or explicitly mark it unverified. Keep refactors separate from gameplay changes so a regression can be traced and reverted.

**Feedback wanted.** Which build or release scripts have callers outside this repo? Which platform would be the easiest to overlook during a folder move? Are there known cases where a runtime-only change requires regenerating the game library? Those answers would help scope the first pull request.
