---
status: accepted
date: 2026-12-30
---

# What play did not find is computed from the game's files

The shipped list holds what was seen in play. A tool in the repository adds, on the player's PC and from its own game files, what those files allow and nobody was seen to draw. Built.
Design: [`../architecture/shaders.md`](../architecture/shaders.md).

## Why this is not obvious

- **The list was nearly complete for matches,** so more playing looked like enough. But an effect is drawn into pictures of two colour formats, and 17,114 listed pipelines had been met in one only.
- **More records looked like more waiting.** Preparing 84,613 takes less time than the 31,041 did (146 and 163 s). The driver answered nearly half of them in under 5 ms, as it knew their twins.

## In practice

- The files say which programs belong together and an effect's state; rules say the picture: both colour formats, the picture's alpha, and a model with and without stencil and alpha test. Each
  was checked against what play found: of 49 pipelines met on no list, all 33 effects were computed and 8 of the 16 models. The other 7 looked at are in the shipped list now.
- At most 90,000 computed ones. They come last, and their time has an end.
- The repository holds hashes and drawing state, never the game's shaders.
- What a player's own games drew stays on the PC, is prepared for the next start, and survives "Rebuild shaders".

## Considered

- **Every program with every state:** 21,236 programs and 384 states, far too many.
- **Collecting misses from players:** needs their consent and a service.
