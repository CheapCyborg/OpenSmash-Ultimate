---
status: accepted
date: 2026-12-30
---

# Everything generated is in one workspace, and the game library carries an id

Sources hold nothing generated. A developer's output is in `work/` (or where `OSN_WORK` says); a player's is in the data folder.
The recompiled game is always a library separate from the engine, with an id both must agree on.

Accepted by the project's owner on 2026-12-30. The developer's side exists (phase A); the player's install model is phase G.

## The id

16 hex digits of a SHA-256 over what shapes generated code: processor level, names the engine replaces, register-pass flags, the
generator's text and the interface headers. It is in the library, in `ssbu_game.id` beside it and in the engine. A mismatch is
refused, with the command that rebuilds it.

## Why this is not obvious

- **Text, not syntax trees.** The first version hashed Python's syntax tree. It differed between Python 3.12 and 3.14, so two PCs with
  the same sources disagreed.
- **The compiler is not in the id.** The id says "the engine and the library agree on their interface", which a compiler does not
  change. Its version is recorded beside the library. Whether two players' libraries must come from one compiler is a
  question about determinism online, to be settled before the first release and not hidden in this id.
- **One game, not one per id.** Most changes of id leave the generated C as it was: relinking took 12 s, compiling nothing.
- **The engine needs no game to build.** The one value it took from the dump moved into the library's table (interface 3).

## In practice

- `dev run` uses `work/run/<profile>/`, refuses servers that are not this PC, and never opens a player's install.
- An install will be a program folder that is replaced whole and a data folder that updates do not touch.

## Considered

- **Struct sizes and import names alone:** still checked, but they do not notice changed meaning.
- **Linking the game into the engine:** every engine build then links 1 GB.
