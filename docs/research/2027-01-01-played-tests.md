# Tests that play the game: what there is, and the way straight into a fight

2027-01-01, asked for by the owner. Read and measured first; what was built from it, and what turned out otherwise, is at the end. The decision it led to:
[0019](../adr/0019-a-test-starts-in-the-fight.md).

## What there is

- **The pieces are good.** `SSBU_DEBUG_MATCH_LIST` sets fighters, stage and rules of each match. `SSBU_FIXED_SEED` and `SSBU_DETERMINISTIC` make a fight repeat. `SSBU_FIGHT_HASH` writes one line per
  fighter and frame, `SSBU_SPEED` runs faster, `SSBU_RB_NET=loop` rolls back on one PC.
- **Nothing puts them together.** Seven tools press through the menus, each with key presses of its own (`tools/build/{bench,play}.py`, `tools/dev/{rb_bench,relay_pair,stutter_run,pipeline_sweep,occ_linux_check}.py`),
  and so do the trial scripts of phase C5.
- **The presses are blind.** They wait a number of frames and hope the right screen is up. On this day at least six runs of the trial got stuck in the menus (results, character select), and in another a
  press that came late made a fighter begin the match crouched, which looked like a fight that differs.
- **The characters have to be picked although the pick is thrown away:** the match is set by the list, whoever the screens show. So another fighter is loaded for nothing each time.
- **Time:** 39 % of a run of 20 matches is not a fight: 9 s to the first one and 12 s between two, at four times the speed, where a fight of one minute takes 19 s.
- **Of 335 Python test files, one says it needs the game** (`test_build_system.py`), and 139 open an engine source as text (129 when the architecture was written).

## The way straight into a fight

Read from 13.0.5's code.

- **Every screen has a name,** and a screen can be a sequence of others: `BootSequenceScene` (start-up, save), `MenuSequenceScene` (`TitleScene`, `MainMenuScene`), `MeleeNormalSequenceScene` (rules,
  stage and character select, the fight, results). The fight is `MeleeScene`.
