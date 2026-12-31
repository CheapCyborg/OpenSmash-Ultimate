---
status: accepted
date: 2026-12-30
---

# A pipeline that is not loaded is asked for as it is drawn

A draw whose pipeline this start has not loaded asks the driver for it "only if you have it" (`VK_EXT_pipeline_creation_cache_control`) and draws at once. Only what the driver
lacks goes to a maker thread, and is left out until then. Built. Design: [`../architecture/shaders.md`](../architecture/shaders.md).

## Why this is not obvious

- **The drawing thread was never to touch the compiler.** It still does not: the driver answers "no" in 0.005 ms and compiles nothing.
- **It is what makes a large list free.** 53,565 more pipelines are prepared, and none of them is loaded or held in memory.
- **The first proposal linked pipelines from parts.** Measured later, parts save some 18% of the driver's work and would have been a second kind of everything.

## In practice

- 3 ms a frame at most; the rest comes a frame later. After four answers of over 8 ms the driver is not asked any more in that run.
- Every prepared program's description is known from the start, so a draw can load its program's file itself.
- A driver without the extension: as before.
- The fight does not depend on it: same fight hash with 300 pipelines held back (ADR 0001).

## Considered

- **Parts and links:** above. **Loading all at the start:** 1.6 GB more. **Waiting for the compile:** a stop of 54 ms and more.
