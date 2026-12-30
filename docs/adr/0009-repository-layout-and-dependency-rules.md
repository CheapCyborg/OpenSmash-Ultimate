---
status: accepted
date: 2026-12-30
---

# Sources are organised by subsystem, and includes point one way

Three products, `engine/` (C), `recomp/` (Python) and `app/` (C#), meet only through `contracts/`. Inside the engine, folders
are subsystems and may use only what is below them; everything that knows the game is Smash is under `engine/game/`, and
nothing outside it includes from it.

Accepted by the project's owner on 2026-12-30. The move is phase B1 and B2; nothing has moved yet.

## Rules

- **Direction is checked, size is not.** A repository check fails on an include that points the wrong way. 1,500 lines is a
  guideline that prompts a question in review. A file is split because it has two responsibilities, not because it is long.
- **Moves and changes of logic are never in the same commit,** so that a move can be reviewed by its file list.
- **No README in every folder.** A subsystem gets a page in `docs/architecture/` when it has something to say.
- **Direct3D 11 moves as one file** and is not restructured: it is being replaced by Vulkan.

## Why this is not obvious

A hard size limit is easy to check, and that is its fault: it produces files that share their private state through a
header. The reference projects whose files are hard to work in have mixed responsibilities first and length second.

## Considered

- **Keep `runtime/` flat with name prefixes:** the prefix has to be known by every tool, and does not say what may use what.
- **One folder per feature across C, Python and C#:** features are rarely in all three.

Detail: `docs/architecture/target-architecture.md`, sections 6 to 8.
