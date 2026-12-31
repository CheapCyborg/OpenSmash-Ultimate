---
status: proposed
date: 2026-12-30
---

# Ranked is a mode of OpenSmash's own engine

> 2026-12-30: paused, neither accepted nor dropped. The independent project ([0007](0007-independent-successor.md)) builds its
> foundation first; a competitive mode then comes back as a feature on it, under [0011](0011-the-game-is-complete-without-its-launcher.md).

Ranked play runs on OpenSmash's engine, started like any other mode, and is judged by a referee service of our own.
The hand-off to SSBU Arena (`docs/reference/ssbu-arena.md`, `OpenSmash.Core/Arena`) is retired once Ranked has what the hand-off gave.

Proposed, not accepted: it is accepted or dropped on the result of the first milestone, a full ranked match between
two copies on one PC with its numbers beside Arena's (`docs/STATUS.md`).

## Why this is not obvious

Upstream decided the opposite on 2026-12-02: PR #700 took the competitive profile (PR #696) out again so that official
ranked runs on Arena's engine and both player bases meet in one ladder. That was a decision about the ladder, not
about the engine; PR #700 names no technical fault. It costs every ranked player a second install of about 4 GB, a
second rollback, a second set of settings, and a dependency on a referee whose source is closed.

## Considered

- **Two engines behind one launcher** (upstream today, and `docs/FORK-ARCHITECTURE.md` of 2026-12-18): works now, but
  depends on Arena's releases and its closed referee, and keeps everything twice.
- **Arena's engine as the only engine:** loses mods, HDR, new fighters and rooms.
- **Merging the engines:** they share no interface; only parts that do not depend on the engine can move (the rule,
  the replay recorder).

## Consequences

- We own a referee and a ladder (ADR 0004).
- Arena's players do not come with us unless upstream adopts this.
- OpenSmash's rollback has to be at least as good as Arena's for ranked play. Not measured yet.

## We would reconsider if

The rule lock causes desyncs that cannot be fixed, or OpenSmash's rollback is clearly worse than Arena's on the same
PC and connection.

Research: `docs/research/2026-12-30-unified-client-proposal.md`, sections 2 to 4.
