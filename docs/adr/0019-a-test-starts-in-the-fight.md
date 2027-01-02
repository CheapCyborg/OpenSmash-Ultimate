---
status: accepted
date: 2027-01-01
---

# A test that plays the game is a file, and says whether it tests the menus or the fight

A played test is a short file: what to play, how often, and what must be true at the end. One runner plays it. There are four kinds, each in a folder of its own, and the kind decides
what may be skipped. A fight test goes straight to the fight. A menu test never skips a screen. One test does both ways and compares them, so that the shortcut is tested too.

Asked for by the project's owner on 2027-01-01, with the condition that quick tests must not leave gaps. Accepted by them the same day.
**The runner and the shortcut into the fight are built** ([how to use them](../dev/played-tests.md)); the saved state is not. What it rests on: [the research](../research/2027-01-01-played-tests.md).

## Why

The largest part of phase C5 changes about 600 variables of the rollback engine, and one that is missed shows as a desync in the *next* match. Each step has to be checked by playing many matches, so the check must be one
command that is believed. Today it is a script of blind key presses, and at least six runs of one day were lost to it.

## The kinds

| Folder | Question | Starts | May skip | Checks, for example |
|---|---|---|---|---|
| `tests/play/menus/` | Do the screens work? | As for a player, from the title | **Nothing,** and no match put over the picked one | The screens in their order, back again, the fighter and stage picked are the ones that fight, our own in-game menu, no stuck screen |
| `tests/play/fights/` | Is the fight right? | In the fight | Title, menus, select screens (the results are pressed through) | The same fight line by line, rollback, memory and handles over many matches, frame times |
| `tests/play/whole/` | Does it all hold together? | From the title | **Nothing** | Menus, fight, results, next match, back to the menu, close |
| `tests/play/online/` | Do two games stay in step? | Two games on this PC, by a local relay | Says so in the file | Both games' fights the same, one leaving. Never an official server |

(2027-01-01: the last kind is built as `tests/play/pairs/`, over the direct link on 127.0.0.1 and not a relay, which would need the lobby server of another repository. It goes through the menus. One of the two leaving has no test yet.)

The runner **refuses** a file in `menus/` or `whole/` that asks for a shortcut. Every result says its kind and what was skipped ("fight test, menus skipped"), so a fight test that passes is never read as "the menus work".

The launcher is not here: its tests are `tests/core` and `tests/desktop`, without a game.

## What keeps gaps out

- **The shortcut is compared with the real way.** One file in `whole/` picks the fighters and the stage by hand and must give the same fight, line by line, as the same match begun straight away. If that differs, the shortcut is
  wrong, and the fight tests are not believed until it is understood.
- **A list of what is covered.** Every file names the areas it covers. `dev play-test --gaps` lists the areas with no test of the kind they need, and the faults found before that have none. A gap is shown, not forgotten.
- **Three results, not two:** passed, failed, and *did not get there*, with the screen's name and a picture. The last one is never a pass and never a fight that differs.
- **When each runs.** Fights while working on the fight. Menus when a screen, the input or the settings change. All of them before a phase is called finished and before a build goes to anyone.

## In practice

```toml
# tests/play/fights/twenty-matches-rollback.toml     # tests/play/menus/pick-and-fight.toml, one step of it
covers = ["match-end", "repeat", "rollback"]         [[step]]
                                                     screen = "StageSelectScene"
[match]                                              ready = true
fighters = ["mario", "donkey"]                       wait = 30
stage = "battle_field"                               press = ["SRIGHT/25", "A"]   # from Random to Battlefield
minutes = 1                                          to = "CharaSelectScene"

[run]                                                [expect]
matches = 20                                         screens = ["TitleScene", "MainMenuScene", "StageSelectScene", ...]
rollback = true                                      fighters = ["diddy", "*"]    # read from the match itself
                                                     stage = "battle_field"
[expect]                                             closes = true
same_fight = true
growth_mb = 60
refused_rollbacks = 0
```

- **`dev play-test fights/twenty-matches-rollback`** plays one, `dev play-test menus` a folder. `dev test` plays none: it runs many files beside each other, and a game wants the PC for itself. It checks the files and the runner.
- **Presses follow the screen, not a clock.** The runner looks which screen is up, presses, and looks whether it took. A press that was eaten is made again.
- **Adding a test is adding a file.** A new check or step is one function in the runner, and every file can use it from then on.
- **Several short fight tests share one running game,** which saves its start. One that fails is played again alone in a fresh game, and both results are kept: failing only in company is a finding. (Not built: each file starts its own game so far.)
- **The window is shown** unless asked otherwise. The real save and the official servers are never touched.
- **The engine's side is test code:** off unless asked for, without effect on the fight (0001), refused in an online match but for `online/`'s own.

## Order

1. **The runner and the screens by name,** with the first file of `menus/`, of `whole/` and of `fights/` (C5's 20 matches), and the list of gaps. The fights still go through the menus. The seven tools' copies of the presses become one. **Built, Windows only.**
2. **From start-up to the Smash sequence.** Kept only if the comparison of `whole/` passes. **Built, and it passes.**
3. **No select screens:** the next match follows the last one's results. The same condition. **Built, and it passes.** The results stay: they are part of how the game ends a match, and C5 is about that end.
4. **The same fight again from a saved state,** for trying something in a fight.
5. **Later, as needed:** `online/`; a menu test made by playing it once and recording; our own menu drawn without the game and compared with a kept picture.

The menu and whole-way tests come **before** the shortcut, so there is no time in which the menus are skipped and nothing looks at them. If 2 or 3 cannot be done cleanly, the runner goes on through the menus and the files stay as they are.

## Considered

- **One kind of test with a "skip menus" switch:** a passed run then says nothing without reading how it was made.
- **Always through the menus:** no gaps, and 39 % of every run is not the fight. Changes to rollback would be checked less often, which is a gap as well.
- **Python for every test, as now:** each grows a runner of its own. The checks are code; what to play is not.
- **Saved states for everything:** the quickest, but no match begins or ends, and that is what C5 is about.
