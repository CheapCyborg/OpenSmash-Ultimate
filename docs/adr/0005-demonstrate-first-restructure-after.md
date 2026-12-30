---
status: superseded
date: 2026-12-30
---

# Demonstrate first with a small diff; restructure after the developers have seen it

> Superseded by [0007](0007-independent-successor.md) on 2026-12-30: the owner chose to replace the foundation first.

Until the demonstration has been shown to the other developers, Ranked is built as new files plus the smallest
possible changes to files upstream works on. No file is moved, renamed or deleted, and no folder is reorganized. After
that gate the owner chooses: offer the work upstream as pull requests, or continue as an independent fork and
restructure freely.

Proposed: the owner has agreed that a small demonstration is the next step (2026-12-30), but not yet that
restructuring waits for the gate.

## Why this is not obvious

The fork is free to break compatibility, and there is real debt to clear (the proposal's section 9). But upstream
landed 1,146 commits in the 12 days to 2026-12-30, in the runtime, the launcher, the tools and the tests alike. A file
we move stops merging from upstream on the day we move it. Restructuring first would spend the fork's first weeks on
work nobody can see, and would close the first of the two outcomes we want to keep open.

## In practice

- New code goes in new files: `runtime/hle_competitive.c`, `runtime/net_ranked.c`, a `RankedSession` in
  `OpenSmash.Core`, tools under `tools/dev/`, the server in its own repository.
- Changes to `runtime/hle_rb_core.c` and the launcher's surface stay as few call sites.
- Upstream `main` is merged every week.
- Allowed before the gate, because they are small and upstream could take them: running `OpenSmash.Core`'s tests on
  pull requests, and clearing Ranked's variables before a normal start.

## Considered

- **Restructure first:** a cleaner base for the demonstration, at the price above.
- **Never restructure:** keeps the fork cheap for ever, and keeps the debt.

Research: `docs/research/2026-12-30-unified-client-proposal.md`, sections 9 and 11.
