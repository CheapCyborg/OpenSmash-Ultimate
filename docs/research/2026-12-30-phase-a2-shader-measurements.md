# Phase A2: what shader preparation does today, measured

2026-12-30. Question: why do players prepare shaders again, why does the game still stumble after "ready", and what would stop both? What was built
from it is [`../architecture/shaders.md`](../architecture/shaders.md).

**Two parts. The second, "What building it showed", is the newer one and corrects the first:** the research missed three of the causes that players
feel, and its main proposal, linking pipelines from parts, was not worth building.

**Answer: on Vulkan a missing graphics pipeline makes no frame late on this PC; it leaves an object out for a few frames. A missing compute program does make one late, by 134 to 250 ms; after
preparation none was missing. "Ready" is one key over things that mostly do not matter, and nothing uses what the game learns of the driver at each start.**

PC: Ryzen 7 7800X3D (16 threads), RTX 4090, driver 621.40, 32 GB, Windows 11. Engine: `dev` build of `5b0476fd`. **One PC, one card.** One run each
unless it says otherwise. Agents were reading source files during the runs. Nothing on AMD, Intel or Mesa was measured; what is said of them is from others.

## How

- Every run had a shader cache and a driver cache of its own (`SSBU_SHADER_CACHE`), copied into `work/shader-a2/`. The player's install was only read (its last preparation's
  record, its log, file sizes).
- **First-use route:** Kazuya, Sephiroth, Palutena, King K. Rool on Dracula's Castle; items, hazards, Final Smashes; 30 s of fight at real speed. About 60 s in all.
- **Counted** are the last 30 s of fight, 20 s in the two runs with the whole list. Before them each ready run had 6 to 9 frames over 25 ms, up to 134 ms, also with nothing missing: loading, as far as seen.
- **Cut-down list:** 4,848 of the 31,077 records (menus, any fight, these fighters and this stage), so an empty start fits in a short run.
- **Discovery runs:** nothing made ahead, unlimited speed; each pipeline drawn is looked up in the full list.
- **Library probe:** a small program outside the repository, one thread, 250 records drawn at random from the list with the engine's real programs and layout.

## Hitches after "ready"

| Run | Frame times p50 / p95 / p99 / max | Late | What was missing |
|---|---|---|---|
| Nothing prepared, driver cache empty | 16.7 / 17.0 / 17.5 / 168.7 ms | 1 | 896 pipelines made at a draw; 8,558 draws left out for one, 3,054 for a program, in 139 frames up to the fight's start |
| Prepared (cut-down list) | 16.7 / 17.1 / 17.4 / 21.9 | 0 | 44, all in the full list and not in the cut-down one |
| Prepared, 40 pipelines held back on purpose | 16.7 / 16.9 / 17.2 / 19.3 | 0 | 39 in the fight, 24 of them held back and 15 not on the cut-down list; about 300 draws left out in the fight |
| Prepared, the whole list, first start on copied caches | 16.7 / 17.0 / 17.6 / 22.7 | 0 | none in the fight; 5 programs in the menus |
| The same, second start | 16.7 / 16.7 / 16.8 / 17.0 | 0 | the same |

- **The brief's "hitch" is a hole in the picture here.** The drawing thread does not wait for a graphics pipeline; it leaves the draw out until a maker thread has it. The
  log's "waited 0 ms" says nothing about how long that took: 54 ms in the middle, up to 105 ms, plus the translation if the program is new.
- **A compute program holds the drawing thread up.** Unprepared: 134, 162 and 250 ms, and 250 ms in a discovery run; the frames of 153, 254 and 169 ms fit them. After 250 ms its launch is skipped. All of
  these are on the list. From the code and not from a run: the renderer's own clear and overlay pipelines, and setting up a program.
- **How long an object is missing was not logged.** From the compile time it is 3 to 6 frames, longer when the program has to be translated.
- **Public reports** (GitHub only): of 21 about hitches after preparation, 15 are from before v0.4.0, when Direct3D 11 was the Windows default, and 7 name
  Direct3D 11. The clear Vulkan ones were pipelines **on the list that were not ready** (a depth format, the memory budget, a tool that failed), not undiscovered ones.

## Rebuilds

| Change | Launcher says | Work the driver really had |
|---|---|---|
| Nothing | ready | 11 of 4,892 took 5 ms or more; 0.4 s |
| One record more | **needed**, Play closed | 2 of 4,893; 0.4 s, 1.0 s with the program's start |
| Folder moved, caches moved with it | **needed** | 0 of 4,892; 2.0 s |
| One empty line in the groups file | **needed** | none (inferred) |
| Another display adapter present | **needed** | none (inferred) |
| Another driver version | needed | all, by the driver's own rule |
| A prepared file deleted | **ready** | the file and its pipelines |

