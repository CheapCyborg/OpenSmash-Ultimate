---
status: accepted
date: 2026-12-30
---

# "Ready" is asked of the graphics driver

Notes say what a preparation did. Only the driver knows what it still has. So every preparation asks it for every pipeline, and every start of the game for a sample; if that is gone, it is made
before the menus. Built. Design: [`../architecture/shaders.md`](../architecture/shaders.md).

## Why this is not obvious

- **A note looks safe and is wrong both ways.** A moved folder said "needed" when the driver had nothing to do. A cleaned-out cache said "ready".
- **"The driver has it" depends on the process that asks.** NVIDIA's reads its cache once, as a process makes its device, and only the first set of files of that program. What was
  prepared beside an open game was invisible to that game and to every later one.
- **Asking is cheap:** 0.005 ms for one that is not there, about 0.3 ms for one that is. All 84,613 took 3 to 10 s on 16 threads.

## In practice

- No note stands in for the driver's pass; `vulkan_pipelines.done` is gone.
- What the shader files were made from is kept apart from what the driver was given, so a new driver does not make the files again.
- A game that ran the preparation itself starts itself once more. Once: that start does not ask again.
- A fuller second set of NVIDIA's takes the first one's place when no process has either open; after the game's own preparation, the one written last.
- That restart changes nothing else: Host or Join stays, it is no failed start, and it hands on its log and no other open file.
- Lost once is prepared once. If the next start finds them gone too, this PC does not keep them: that is said, and nothing is prepared, until the listed ones are found again or two weeks have gone by: then once more.
- While another game has NVIDIA's first set open, missing pipelines are no sign either: the driver gave this game an empty set.
- A few missing are no sign of a lost cache: more than one in eight of the sample is.

## Considered

- **Counting item by item in a list of our own:** another note that the driver knows nothing of.
- **A new device or instance in place of a new process:** tried, the driver does not read its cache again.
- **Loading everything at the start as the check:** covers the listed ones alone, and holds 1.6 GB more with the others.
