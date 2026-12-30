---
status: accepted
date: 2026-12-30
---

# Performance is measured by a command, against a baseline of the same PC

`dev bench` measures build time, startup and a scripted match (frame times, stutters, pipelines compiled in play, memory), writes a
report and compares it with the baseline that was accepted on that PC.

Accepted by the project's owner on 2026-12-30. Exists since phase A; input latency and networking are planned.

## Why this is not obvious

- **Baselines are not in git.** A number from another PC is not comparable, and a file that looks as if it were would be used so.
- **CI does not judge performance.** Shared machines have no game, no fixed graphics card and noisy neighbours.
- **A threshold has two parts,** relative and absolute: 5% of 0.4 s is noise.

## In practice

- The benchmark starts from a completed save. On an empty one the time goes to the game's unlock screens, which is how the first
  version measured the wrong thing.
- A change to rendering, rollback, the CPU layer or the recompiler states the comparison.
- Removing Direct3D 11 is decided by these numbers and the list in the architecture's section 8.

## Considered

- **An outside tool (PresentMon and the like):** sees frames, not why; Windows only. Useful as a cross-check.
- **Free play with a counter on screen:** what we had; no two runs are the same.