The launcher's column is its own functions (`shader_aot.state_parts`, `shader_ready.answer`) run on copies.

- **A moved folder needs no rebuild on this PC.** `gpu_nvcache.c` records the opposite from an RTX 5000 Ada. Both can be true of different drivers, so neither may be assumed.
- **What our own pipeline file is worth here is not settled.** Cut-down list, our file and an empty driver's folder: 4,166 of 4,893 compiled again (24.8 s, against 30.7 s with nothing), at the same path; 4,174 after a
  move. Whole list, our file and 29 MB in the driver's folder: only 640 of 31,041, and the driver wrote 383 MB into its folder meanwhile. The file is 410 MB and is read whole at each start.
- **The game keeps a third note** (`*.warm.ready`: folder, list, driver, files). If it differs, the game runs the preparation before its menus. Runs with a cache folder of their own, as all of these, skip it.
- What a new translator version costs was not measured.
- All three releases since the check exists changed the list, by 861, 2,254 and 4 records. The last one made every player of the release candidate prepare again for four.

## What a preparation costs

The last full one of the player's install, from its log and record: **311 s.** Reading the game's files 5 s; 21,224 programs translated in 29 s, 5,893 more
in 8 s, compute 1.3 s. The rest, about 265 s, is the driver. **Six sevenths of the time is the driver compiling.**

Cut-down list on an empty driver cache: 4,848 records in 30.7 s, 7.5 processors' worth of compiling.

On disk: about 95,600 loose files, 3.0 GB, of which 1.85 GB are Direct3D 11's; 164 MB of descriptions are of an older version.

## What a start costs when everything is ready

Every listed pipeline is loaded before the menus and kept (`SSBU_VK_LOAD_ALL`, on since 24 December).

| List | First frame waits | More memory | Highest committed |
|---|---|---|---|
| Whole, 31,077, second start | **0.0 s** (loading takes 1.0 s) | **3,635 MB** | — |
| Whole, first start after the caches were copied | 10.0 s (loading takes 13.7 s) | 4,373 MB | 7,040 MB |
| Cut-down, 4,848 | 0.0 s | 902 to 920 MB | — |

In the first start 640 pipelines took 5 ms or more, in the second none.

## The pipeline library

| Step, one thread | Empty driver cache | Driver has it, new process |
|---|---|---|
| Whole pipeline | 54 ms (p95 79, max 106) | 0.15 ms |
| Part: vertex program | **49 ms** | 0.12 ms |
| Part: pixel program | 9 ms | 0.05 ms |
| Parts: input, output state | 0.001 ms | 0.002 ms |
| **Fast link of four parts** | **0.002 ms** (max 0.11) | 0.002 ms |
| Optimised link | 48 ms | 0.11 ms |
| "Only if you have it", and it does | — | 0.15 ms (max 0.54) |
| "Only if you have it", and it has not | 0.005 ms (max 0.08) | — |

- The vertex program is nearly all of the cost. A link without its parts made ahead helps no one.
- An optimised link costs as much as a whole pipeline: parts are extra work, not a saving.
- Memory: about 0.27 MB for each whole pipeline and 0.23 to 0.31 MB for each vertex part in the probe. A part held for each of the game's 18,533 translated vertex programs would take
  4 to 6 GB, so they must not be held: the driver's cache gives one back in about 0.1 ms.
- **The times from the driver's cache are a best case:** 250 pipelines, one thread, files just written, shader code in memory. In the engine a load took 0.3 ms and, on just copied caches, 1.8 ms. After a restart
  of the PC it was not measured.
- **Not measured: what a fast-linked pipeline costs the graphics card.** The specification's authors say up to 50% in general and negligible for some;
  SavageWind measured no difference on an RTX 3060 and 5 to 6.5% more on a Steam Deck.

## What nobody has discovered

| Where | Drawn | On no list |
|---|---|---|
| Matches: the route; Bayonetta, Banjo, Byleth, Steve on Mario Maker in other costumes; Kirby, Ridley, Shulk, Piranha Plant on Midgar | 896, 745, 764 | 0 |
| Zelda, Rosalina, Inkling, Hero on Great Plateau Tower, 21:9, wide view, render scale 1.5 | 938 | 1 |
| **The menus, then left alone:** a minute at unlimited speed, about 6 minutes of play; the game plays six demo matches by itself | 1,491 | **37** |

