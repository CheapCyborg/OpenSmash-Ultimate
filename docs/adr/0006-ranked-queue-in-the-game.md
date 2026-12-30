---
status: proposed
date: 2026-12-30
---

# The ranked queue stays in the game

> 2026-12-30: paused with 0003. [0011](0011-the-game-is-complete-without-its-launcher.md) goes further in the same direction: the
> game owns the whole session.

A player presses Play on Ranked in the launcher; searching, pairing, the fight and the verdict happen in the game,
through its own Quickplay, in a pool that only ranked games join. The launcher knows three things about a ranked
session: it is starting, it is playing, and what the result was.

Proposed: not yet answered by the owner. It has to be settled before the developer demonstration is built.

## Why this is not obvious

A launcher with a "Searching..." screen and a match-found prompt looks more like other competitive clients. But the
launcher learns of the game only through its window, its log and its exit. A queue in the launcher needs a new channel
from the game to the launcher and a second matchmaking path beside Quickplay, and SSBU Arena does not have one either:
its ranked is the game's own Online mode.

## In practice

- The ranked pool is kept apart by a lobby code, as HDR's is (`tools/hdr_queue.py`).
- A ranked game that meets a game it cannot play goes back to the search. Today the proof of concept closes the game
  (`comp_close` in `runtime/hle_rb_core.c`); that has to change.
- The launcher reads rank and history from the referee before and after the session.

## Considered

- **The queue in the launcher:** better feedback before the game is open; much more to build and to keep in step.
- **Both:** two paths to test for one feature.

A channel from the game to the launcher can be added later without undoing this.

Research: `docs/research/2026-12-30-unified-client-proposal.md`, sections 4 and 5.
