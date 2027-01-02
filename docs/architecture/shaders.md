# Shaders: prepared once, and ready when we say so

Built in phase A2, 2026-12-30, on the owner's go-ahead for a rebuild. Vulkan, Windows and Linux. Accepted by the owner the same day: ADR
[0015](../adr/0015-ready-is-asked-of-the-driver.md), [0016](../adr/0016-a-pipeline-not-loaded-is-asked-for.md), [0017](../adr/0017-the-pipeline-list-is-computed.md).
Numbers, methods and gaps: [`../research/2026-12-30-phase-a2-shader-measurements.md`](../research/2026-12-30-phase-a2-shader-measurements.md).
**All of them are from one PC with an RTX 4090.**

## Words

- **Program:** one of the game's shaders. We translate it, once for a kind of card.
- **Pipeline:** programs plus drawing state, compiled by the graphics driver for one card and one driver version. This is what costs time.
- **Listed:** pipelines seen in play, shipped in `media/vulkan_pipelines.warm`. **Computed:** those the game's files allow and nobody was seen to draw.
- **Driver's cache:** the driver's own store on the disk.

## Why a prepared game still stopped at a move's first use

| Cause | What is done now |
|---|---|
| **The work was in the wrong file.** NVIDIA's driver fills a second set of files when any other `ssbu.exe` is open, also one still closing, and later games read the first set alone | A start puts the fuller set where the driver looks (`gpu_nvcache_order.c`). Repairs a cache that is already in that state |
| **The game's own preparation was made twice.** The driver reads its cache as a process begins, so the game compiled everything again itself | The game starts itself once more after it (`start_again`) |
| **A game that started itself again locked itself out.** It was handed the old one's open files, NVIDIA's among them, so its driver took an empty set. Also after a changed setting | It is handed its log alone (`hle_settings.c start_with`) |
| **Our own pipeline file spoiled NVIDIA's cache.** Prepared with it there, every later start took 2 to 3 s and 900 MB more | NVIDIA on Windows keeps its own alone, as AMD did already (`driver_keeps`) |
| **The list lacked pipelines.** Effects are drawn into pictures of two colour formats; play had met many in one of them only | The missing ones are computed from the game's files: 53,565 more |
| **A cleaned-out cache still said "ready"** | Each start asks the driver for 64 pipelines. If they are gone, they are made before the menus |
| **What was not loaded was left out of the picture** until compiled, though the driver had it | It is taken from the driver as it is drawn, 0.2 to 0.3 ms |
| **Files were made for the wrong card** in a PC with two makers' cards | The game itself is asked which card it draws with |

## How it works

```mermaid
flowchart LR
  G[Game files] --> P[Programs] --> S[Translated programs]
  G --> C[Computed list]
  L[Shipped list, own list] --> D
  C --> D[Driver, in a process of its own]
  S --> D
  D --> R[Ready: Play opens]
  R --> Q{Start: 64 asked for}
  Q -->|there| M[Listed ones loaded, menus]
  Q -->|gone| D
  M --> W[Drawn and not loaded:<br/>asked from the driver]
```

1. **The card** (`gpu_vk_card.c`, `tools/shaders/card.py`): `ssbu --drawing-card` says which one the game draws with and which translation it reads. No other card counts.
2. **The computed list** (`tools/shaders/effects.py`, `models.py`, `computed.py`): made on the player's PC in half a second, from its own game files. Hashes and state, no shader.
3. **The preparation** (`tools/shader_aot.py`, `gpu_vk.c`): missing files first, then the driver. Computed pipelines come last and have an end: as long as everything before them took, 90 s at least.
4. **Only the driver** (`shader_aot.only_the_driver`): if the files were made from what is there now, nothing is read or listed again. So a new driver, another card of the same
   kind, a moved folder and a preparation that a game interrupted go straight to the driver.
5. **The question at the start** (`gpu_vk_ready.c`): 32 listed and 32 computed pipelines, "only if you have it". More than one in eight missing, and they are prepared again. About 40 ms.
6. **The question at a draw** (`gpu_vk_ask.c`): the same, for one pipeline, 3 ms a frame at most. A driver that turns out to compile is not asked again. What it lacks goes to a maker thread as before.

New code is in files of its own; `gpu_vk.c` calls it and is not reorganised before phase B1.

## What makes a new preparation

| Changed | What is done |
|---|---|
| Nothing | nothing; asked for anyway, 4 s |
| Graphics driver, card of the same kind, folder | the driver's part alone; what it kept costs seconds |
| Shipped list | files looked through (about 13 s), then the driver for the new ones |
| Translator, or the game's files | the programs, then the driver |
| Driver's cache emptied | noticed at the next start, made before the menus |
| Emptied again by the next start (shader cache turned off, clean-up program) | nothing, not at every start (`<list>.not-kept`); the loading screen and the log say so. Once more when the driver has kept what the game compiled, or after two weeks |
| Our own copy of the pipelines (cards that need one) cannot be saved | nothing, where the driver can be asked: it says what it has |
| Another game has the driver's cache open | nothing. A start first waits up to 2 s for a game that is closing |
| Another graphics chip in the PC, the groups file | nothing |

Play stays shut until the computed ones are through too. A first version let the player in before them. It was dropped: all of it together is faster than the old
preparation was without them.

## Not done

- **Parts and links** (`VK_EXT_graphics_pipeline_library`): would have saved some 18% of the driver's work. The computed list covers what they were for.
- **Loading the computed ones at the start:** 1.6 GB of memory and 1.7 s.

## Open

- **Mesa's and Intel's drivers get the listed pipelines alone** (2027-01-01). Elsewhere the driver keeps the computed ones itself; what these would keep of 84,000 is not known, and in
  our own file, read whole at each start, they would cost more than they save. `SSBU_VK_COMPUTED=1` tries it.
- **Offered to upstream** on 2027-01-01, on 0.6.8: OpenSmash-Ultimate/OpenSmash-Ultimate#932. What is found there about other cards belongs here too.
- **AMD on Windows was run once, by Piaka11** (upstream's PR #932, not this build): a PC with an RTX 5060 Ti and a Radeon iGPU (driver 2.0.353), prepared for each in turn. 64 of 64 there after
  each. It found that an empty set of NVIDIA's, newer than the full one, took its place after a preparation for the other card; mended.
- **Intel, Mesa and the Steam Deck were not run.** The fault of the second set is known of NVIDIA on Windows only.
- Mods are not in the computed list. A mod's effect is missing for some frames at its first use, once.
- A compute program on no list holds the game for up to 250 ms and is then skipped. It should be waited for (ADR 0001); none was met.
- One lost file among many is not noticed by the question at the start: the game translates that program when it is drawn.
- What could not be prepared is counted (`prepared_missing.txt`) and not yet shown in the launcher.
- Some 30,000 loose files; packs are for later.