- The four matches drew 1,919 different pipelines; the menus and common effects are in each.
- **Smash matches are as good as complete. Everything around them is not.** The sweep never played Classic, spirits and bosses, training, results, Miis or the demo matches.
- Of those 38, 36 use programs we prepare already. 28 differ from a listed pipeline in the colour format alone, 4 in the depth format, 1 in a stencil test, 1 in depth
  writing and blending; 4 are a pair of programs not listed together, and 2 of these need a pixel program that preparation did not have. Why was not found.
- **Of the 22,964 pipelines added to the list since its first version, every one uses programs that preparation has today.** 42% were a new combination of
  programs already on the list. A caution: at least 249 of them use an alpha-tested variant, which is in no game file and is prepared only because the list names it.
- 5,912 prepared programs are on no list at all.
- Some 9,400 to 10,900 records were computed from the game's files in December, by a tool that is not in the repository. Its rule for models explained 2,193 of 2,215.

## The brief, checked

| The brief said | Found |
|---|---|
| Direct3D 11 is still the default on Windows | No. `auto` takes Vulkan on AMD, NVIDIA and Intel since v0.4.0 (`gpu_backend.c:55`). The architecture's section 8 and comments in the code are out of date too |
| Pipelines are not derived, they come from play | Partly. About a third were computed from the game's files |
| The start loads by groups, within a budget | Only with `SSBU_VK_LOAD_ALL=0`. It loads everything |
| Pipelines beyond 6,000 are given back | The same. Only the windowless pass does |
| `SHADER_CACHE_VERSION` drops every program | It has been 10 since the first commit. `SHADER_CACHE_SPV_VERSION` is the one that changes: 1001, 1002, 1003 |
| Files already there may be kept | Yes. Only missing ones are translated |
| The log gives the wait | It gives the drawing thread's, always near 0. `../dev/test-runs.md` still describes a 6 ms wait whose code is used by nobody (`gpu_wait_budget.h`) |
| `VK_EXT_graphics_pipeline_library` is not used; 65,536 records; own misses kept per card; one key over everything; the folder is in it | All right |
| `dev bench match` cannot show the problem | Right, and it never sees the shipped list: that file is not beside the `dev` program |

## The seven references

| Project | What it does | For us |
|---|---|---|
| Kalamar, totk | Library parts, fast link at the draw, a whole pipeline made behind and swapped in; preparation by stage | The shape of a miss |
| SavageWind | The same with a link budget per frame, parts in a file of its own, and a list of drivers without links: AMD under Mesa before 26.2 (white picture), RX 9000 under Mesa (hang), Intel's integrated graphics on Windows (crash). Its own figures, without and with parts made ahead: 24.3 and 0.81 s of compiling on the drawing thread | The budget, the driver list |
| Longshot | Separate stamps for translation and driver, no folder in either; tests with a made-up Vulkan; a cold test that uses "only if you have it" | The split of the key, and the test |
| LASRecomp | Records of state and code hashes; the player's own misses prepared at the next start; names the closest prepared pipeline on a miss | The miss report |
| mkw | Pairs read from the game's files; asks the driver whether a hit was real; marks a crash and goes on | Trust the driver's answer, not our note |
| Recompia | "A valid cache never forces a rebuild", packs with an overlay (a plan). Has links; does not replace them by whole pipelines on the Steam Deck, 6 to 12 frames a second faster | The rule; replacing is measured per system |

