# Phase A2 brief: shaders that are ready when we say so

2026-12-30. For whoever starts phase A2, person or assistant. It is a brief, not a design: what the owner wants, what is known, what to
find out. Line numbers are of the commit this file came with. Nothing here was measured in play unless it says so.

## What the owner asked for

> Users keep having to recompile shaders, or it says it finished and the game still lags when a move is used for the first time.

1. **"Ready" is true.** When preparation says it is finished, playing does not stutter because a shader or a pipeline is made.
2. **Nothing is rebuilt without need.** An update, a moved folder or a restart redoes only what really changed.
3. **What nobody has discovered is handled.** Shaders and pipelines that are on no list are found, and one that is still missed does not hitch.
4. **It is fast,** the first time and every time after.
5. **The same way of working as phase A:** research with the reference projects, measurement, a proposal the owner approves, then the build.

Scope: the **Vulkan** renderer on Windows and Linux. Direct3D 11 is being replaced (architecture, section 8) and gets no new work here. It is still the default on
Windows, so many of today's reports may be about it; which ones are is a question below. macOS (Metal) is considered in the design, not built.

## Words

- A **program** is one of the game's shaders. We translate it to HLSL, then SPIR-V. This depends on our translator, not on the PC.
- A **pipeline** is programs plus drawing state (formats, blending, vertex layout). The graphics driver compiles it, on the player's PC, for that card and driver.

A program can be ready while its pipeline is not. The difference is probably behind much of "it said finished"; that is to be proven.

## What the code does today (read, not run)

