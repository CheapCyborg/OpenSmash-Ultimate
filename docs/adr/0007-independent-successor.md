---
status: accepted
date: 2026-12-30
---

# OpenSmash Next is an independent successor, not a patch series on upstream

This fork becomes its own project, working name **OpenSmash Next**, with its own architecture, installs and data folder.
It keeps no compatibility with existing installs, scripts or upstream's file layout. Files may be moved, renamed and removed.
([0018](0018-an-update-converts-an-old-install.md): an update converts an old install, so that its player need not install again.)

Accepted by the project's owner on 2026-12-30. Supersedes the "no moves before the demonstration" gate of
[0005](0005-demonstrate-first-restructure-after.md) and the framing of [0003](0003-ranked-on-opensmash-engine.md) as a
change offered upstream.

## Why this is not obvious

Upstream landed 1,146 commits in the 12 days to 2026-12-30. From the first move, its changes stop merging and have to be
carried over by hand. The owner chose that price: the foundation (three builds, settings read in 612 places, installs that
are checkouts) costs every later feature, and cannot be replaced in small steps upstream would take.

## In practice

- An upstream fix we want is ported as a change of ours, with its commit named in the message.
- The licence stays GPL-3.0-or-later, and upstream's authors stay credited in `NOTICE.md`.
- The three rules of `CONTRIBUTING.md` hold: nothing derived from the game, clean sources, measured claims.
- The name lives in one place, so that changing it is one edit.

## Considered

- **Stay mergeable:** keeps upstream's pace of fixes, and its foundation.
- **Rewrite from nothing:** throws away a recompiler, a rollback engine and renderers that work.