Outside: DXVK gave up its list of combinations once it had libraries. vkd3d-proton keeps a read-only pack and a small file to append to, each entry with its checksum.
Fossilize looks up what is known by content; even so a Steam user measured 31 MB of new data replaying hundreds of thousands of pipelines.
Links: [spec proposal](https://raw.githubusercontent.com/KhronosGroup/Vulkan-Docs/main/proposals/VK_EXT_graphics_pipeline_library.adoc),
[link times](https://zmike.github.io/fastlink/), [Steam](https://github.com/ValveSoftware/steam-for-linux/issues/13647).

**AMD on Windows is the largest open risk,** older Mesa and Intel on Windows are others. Reported for AMD, tried by nobody here: fast-linked pipelines write pixels the shader discarded
([126](https://github.com/GPUOpen-Drivers/AMD-Gfx-Drivers/issues/126)); the driver's cache mixes pipelines made with and without the
extension ([158](https://github.com/GPUOpen-Drivers/AMD-Gfx-Drivers/issues/158)); Adrenalin 25.12.1 crashes on a link
([mkw](https://github.com/adriadam10/mkw-recomp/commit/a404080460bc181721c928397f1ee241fc64b5ea)).

## Figures from elsewhere, used in the proposal

- 93 frames with draws left out, RX 6800 XT: message of commit `6c75be19`. Early Play and its cost: commits `114fe65b` and `76ac7b57`, [`../dev/how-it-works.md`](../dev/how-it-works.md), "What the short preparation costs".
- AMD on Windows gives a pipeline back in 0.1 to 0.2 ms in a new process, instead of 130 ms: comment at `driver_keeps`, `runtime/gpu_vk.c`.
- NVIDIA's compiler crashing in processes that make many pipelines: comment at `SSBU_VK_REST_OUTSIDE`, the same file.
- 384 drawing states, and 8 to 15% fewer pipelines with more state set at the draw: counted from the list.
- 7.8 MB a pipeline for binaries on NVIDIA: [one report](https://github.com/zortos293/Lichii/issues/1351). Intel's extensions: [a published list](https://www.geeks3d.com/20261013/intel-arc-graphics-driver-32-0-101-91xx/).

## What went wrong on the way

- The demo matches had no fixed seed: the same six cannot be played again.
- **"Ten seconds at every start" was wrong,** and a whole step of the first draft rested on it. It was the first start on copied caches; a check of the draft against the raw logs found it, and the second start took 1.0 s.

- The first ready run looked as if 44 pipelines were undiscovered. They were in the full list; the cut-down one had been made from a run in which the computer players did other things.
- The run named "the driver's folder only, after a move" had used a folder written at the new path a minute before. It shows what our file adds at the same path, not what a move costs.
- The preparation pass reports 1,046 MB for the whole list. It gives its pipelines back as it goes; only a normal start shows what a player's game holds.
- `ls -l` and `du` in the shell take minutes on 95,000 files, which is itself an argument against loose files.

## Not verified

- Anything on AMD, Intel, Mesa or a slow processor. Compile times there are longer, and holes in the picture last longer.
- What fast-linked pipelines cost the graphics card; whether the picture is the same.
- The driver's cache at its usual size: this PC's limit is set to unlimited.
- Whether a compute program that is left out could change memory the fight reads (ADR 0001).
- A whole preparation from nothing with today's engine: about five minutes, not run. The figure is from the install's log.
- Reports on Discord.

# What building it showed

The same day, the same PC. The engine before is `5b0476fd`; "now" is the uncommitted work of phase A2. One run each.

## Before and now

| | Before | Now |
|---|---|---|
| Preparation from nothing | 163 s, 31,041 pipelines | **146 s, 84,613 pipelines** (translating 25 s, driver 112 s) |
| Preparation with nothing to do | 66 s | **4 s** |
| Match with 300 pipelines held back: draws left out | 553 | **0** |
| Menus: draws left out at each start | 16 | **0** |
| Driver's cache emptied behind the game's back | says "ready" | noticed in 25 ms, prepared again before the menus (117 s) |
| The first frame after the game's own preparation | compiled everything again: 13,344 programs loaded in 50 s, not done when the run was ended | waited 1.9 s |
| Shader memory | 4,267 MB | 2,660 to 2,905 MB |
| Start's shader loading | 1.0 s | 1.1 s, and 25 to 90 ms for the question |
| Card's time a frame | 0.925 ms (one run) | 0.86 to 0.93 ms (four runs): no difference shown |
| Our own pipeline file on the disk | 343 MB | 2 MB |

- **Same fight:** the fight hash is that of the old engine in every run, also with 300 pipelines held back and in the last build.
- **Same picture** as far as compared: 24 pictures of one match; 0.03 to 0.07% of their pixels differ by more than 8, in the last build too. Two outcomes some 1% apart exist between runs of the old engine too.
- First start and first match on a folder prepared from nothing, with fighters not used before: nothing made at a draw, nothing left out, one frame of 33 ms.

## The driver's second set of files

A likely cause of "prepared, and it still stutters", and in no source we read. NVIDIA's driver keeps `<number>.bin` and `.toc` for a program's path. Shown with a small program and 60 pipelines:

| Filled | A later process, alone, finds |
|---|---|
| alone | 60 of 60 |
| while another process of the same program was open: a second set, number + 1 | **0 of 60** |
| the same, the second set renamed to the first | 60 of 60 |

- A process that has made its device does not see what others add, with a new device and a new instance either.
- On the real cache: 45 of 64 there, minutes after a whole preparation; after the renaming 64 of 64, nothing compiled again.
- How many players it reaches is not known. Any `ssbu.exe` of the same path does it: a game still closing, one that hangs, the game's own preparation.
- Our own pipeline file does not help: with it in place and the driver's folder gone, 4 of 64 were there. It did harm: next section but one.

## When the cache is not there, and must not be made for nothing

Six starts of the menus on one prepared folder, the driver's own files taken away or held open by hand (its real setting was not touched):

| At the start | What the game did |
|---|---|
| All there | 64 of 64, first frame after 4 s |
| Gone right after a preparation | said so; nothing prepared, no restart |
| Gone at the next start as well | the same |
| Back | 64 of 64, the mark removed |
| Held open by another process | 4 of 64, known as "another game has it open"; nothing prepared |
| Gone, left to run | the first frame waited 68 s: a driver that keeps nothing compiles at each start, and the loading screen says why |

## A game that starts itself again locks itself out

`settings_restart` handed the new game every open file that could be handed on, the driver's cache files among them. The new game then held them itself, and its driver
took an empty set. Small program: with all handles 1 set held after the first process had ended, with the log's alone 0. This is older than this work: a restart after a
changed setting does the same.

The game's own preparation with an older, partial first set in the way (menus, one run each):

| | At the start | After the preparation and the restart |
|---|---|---|
| All handles handed on | 30 of 64 | 30 of 64; 10,424 compiled again, first frame waited 29 s |
| The log's alone | 29 of 64 | 64 of 64, waited 1.6 s |
| The driver keeps again after it did not (the listed ones there, the computed ones gone) | 45 of 64 | 64 of 64, waited 2.2 s, the mark removed |

Found by a review of the finished code, not by the runs before it: those had taken the older set away.

## Our own pipeline file spoiled NVIDIA's

With our file there and the driver's own cache empty, a preparation filled the driver's with the same 35,675 entries, but of nearly all the content differed, and every later
start paid for it. One run each, all 31,084 found every time:

| The driver's cache was filled | Took 5 ms or more | First frame waited | Memory |
|---|---|---|---|
| from nothing | 0 to 6 | 0.0 s | 2,671 to 2,930 MB |
| by the game's own preparation, our file there | 1,841 to 3,164 | 1.6 to 2.7 s | 3,557 to 3,569 MB |
| by the launcher's preparation, our file there | 3,101 | not noted | 3,571 MB |
| by the game's own preparation, without our file | 0 to 9 | 0.0 s | 2,647 to 2,665 MB |

So NVIDIA on Windows is treated as AMD was already (`driver_keeps`): the driver has them all itself, nothing of the list goes into ours, and an earlier version's file is removed.
Why the driver keeps them in another form is not known. A PC whose NVIDIA cache is turned off loses what our file spared it: about a third of the listed ones came from it.
The 68 s of the table above were measured with it and will be more without it.

## What the list lacked

- Effects are drawn into pictures of two colour formats (Vulkan's 37 and 64). 17,114 listed pipelines had been met in one of them only.
- 49 pipelines on no list were met in four runs: 33 of effects, all of which the rules find, and 16 of models, of which they find 8 or 9. Seven are in the shipped list since.
- A pipeline taken from the driver as it is drawn: 0.22 ms in the middle of 243, 0.6 ms at most. A program's file: 0.11 ms.

## Tried and not kept

- **Parts and links:** some 18% of the driver's work saved.
- **Loading the computed ones at the start:** 4,298 MB and 2.7 s, against 2,660 MB and 1.1 s.
- **Letting the player in before the computed ones are made:** no longer needed, the whole is faster than the old preparation.
- **Making room before a fight:** 6,663 and 6,668 MB, nothing gained.

## Corrections to the first part

- "The rest, about 265 s, is the driver": measured here, 125 to 130 s for the old list. Why the install's log has more was not found.
- "After ready, no shader made a frame late" is true of a clean run and says nothing of the second set, which makes the driver compile at the start or in play.
- Two makers' cards in one PC: files were made for a card that does not draw.

## Not verified, as of the second part

- AMD, Intel, Mesa, Steam Deck, two-card laptops: nothing was run. Whether NVIDIA on Linux has the second set too.
- The driver's cache at NVIDIA's own size limit: it holds 474 MB now; this PC's limit is off.
- A Direct3D 11 PC, macOS and a slow processor.
- `tests/test_compact.py` fails now and then (2 of 12 runs under load): it wants to stop a compression half way that is sometimes done by then. Not of this work.
