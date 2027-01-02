# Tests that play the game

[← Test runs](test-runs.md) · [Building](building.md) · why it is made this way: [ADR 0019](../adr/0019-a-test-starts-in-the-fight.md)

A test is a file in `tests/play/<kind>/`. Windows only so far; it needs the built game (`dev game`). Each run has a save of its own and touches no server.

| To | Run |
|---|---|
| Play one, or all of a kind | `dev play-test menus/pick-and-fight`, `dev play-test fights` |
| See them, and how each went here last | `dev play-test --list` |
| See what has no test | `dev play-test --gaps` |
| Two games against each other | `dev play-test pairs/three-matches` |

**Which kind?** The folder says it, and with it what may be skipped.

| Kind | For | Who fights |
|---|---|---|
| `menus/` | A screen, the input, a setting | Whoever the test picks on the screens. The runner refuses a file that says it otherwise |
| `fights/` | The fight, rollback, what a match leaves behind | The file's `[match]`. Straight from the start-up into the fight (some 3 s), and from its results into the next: no title, no menus, no select screens |
| `whole/` | All of it together, as a player goes | As in `menus/` |
| `pairs/` | What two games know of each other: the handshake, the hashes, a desync, one that leaves or loads long | The file's `[match]`, a bot in each game. Two games, through the menus |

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

Two games: see [`three-matches.toml`](../../tests/play/pairs/three-matches.toml). `[match]` as for a fight (no `level`: bots play). `[run]` takes `matches`, `stalled` (120), `lag` (60: ms one way, made up), `delay` (the input delay
in frames; not said, the handshake takes one that hides the lag and next to nothing is rolled back: say 1), `bot` (`"calm"`: they stay where they stand) and `tie` (true: the last match is expected to go on with a sudden death, which is
played through to the select screen), and `split` (a frame: from there the first game plays a stick the other never hears of, in every fight, until its first resync).
Two keys are for the second game alone, the joiner: `leaves` (a frame: its window is closed as its log says that frame of the fight or the first after it, some 45 frames apart; one match only) and `held` (seconds: it is held that long before each fight, as by a long loading, and goes
on saying that it is there. Its own loading comes after that, so the other waits about as long as it was held: 7.0 s for 7. The other has loaded after 4.3 s and says that it waits after one more: from 6 on that happens while the one is still held). `[expect]` takes `in_step`, the check that matters: each fight's final hashes, which each game writes of the frames that ran on real pads, are the same in both, frame by frame;
`desyncs`, `reports` (each game wrote its report of each fight), `sudden_deaths`, for a `split` `resyncs` (each fight's report in each game: frames came out different, at least so many resyncs, none different 30 frames after the last;
`in_step` holds there too, as the frames a resync runs again get new hashes), `gone` (how many players a game calls gone: with `leaves` it is 1, and then with a reason, at about the frame that game was closed, and the fight has to go on to its own end; with `tie` too, the sudden death is fought alone: without a wait for who is gone, and without calling them gone, reporting or showing it a second time;
without `leaves`, 0), `waited` (goes with `held`: before each fight the one game was held, the other said that it waits for it, and both came to GO!), and of those below `matches`, `rolled_back`, `refused_rollbacks`, `growth_mb`, `growth_handles` and `closes`, asked of each game.
Of a game closed in the fight only `closes` (its exit code is 0 too), `desyncs`, `rolled_back` and `refused_rollbacks` are asked, and `in_step` cannot be: it writes no final hashes. A message box on the desktop fails any pair.

`[expect]`, at least one: `screens` (in this order, others between), `fighters` (`"*"`: whoever), `stage`, `matches` played to their end, `same_fight`, `growth_mb` and `growth_handles` (from six matches on; `result.json` has each match's handles by kind), `rolled_back`,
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
- **One game at a time,** but for `pairs/`. Two share the processor and the card, and neither's numbers count: a pair says nothing about speed.
- **A pair talks over the direct link on 127.0.0.1,** and to nobody else: another address in a log fails it. It does not start beside another game or with less than 9 GB of memory free, and stops when 1.5 GB is left: both are
  "did not get there". Not covered: the relay, a lobby, a room's code, the game's Online mode.
- **A pair cannot take the shortcut:** the handshake asks the select screen's panel who this game's player is, before the shortcut has filled it, and both games then wait for the other for good.
- **`SSBU_FIGHT_HASH` cannot compare two games that roll back:** it counts a frame run again as one more. The final hashes do.
- **To see a pair fail:** `SSBU_RB_TEST_SPLIT=600 SSBU_RB_TEST_SPLIT_KEEP=1` in front of `dev play-test pairs/three-matches`: from frame 600 the first game plays twelve frames the other never hears of, and no resync can join them. `SSBU_RB_TEST_SPLIT_KEEP=1` alone does it to `pairs/split-and-resync`. Another
  `SSBU_RB_SEED` in one of them does nothing: the handshake gives both the host's.
