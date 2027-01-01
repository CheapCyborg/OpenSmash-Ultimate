# Tests that play the game

[← Test runs](test-runs.md) · [Building](building.md) · why it is made this way: [ADR 0019](../adr/0019-a-test-starts-in-the-fight.md)

A test is a file in `tests/play/<kind>/`. Windows only so far; it needs the built game (`dev game`). Each run has a save of its own and touches no server.

| To | Run |
|---|---|
| Play one, or all of a kind | `dev play-test menus/pick-and-fight`, `dev play-test fights` |
| See them, and how each went here last | `dev play-test --list` |
| See what has no test | `dev play-test --gaps` |

**Which kind?** The folder says it, and with it what may be skipped.

| Kind | For | Who fights |
|---|---|---|
| `menus/` | A screen, the input, a setting | Whoever the test picks on the screens. The runner refuses a file that says it otherwise |
| `fights/` | The fight, rollback, what a match leaves behind | The file's `[match]`. Straight from the start-up into the fight (some 3 s), and from its results into the next: no title, no menus, no select screens |
| `whole/` | All of it together, as a player goes | As in `menus/` |

**Three results.** *Passed*; *failed*, with what was wrong; *did not get there*: the run stuck or went elsewhere, so nothing is said about what it was to test. `work/reports/played/<kind>-<name>/` has the log,
`result.json` and a picture of the window where it stuck.

## Writing one

A fight: see [`twenty-matches-rollback.toml`](../../tests/play/fights/twenty-matches-rollback.toml). `[match]` takes `fighters`, `stage`, `form`, `minutes`, `stock`, `level` (the CPU's); `[run]` takes `matches`, `rollback`, `speed` (4; 0: as fast
as it goes), `menus` (true: through the title and the select screens after all, where the cursor picks and the pick is replaced) and `stalled`, the seconds without news after which it is given up (60).

A way through the screens: see [`pick-and-fight.toml`](../../tests/play/menus/pick-and-fight.toml). Steps are done in turn:

| Key | Meaning |
|---|---|
| `screen` | Wait until the game is on it, by the game's own name. A run's log lists them: `[seq] screen ...` |
| `mark` | Wait for `match:<n>` (set up), `fight:<n>` (its first frame) or `over:<n>` (its end) |
| `ready` | Until the screen is drawn whole (the two select screens) |
| `wait` | Game frames after that |
| `press` | Keys in turn, as `SSBU_SEQ` has them: `"A"`, `"SRIGHT/25"` holds the stick for 25 frames |
| `to` | A screen or a mark. The last press is made again, every `again` frames (90), until it led there |

`[expect]`, at least one: `screens` (in this order, others between), `fighters` (`"*"`: whoever), `stage`, `matches` played to their end, `same_fight`, `growth_mb` and `growth_handles` (from six matches on), `rolled_back`,
`refused_rollbacks`, `closes`, and in `whole/` `same_as_shortcut`: the match picked on the screens is played a second time by the shortcut, and has to be the same fight frame by frame. A new one is a function in `CHECKS`, [`tools/build/played.py`](../../tools/build/played.py).

`covers` names rows of [`areas.toml`](../../tests/play/areas.toml). A new area, or a fault worth a test, gets its row there first: it is then a gap until a file covers it.

## Good to know

- **A title left alone begins a demo after some seconds, which is a fight.** A run that ends there did not get there.
- **The CPU and the stage are random** until they are picked: `"*"`, or pick them.
- **What a match does not say, the cursor decides.** The runner sets the costumes for that reason.
- **The shortcut is trusted because it is compared.** After a change to it, or a new version of the game: `dev play-test whole/by-hand-or-shortcut`. How it works: the top of
  [`hle_shortcut.c`](../../engine/game/fight_test/hle_shortcut.c).
- **Presses from the title to a fight are in one place,** [`tools/build/menus.py`](../../tools/build/menus.py). The benchmarks and the other tools use them too. They stop as the match is set up; one that came later once made a fighter
  begin crouched.
- **One game at a time.** Two share the processor and the card, and neither's numbers count.