- **The engine reads the current one's name already** (`scene_now` in `engine/ui/gpu_news.c`, a copy in `hle_fight_test.c`).
- **Sequences are changed by one function,** main+0x3726240 (the scenes' object, the wanted name, the present name, an argument). It is called from 68 places. The one at main+0x22ec5d4 asks for
  `MeleeNormalSequenceScene` with no argument: by the names around it the main menu's way to Smash. The engine does not hook or call it today.
- **Inside a sequence the next screen is picked by comparing names,** in code of the sequence's own (near main+0x2328dd4 for select screens and unlocks). That is where "the fight next, no select
  screen" and "no results, the next fight" would go.
- **The open question is what the select screens leave behind.** A player's record is made from the select screen's panel (`PLAYER_RECORD_BUILDER`), which the debug match changes just before. With no select
  screen the panels may be empty. What else they fill is not known.

So three steps, each useful when the next one turns out not to work: **wait for the screen, not for a time** (sure: the name is there); **ask for the Smash sequence from the title**
(likely: the same call the menu makes); **leave out select and results** (to be tried).

A fourth, apart: **begin the same fight again from a saved state.** Rollback saves and loads whole states (`SSBU_RB_AUTO` does it again and again in one fight). A state of the fight's first frame would begin it again in well
under a second. It serves trying something in the fight; it proves nothing about what a match leaves behind, as no match ends.

## What others do

Seven recompilation projects kept beside this one were searched, and three Smash tools on the web. Read, not run.

- **Jumping to a screen: Kalamar** (Splatoon 3, MIT) does it in the gentlest way. It lets the game start as always, waits for the game's own request for its first screen, and changes the **name** in that one request
  (`engine/runtime/scene_start.c`); then the hook is off. Everything else the game does at that point stays. Our function has the same shape, so this is the first thing to try, before calling it ourselves. Two warnings come with it: some
  screens only work after another screen has prepared something (its story mode stays on a transition for that reason), and the jump needs an address per version of the game.
- **Presses that follow the screen.** `libmelee` (Melee) decides each press from the screen that is up, and counts a fighter as picked when the game says so, not when the button was pressed
  ([menuhelper.py](https://github.com/altf4/libmelee/blob/main/melee/menuhelper.py)). **mkw-recomp** ties presses to a screen's name and repeats the last one *until* the next screen begins, after a benchmark had stuck on an eaten press
  (`runtime/input/input_script.c`). **LASRecomp** presses at fixed frames, as we do today.
- **Kinds of test, kept apart: Recompia** has three (server only, real client without a picture, real picture) and says for each fault which kind can prove it. Its quick kind may not even say "passed", only "observed". A fault list names what has no
  test, and a command counts it (`tools/coop-test/regressions.md`, `regression_coverage.py`). A case that fails in a shared run is played again alone, and both results are kept.
- **A reason for each run of the game: mkw-recomp** asks for one and points to something quicker where there is it: a recorded frame replayed without the game (`tools/runner/need.py`, `tools/test/replay.sh`). Its own menus are drawn without the game and
  compared with kept pictures.
- **A test made by playing:** totk-pc-recomp and Kalamar write what a person presses as a script that can be played back.
- **Talking to the running game:** SavageWindRecomp has a local socket with commands such as "go to", "press", "picture" (`docs/CONTROL.md`), for developers only. Handy for looking around; a file is better for a test that has to be the same tomorrow.
- **Not found:** anyone who starts Melee or Ultimate straight in a match. The training modpack for Ultimate has saved states inside training and documents no jump; Slippi's public read-me says nothing of one.

What is taken from it: the change of the name in the game's own request, presses by screen, kinds kept apart, the list of gaps, the retry alone. Nothing of their code. **Of our own:** the same match played both ways and compared, which none of them has; their
shortcuts are trusted.

## What building the runner showed

- **`p1=cpu` never made player 1 a CPU.** The word was taken for a fighter's name, no fighter has it, and a Mario with nobody at the controls stood there. So the fight of `dev bench match` has an idle player 1. It was left
  so, without the word, to keep the numbers comparable; in a played test player 1 is a CPU now.
- **A title left alone goes to `HowToPlayScene` and into a fight by itself.** A test that only waited for `MeleeScene` passed without a single press. The runner now calls that "did not get there".
- **A costume that is not said is the one the cursor left.** Donkey Kong fought in five costumes in 20 matches, and in the benchmark the new presses gave Fox costume 4 instead of 0: 10 pipelines made in play and about 60 MB more,
  which looked like a loss of the engine's. Every tool that sets a match now says `c1=0,c2=0`.
- **Between two fights** about 6 s pass at speed 4 instead of about 12, since the presses follow the screens.
- On the stage screen, the stick held right for 24 or 25 frames goes from Random to Battlefield; 6 and 10 stop at the random Battlefield forms, 18 at the random Omega forms.
- Player 2, left at Random, is another fighter each run, and so is a stage left at Random.

## The way in, as it turned out

Read from 13.0.5's code and tried in the game the same day. Built in [`hle_shortcut.c`](../../engine/game/fight_test/hle_shortcut.c).

- **The start-up asks for `MenuSequenceScene` by main+0x3726240,** and the name changed in that one request to `MeleeNormalSequenceScene` is all it takes: the rules screen comes up, no title, no main menu.
- **That alone is not enough.** The character select then stops the game (a list read past its end, `std::out_of_range`): something the main menu leaves is missing, probably who holds which controller. Not looked into, as that screen is skipped.
- **The Smash sequence goes by numbers.** Each step is a function that opens its screen, waits for it, and writes which step is next: 2 rules, 4 stage, 5 fighters, 6 the fight with its results, 7 unlocks. The step under way is at the object's
  +0xd0, its frames at +0x124. A function that finds 0 frames and writes 6 has skipped its screen; the game does everything else itself.
- **Corrected:** the code near main+0x2328dd4, which was taken for this sequence above, is the Home-Run Contest's. Smash's is main+0x2334830 to 0x2336340.
- **What the select screens leave behind is little.** Without them the match starts with nobody in it. Both ways' panels were written out and compared: the rules (time, 2:30), then for each player the place, the type, the controller, the fighter and the
  costume, in two copies. The match's own clock has to be set as well.
- **A match picked by hand and the same one set up this way are the same for all 9,000 frames,** items and hazards included. The first two comparisons were not, and both were worth it: the fixed random state was given to debug matches alone, so that a
  match picked by hand was never repeatable; and the clock stood at 1:00 instead of 2:30, which the computer's player takes into account from its first decision.

- **Time outside the fights is 25 % now, from 39 %,** at four times the speed: 3 s to the first match, and 5 s between two fights instead of 12. The plan asked for less than 20 %. What is left is the results screens, which the
  plan for C5 wants kept.
- **With rollback off, this match is a tie** and ends with two seconds of sudden death. The comparison of the 20 fights stops at the clock, so the area `sudden-death` still has no test.

## Not known

Whether the music is the one a picked stage would have. Other rules than a new save's (stock, teams), three and more players, and other versions of the game. Why the character select needs the main menu. Linux and macOS: the change of sequence is called
directly, which a hook meets on Windows alone.