| Fact | Where |
|---|---|
| Programs are found in the game's files and translated ahead | `tools/shader_aot.py`, `tools/shaderaot.c` |
| **Pipelines are not derived. They come from a list recorded by playing:** 31,041 pipelines, 36 compute programs, 21,272 programs | `media/vulkan_pipelines.warm`; count from `pipeline_sweep.py count` |
| The list grows when somebody meets a missing one: commits add 1, 2, 5, 532 or 555 pipelines at a time | `git log --grep="warm start"` |
| It is made by playing every fighter on every stage with a move-spamming script | `tools/dev/pipeline_sweep.py` |
| Room for 65,536 records; past that they are dropped, with a line in the log | `runtime/gpu_vk.c:4587` |
| Each player's own new pipelines are added to a list per card | `gpu_vk.c:4577`, `vulkan_<vendor>_<device>.warm` |
| The start loads the list by groups (menus, any fight, a match's fighters and stage) and stops at a memory budget; what is left is made at first use | `gpu_vk.c:5178` |
| Pipelines beyond about 6,000 are made and given back, trusting the driver's disk cache to return them fast | `gpu_vk.c`, `WARM_KEEP` |
| "Ready" may leave pipelines out and still be ready: no file, refused by the driver, the driver stops at it, no memory | `tools/shader_ready.py`, `MISSING` |
| Preparation is asked for again when any of these changes: the list, the driver, the card, the shader file version, the renderer, **the folder** | `tools/shader_ready.py:40`, `WHY` |
| One version number (`SHADER_CACHE_VERSION`) covers the whole translator: a change to it drops every translated program | `runtime/gpu_shader_cache.h` |
| Files are also named by the glslang library's version | the same file, `shader_cache_file_spv` |
| **`VK_EXT_graphics_pipeline_library` is not used** | no mention in `gpu_vk.c` |
| The log says why each pipeline was made in play: "LISTED", "not listed", "warm, being made" or "not listable", with the wait | `gpu_vk.c:4514`, `SSBU_VK_MAKE_LOG` |

Two of these look like direct causes, and need proof:

- **Rebuilds.** One new record changes the list, so nearly every release can mark every player's preparation as out of date and close Play. How much work is then
  really repeated is not known: files already there may be kept.
- **Hitches after "finished".** A pipeline on no list, left out for memory, given back and no longer in the driver's cache, or made with a key that differs. The
  log tells these apart.

## Leads in the reference projects (first look only: read them properly)

| Project | Lead |
|---|---|
| **Kalamar**, totk | `VK_EXT_graphics_pipeline_library`: stages are compiled ahead, a new state is **linked at once**, an optimised pipeline replaces it from a background thread. An unknown combination then costs a link, not a compile. It also orders its start by what recent launches needed first, folds loose files into one pack, and can skip a draw rather than wait (`engine/docs/architecture.md:108`, `engine/runtime/vk_caps.c`) |
| **LASRecomp** | Ships records of state and code hashes only; keeps the player's own misses in `shader_seen.txt` and prepares them at the next start. Its records do not name the translator, so a new translator keeps them (`runtime/nvn/shader_prep.h`, `shader_seen.c`) |
| **Recompia** | The rule "a player's valid cache never forces a rebuild"; packed caches with a small overlay (`docs/packed-shaders-plan.md`; a plan, not built there) |
| **Longshot** | Saving the pipeline cache safely (`docs/pipeline-cache-save-check.md`), `gpu/render/rx_pipecache*.cpp` |
| **mkw**, **SavageWind** | `runtime/gfx/nvn/host/gfx_shader.c`; SavageWind's `docs/PERF-ROUTES.md` for repeatable routes |

Look outside too, at how DXVK, vkd3d-proton, Steam's shader pre-caching and yuzu's successors treat the same problem, from their public documentation and source.

## Questions to answer first

1. Which renderer do the reports come from? (public issues, `docs/`, commit messages)
2. After a preparation that says ready, on an **empty driver cache**: how many pipelines are made in play, for which of the reasons above, and how long is each wait?
3. The same after: a second start, an update that adds one record, a new translator version, a moved folder. What is redone, and was it needed?
4. How complete can the list be? What share of pipelines can be **derived** from the game's files (materials, effects, render passes) and not from play? Which can never be?
5. Mods and new fighters: whose shaders are on no list by nature.
6. What does the pipeline library cost and give on NVIDIA, AMD, Intel and Mesa? Fast linking is a driver property and older cards lack it. What is the fallback?
7. Is the picture right while a draw is skipped or drawn by a stand-in? Rollback must not depend on it: a visual change never changes the fight (ADR 0001).
8. How long does preparation take today, by step, and what is it waiting for?

## Directions worth weighing

These can be combined; the proposal says which, with numbers.

- **Make a miss cheap:** pipeline library with fast link and an optimised replacement behind. The only one that also covers what nobody has discovered.
- **Make misses rare:** derive pipelines from the game's files, a better sweep, and the player's own misses prepared at the next start. Sharing misses between players
  would need their consent and a service: a question for the owner, not a default.
- **Make rebuilds small:** one key per program and per pipeline, over exactly what shapes it, as phase A did for the game's code. "Ready" becomes a count of what is
  missing, not one key for everything. A new list adds its new records only. Preparation in the background, with Play open when what is needed for play is there.
- **Make storage sound:** packs and not tens of thousands of loose files; written atomically; a damaged entry costs itself only.

## Measure

`dev bench match` exists: Mario and Fox, 10 s, warm. It cannot show this problem. Needed in `dev bench`:

- **An empty start,** with our cache and the driver's cache both empty for the run and the PC's own left untouched. Kept apart from the warm run.
- **First uses:** a short route in which moves, Final Smashes, items and a stage's hazards appear for the first time, with fighters and stages chosen to differ.
- Counts and waits from the renderer's own log, by reason, beside the frame times.
- **Preparation:** time in all and by step, files, bytes, memory.
- **What a change costs:** one record more, a new translator version, a moved folder.

Each run about a minute. A full sweep over every fighter and stage is long: propose it, and run it only when the owner has said when.

## Done when (to be confirmed with numbers in the proposal)

- After "ready", with the driver cache as preparation left it: no frame is late because of a shader or pipeline on the first-use route.
- With an unlisted pipeline put in on purpose: no visible hitch, on a card with fast linking; the cost on one without is stated.
- An update that adds N records prepares N. A moved folder and a restart prepare nothing.
- "Ready" names what it could not make, in words a player understands, and never closes Play for it.
- Frame times, memory and picture in a warm match no worse than before (`dev bench compare`, reference scenes).

## How to work

1. Read `AGENTS.md`, `docs/STATUS.md`, this brief, `docs/architecture/target-architecture.md` sections 8, 9 and 14, `docs/dev/building.md`.
2. **Research and measure, then stop with a proposal** (`docs/architecture/shaders.md`, and ADRs marked `proposed`). The owner approves before anything is built.
3. Build in new files where it can be: phase B1 moves `runtime/` afterwards and wants small, clear seams. `gpu_vk.c` is 11,000 lines; do not reorganise it here.
4. Keep the rules of `AGENTS.md`. For this phase above all: the player's install at any path is **read-only**, its shader cache included; copy what is needed into `work/`.
   One game at a time, and none while the owner plays. Reference projects are read, not run, built or copied into the repository.
5. Shader code taken from the game never enters the repository. Hashes and drawing state may, as today.
6. Write down failed attempts too.

## Not in this phase

Moving files (B1), Direct3D 11 improvements, new graphics features, ranked play, any service of ours.
