---
status: accepted
date: 2026-12-30
---

# One table of settings generates the engine's, the app's and the documentation's

`contracts/settings.def` names every setting once, with type, default, range, who may see it and whether it applies live. The
engine's accessors, the app's schema and the reference page are generated from it. `getenv` outside the settings code becomes a
failed check.

Accepted by the project's owner on 2026-12-30 with the architecture. To be built in phase C.

## Why this is not obvious

The engine reads 612 names from the environment and it works: a new switch is one line. But no list of them can be right, the
app keeps a second one by hand, and an unknown or misspelt name is silently nothing.

## In practice

- Order: command line, environment (names derived from the key), launch file, `settings.ini`, default.
- `dev` settings are refused in a release build unless a developer switch is on.
- A setting that changes the fight says so, and both players must have the same.
- Secrets are not settings (0011).

## As built so far (2026-12-31)

The table is `engine/include/engine/settings.inc`: C reads it without a generator, and the app does not read it yet. The environment names are the old
`SSBU_*` ones, not derived from a key. The single `settings.ini` and the refusal of `dev` settings in a release build are not built. More:
"Phase C3 as built" in the architecture.

## Considered

- **A list written by hand in each language:** what we have, and what one reference project has.
- **JSON schema as the source:** C would need a generator all the same, and a table is easier to read and to diff.
