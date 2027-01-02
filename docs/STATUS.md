# Status

Where the project stands. This file says what is true now; what was fixed and changed is in [`CHANGELOG.md`](../CHANGELOG.md), history in git, findings in [`research/`](research/), decisions in
[`adr/`](adr/). Last updated 2027-01-02.

## Objective

**OpenSmash Next** (working name): an independent successor to OpenSmash-Ultimate on a new foundation. The plan is
[`architecture/target-architecture.md`](architecture/target-architecture.md), accepted by the owner on 2026-12-30.

## Phase

**Phases A (build), A2 (shaders), B1 (engine source organisation) and C1 (start and stop of the engine) are finished. The owner played C1 and accepted
it on 2026-12-31. C2 (events) and C3 (settings) are built and checked; the owner and a friend played four games on them over the internet (2026-12-31).** Phase C has five parts, in section 21 of the
architecture. **C4 (log and diagnostics) is built and checked**, both halves. **C5 (lifetimes) has begun:** the repetition it is
measured by is two played tests, the three leaks it showed are closed, and the first five of six parts of `rollback/` have their lifetime. A2 has not been run on other cards yet.

**A test build for a friend can be made** (`tools/release/make_test_build.py`, [`dev/building.md`](dev/building.md)): a zip that is closed to the official
servers and touches no other install. The first is the pre-release `next-test-1` on the fork: the owner built it from nothing in the app and
played four games with a friend over the internet, which "feels like a local match" (2026-12-31, the owner's word; their logs were not read).

C4, first half: the engine speaks through one log (`engine/include/engine/log.h`): a tag and a level to each line, one write, the last 4 MB kept in memory. A crash report ends with
the log's last 200 lines. No message's words changed. `tools/repo/log.py`, run by the tests, keeps other prints out. What differs from the plan: "Phase C4 as built" in the architecture.

C5, so far: 20 matches are played in one process, with rollback off and on, and handles and memory are read at the same place of each. Three things were left behind by every match and no
longer are: the host's handles of four ended guest threads (`engine/kernel/kernel.c`), 2.5 MB of the GPU's page table (`engine/sdk/hle_nv.c`), and with rollback 2 MB of copies of stacks that
are gone (`engine/rollback/hle_rb_state.c`). The loop mode ends a match as an online one does now. What was measured, and how: [`research/2027-01-01-what-a-match-leaves-behind.md`](research/2027-01-01-what-a-match-leaves-behind.md).

**C5, `rollback/`, part 1 of 6 is built:** what a fight counted for its report is one structure (`FightCounts`, `engine/rollback/hle_rb_core.c`), at zero as a fight begins and again after it, by two new
events, `EV_FIGHT_START` and `EV_FIGHT_OVER`. Three lines of the report had told the sum of all fights since the start and tell this fight's now. The six parts, their order and why there is no `core/lifetime.h` yet: "C5's work on
`rollback/`" in the architecture. New there, and for the owner to accept: a fight is a lifetime of its own inside a match, as a sudden death is a second one.

**Part 2 of 6 is built:** what the two games found of each other (the resync, the hashes compared, what a desync's report is made of) is one structure, `FightFound` in the same file. It begins clean in one
place, at the net's first step of a fight, and is gone after the fight; after a tie it stays until the sudden death begins or none came, as the match's report reads it. What a match reports is unchanged. "Part 2 as built" in the architecture.

**Part 3 of 6 is built:** the fight as it is played (the pads and who has them, the wait for a player, the pace, the catch-up under way) is one structure, `FightPlay` in the same file. It begins in one place beside
`FightFound` and ends with it. A fight's pad reads before the net's first step get none of the last fight's pads any more. "Part 3 as built" in the architecture.

**Part 4 of 6 is built:** before and after a fight are four structures in the same file, as they are four stretches of a match: `BeforeFight` (a set-up to GO!), `LostPlayers` (a fight to the next), `TieHold` (a tie to its sudden
death) and `AfterFight` (the results). Each begins whole in one place, and nothing of the match before is left in it. No frame of a fight changes. "Part 4 as built" in the architecture.

**Part 5 of 6 is built, in two pieces, both reviewed and committed.** 5a: what a set-up left for its match is one structure, `MatchSetUp` in the same file, and a match ends in one place for each of its two ends: `match_decided` (its last fight is over, no sudden death follows) and `match_left` (its results are done
with, or the next match is set up). 5b, a move and nothing else: what the games agreed is `Handshake`, a match of the Online mode `OnlineMatch`, a match watched `Watched`, 43 variables. Nothing of an Online match can be played here, so its clears stay where they were. No frame of a fight changes.
"Part 5a as built" and "Part 5b as built" in the architecture.

**Tests that play the game** (ADR [0019](adr/0019-a-test-starts-in-the-fight.md), parts T1 to T3 and T5 built): `dev play-test` plays the files of `tests/play/`, which are of a kind each: `menus/` and `whole/` skip nothing, `fights/` go
straight from the start-up into the match they set (`engine/game/fight_test/hle_shortcut.c`), and one test in `whole/` holds that shortcut to a match picked by hand. C5's 20 matches, rollback off and on, are two of them. A run that stuck says "did not get there", not "failed". The presses follow the screen's name, and there is one copy of them. `pairs/` (T5) starts two games on this PC that play each other over the direct link on 127.0.0.1, with a slow link made up, and compares each fight's final hashes frame by frame. It can close one of them in the fight (`one-leaves`) and hold one before it (`slow-loading`). [How to use it](dev/played-tests.md).

C4, second half: the crash handlers, their reports and the minidumps are in `engine/diag/crash.c`, moved out of `engine/core/host.c` without a change of logic.

C3: every switch and saved setting of the engine is in one table (`engine/include/engine/settings.inc`), and a switch without a row does not compile. What the
player sets is in one file, `config/settings.ini`, instead of `display.ini` and a dozen `online_*.txt`; the game, both launchers, the web launcher and the scripts
read and write it the same way. It holds only what was set. An old install's files are taken over once, by whichever starts first, and kept in `config/old/`. The
page [`reference/settings.md`](reference/settings.md) is made from the table. What differs from the plan and what is left: "Phase C3 as built" in the architecture.

C2: core systems say what happened (`engine/core/events.h`), and the features under `engine/game/` listen, each in its own file. No file outside `game/`
names a feature any more; `tools/repo/events.py`, run by the tests, keeps it so, and run by hand lists who listens to what. What was left and why: "Phase C2
as built" in the architecture.

C1: the engine starts through one list of stages (`engine/core/host.c`) and ends through `rt_exit` (`engine/core/exit.h`). What it changed for players
and what it left: "Phase C1 as built" in the architecture. **Upstream's v0.6.8 is merged** (2027-01-01); the owner wants to stay up to date with upstream.
v0.6.7 changed the game id once, on purpose, from `1c0d182f780eefce` to `018875c665da6765`: four more wrapped functions and one line of the recompiler. A game
library from before needs `dev game` once.

B1, in short:

- `runtime/` is `engine/`, one folder per subsystem. Moves only: nothing renamed, nothing split.
- Every build takes its sources from `tools/source_inventory.py`, by folder. No source is named in a list.
- The app knows an install by `engine/` alone. One with `runtime/` is not taken any more.
- `tools/repo/includes.py`, run by the tests, says which folder may include which. 78 includes went the wrong way then, 66 do now: they are in
  `tools/repo/include_breaks.txt`, in batches, and the list may only get shorter.

**A first cleanup is done (2026-12-31), part of B5 taken early.** The root has 17 files instead of 30: the install, play, mods and launcher
scripts are gone, and so is `launchers/`. The few the app needs on Linux and macOS are in `tools/linux/` and `tools/mac/` (`install.sh`,
`play.sh`); it no longer unpacks copies of its own. The guides are in `docs/player/`, `docs/dev/` and `docs/reference/`.

## Verified

On one Windows PC, 2026-12-30; numbers, methods and gaps in
[`research/2026-12-30-phase-a-build-foundation.md`](research/2026-12-30-phase-a-build-foundation.md):

- `dev setup`, `doctor`, `game`, `build`, `run`, `test`, `bench` and `clean` work ([`dev/building.md`](dev/building.md)).
- Clean engine build 7.3 s; nothing changed 0.4 s; one source 0.7 s.
- The game library is built from a real dump, carries an id, and a mismatched one is refused.
- The game starts and plays a CPU match on it: 600 frames, none late.
- Linux: the engine builds and loads a made-up game library, in a container. The real game was not run there.

Phase A2, on the same PC (RTX 4090), one run each:

- Preparation from nothing 146 s for 84,613 pipelines (163 s for 31,041 before); with nothing to do 4 s (66 s).
- No draw left out in menus and matches, also with 300 pipelines held back (553 before). Same fight hash as the old engine.
- A driver's cache that was emptied is noticed at the start and made again before the menus. What was prepared beside an open game is found again.
- In the desktop app (`dev app`, a test install of its own): preparation from nothing 152 s, then Play starts the game with nothing to compile.
  Opened again, it prepares nothing.
- A driver that keeps nothing, or another open game, does not make the game prepare again and again. A game that starts itself again finds what it prepared.

Phase B1, on the same PC, 2026-12-31 ([what it found](research/2026-12-31-phase-b1-moves.md)):

- The benchmark match has the same fight hash as before the first move. The game's generated C is byte for byte the same.
- `dev bench compare` against `be4b0a2d`: build, startup and match within the thresholds; no late frame.
- 214 engine test files: none failed. The app's tests (`tests/desktop`, `tests/core`) pass. `dev app` opens on its test install.
- Linux, in a container: `dev build` and the older build both make the engine, and it loads the made-up game library.

The merge of v0.6.8, on the same PC, 2027-01-01:

- Twelve commits, six places in five files settled by hand. Two were more than words: the rollback core still calls no menu (the notice has a second line for the mods' names), and the storing of the shaders at the
  end of a preparation keeps our way and gets upstream's limit of two minutes. The game id is the same, so no game library has to be made again.
- The game: three matches with rollback, the same line by line, none refused; the menus; the new comparison of mods in the log.
- The whole suite: of 341 test files 304 pass and 34 skip themselves. `tests/desktop` failed on a folder name of upstream's new check, and passes since (13 minutes); `test_installer.py` needs Windows' own `whoami`, which Git Bash hides,
  and its failing test passes from PowerShell; `tests/launcher_localization` fails, as before the merge.
- Linux, in a container: 125 of 129 sources compile, as before. `test_mod_play.py`, `test_shader_pack.py`, `test_compact.py`, `test_fight_test.py` and `test_played.py` pass there.

The merge of v0.6.7 and phase C1, on the same PC, 2026-12-31:

- The real game, each way out once: the window closed (also 0.6 s after the start), Quit, a restart: code 0 in 0.1 to 0.2 s, the reason in the log, a setting
  changed just before is kept. No game library: code 4. The game's files missing: code 3. A crash: code 5 and its report.
- The benchmark fight is the same, line for line, before the merge, after it and after C1.
- `dev bench compare` against `be4b0a2d`: build, startup and match within the thresholds; no late frame in the match (the owner's run, on a quiet PC). With another
  program using a third to half of the graphics card, up to 12 % of the frames were late, with the engine from before C1 too.
- 293 engine test files pass, 35 skip themselves; the app's tests pass on the merge. Linux, in a container: both builds and the tests of what changed.

Phase C2, on the same PC, 2026-12-31:

- The benchmark fight is the same, line for line, before and after (1,634 lines). The game id is unchanged: no game library is built again.
- `dev bench compare` against `be4b0a2d`: startup and match within the thresholds; no late frame.
- The engine's test files pass, and the app's `tests/core`. `tests/desktop` was not run.
- Linux, in a container: the changed sources compile (four that need Direct3D's or SDL's headers were not tried), and the tests of what changed pass, with those that Windows skips.

Phase C3, first half, on the same PC, 2026-12-31:

- The benchmark fight is the same, line for line, as before (1,634 lines). The game id is unchanged: no game library is built again.
- Each read was compared with the one it replaces, by script: the same names in the same order, and the same defaults.
- `dev bench compare` against `be4b0a2d`: match and startup within the thresholds, no late frame. Startup is 2.53 s, as in the runs just before C3 (2.4 to 2.6 s).
- 228 engine test files: 202 pass, 24 skip themselves. The other two (`test_installer.py`, `test_compile_ladder.py`) failed one test each beside many others, and
  that test passes alone. Five of the 202 passed only when run again beside fewer. The app's tests were not run; its code did not change.
- Linux, in a container: 121 of 125 sources compile. The other four fail before C3 too, and 52 test files give the same results before and after.

Phase C3, second half (`config/settings.ini`), on the same PC, 2026-12-31:

- The real game carries an old install's files over and starts on them. The benchmark fight is the same, line for line (1,634 lines), and no frame was late; the game
  id is unchanged.
- One test runs the engine's own code, the app's and the scripts' on the same made-up old installs: whichever comes first, the files left are the same, and each reads
  what another wrote.
- `dev bench compare` against `be4b0a2d`: the match within the thresholds.
- The app's tests pass: `tests/desktop` whole (then its settings groups again after the last change), `tests/core`, `tests/launcher_settings`. 226 engine test files: 201 pass,
  24 skip themselves; one failed on an outdated expectation and passes corrected, as do the Windows installer's.
- Linux, in a container: 122 of 126 sources compile, the other four as before; 59 test files give the same results before and after, and the new one passes.

Phase C4, first half (the log), on the same PC, 2026-12-31, with the owner's own game open in a menu beside it:

- Every message was compared with the one it replaces, by script: 1,917, the same words and values.
- The benchmark fight is the same, line for line (1,634 lines). The game id is unchanged: no game library is built again.
- The last commit's engine and this one in turn, two runs each: no late frame, frame times the same (p99 17.1 to 17.3 ms), memory 3,951 and 3,974 MB before, 3,957 and
  3,975 MB after. `dev bench compare` against `be4b0a2d` calls the memory worse (+6 %), for the last commit's engine too. Startup within the thresholds.
- The real game crashed on purpose (`SSBU_CRASH_TEST`): code 5, and the log's last lines are in the report.
- 333 engine test files. Two fail as before the change: `test_upper_halves.py`, and `test_shader_aot.py`, of which one group hangs while a game is open; its other
  groups pass. A few fail beside many others and pass alone. `tests/core` passes, with new checks that a report's lines give no player's name away. `tests/desktop` was not run.
- Linux, in a container: 123 of 127 sources compile, the other four as before; 123 test files give the same results before and after, and the new one passes.

Phase C4, second half (the crash handler's move), on the same PC, 2026-12-31:

- Compared by line with the file it came from: only the names two files now share, and the includes, differ. The game id is unchanged.
- The real game crashed on purpose twice, by a write to address 0 and by a read of an unmapped guest address: code 5, a report and a minidump each. The first report reads like
  the one from before the move, numbers aside.
- The benchmark fight is the same, line for line (1,634 lines), with no late frame.
- 333 engine test files: those that read the moved code were pointed at its new place. `test_upper_halves.py` and one group of `test_shader_aot.py` fail as before; `test_h264_ahead.py` and
  `test_compile_ladder.py` failed beside many others and pass alone. `tests/core` passes. `tests/desktop` was not run.
- Linux, in a container: 124 of 128 sources compile, the other four as before; 133 test files give the same results before and after.

Tests that play the game, on the same PC, 2027-01-01:

- `dev play-test fights`, by the shortcut: 20 matches with rollback off in 301 s (as fast as it goes) and 20 with it on in 413 s (speed 4); through the menus they took 521 and 488 s, both at
  speed 4. All 20 fights the same line by line in each; 20 of 20 rolled back, no rollback refused. Handles do not grow (691 at match 2, 685 at match 20; with rollback 708 at match 4, 704 at
  match 20). Memory from match 5 to match 20: +34 MB with rollback off, going up and down by as much on the way, and +10 MB with it on.
- Two games (`pairs/`, 60 ms one way, input delay 1), on the engine with part 1 of `rollback/` in it. `three-matches`, 281 s: 2,409, 2,372 and 2,320 frames in both games, none different; some 390 rollbacks a fight in one game and 690 in the other, none
  refused; a report of each fight in each game, both closed with exit 0, no address but 127.0.0.1 in the logs. `sudden-death`, 140 s: a tie and its sudden death, 2,613 and 1,182 frames, none different, a report of both fights. With the games split on purpose
  (`SSBU_RB_TEST_SPLIT=600`, kept) `three-matches` fails: fight 1 differs from frame 611 on.
  `split-and-resync`, 187 s: the same split without "kept", in each of two fights. Found at logic frame 609, one resync in each game, alike again from 616 at the latest and to the end (2,314 and 2,351 frames, none different in the final hashes). The reports say 1 and 2 frames
  different in the first fight, 2 and 3 in the second: each fight its own, nothing carried over. It is the "before" for part 2 of `rollback/`.
- One of two games alone, one run each, on the engine with part 3 of `rollback/` in it, no engine file changed. `one-leaves`, 101 s: the joiner's window is closed at logic frame 1,228 and it ends with exit 0. The host stands still for 7.9 s at frame 1,237, calls
  player 2 gone after frame 1,230 ("nothing came from their game for 8 seconds": a closed game says no goodbye), plays on to frame 3,600, writes its report and closes with exit 0, with no message box open. That fight ended in a tie, and the game was closed before the sudden death's GO!.
  `slow-loading`, 99 s: the joiner is held for 7 s, the host waits 7.0 s for it, both come to GO! at logic frame 216, 2,233 final hashes are in both games, none different, nobody is called gone, both exit 0. `three-matches` still passes on the changed runner, 281 s.
  Before GO! the `pairs/` tests show some 47 frames a second: with their input delay of 1 each game waits for the other on nearly every frame of the entrances, 3.7 to 4.1 s in all. With the automatic delay (5 at this lag; one trial run, its file not kept)
  the host waits 0 s and the joiner 1.0 s, most of it in the first second and a half.
  `test_played.py` passes (36 tests); its new checks were seen to fail with the runner broken 28 ways.
- The shortcut against a match picked by hand (`whole/by-hand-or-shortcut`): the same for all 9,000 frames of a 2:30 match. To get there, the fixed random state had to be given to every match of a
  test run, not to debug matches alone, and the clock to be set to 2:30.
- `menus/pick-and-fight` (11 s) and `whole/two-matches` (two fights picked by hand and back to the main menu) pass, and close well. Two runs made to stick said "did not get there", with the
  screen's name (before the shortcut).
- `dev bench match`, the shared presses against the old ones on the same engine, two runs each: no late frame, memory 4,058 and 4,026 MB against 4,042 and 4,064, p99 17.7 and 17.8 ms against 17.4 and 17.1. The accepted
  baseline (3,737 MB, `be4b0a2d`) is older than all of this.
- Tests: 32 files that read the changed sources pass (443 tests), `test_played.py` (new) included. Linux, in a container: 125 of 129 sources compile, the other four as before, and seven related test
  files pass; the shortcut's order among the start-up listeners was changed after that. The README's commands for a fight at once were run as written, in PowerShell.

Phase C5, what each match left behind, on the same PC, 2027-01-01:

- 20 matches in one process, rollback off: handles do not grow (674 at match 2, 670 at match 20; before, about 4 more a match), and the fights are the same. Memory grows by about 4 MB
  a match still, all of it fighters loaded for the first time.
- A rollback match in loop mode, with a fixed seed, the last commit's engine and this one: 193 rollbacks each, none refused, the fight's log the same byte for byte. Rollback frame 3.83 and 3.80 ms
  (median), p99 5.48 and 5.73 ms; one run each. With a thread made every 40 ms both refuse the same 19 loads; the old one ends with 1,720 handles open, this one with 735.
- Tests: `test_kernel_threads.py` (new checks) and `test_gpu_address_space.py` (new), each seen to fail with the change broken; 48 more that read the changed folders. Linux, in a container: the
  same two and ten more pass, 124 of 128 sources compile, as before. `test_kernel_waits.py` fails there at the same lines with and without the change. `tests/core`, `tests/desktop` and the whole
  suite were not run.
- 20 matches with rollback on (loop mode): none refused, handles 713 at match 2 and 706 at match 20, memory level from match 8 on. Every fight is the same but one, which a press of the
  test's own script began crouched. One rollback match with a fixed seed, the last commit's engine and this one: the same byte for byte, rollback frame 3.28 and 3.39 ms (median), p99 4.51 and
  4.97 ms, one run each. The 32 test files that read the changed sources pass, `test_rb_empty_chunks.py` (new, seen to fail with the change broken three ways) included; in a Linux container
  nine related ones, and 124 of 128 sources compile, as before.
- `dev bench match`, one run, before the rollback changes: no late frame, p99 17.1 ms, memory 3,963 MB (+6 % against `be4b0a2d`, as before this change).

Phase C5, part 1 of `rollback/` (what a fight counted), on the same PC, 2027-01-01:

- The move alone was compared by script: with the structure's name taken off, every line but the declarations is the old one. The game id is unchanged.
- `fights/twenty-matches-rollback`: passed in 413 s. All 20 fights are the same line by line as in the run before the change, 20 of 20 rolled back, none refused. Handles 709 at match 2, 702 at match 20; memory 4,749 MB at
  match 5, 4,766 at match 20.
- Three matches with the report asked for in each, the last commit's engine and this one: pad reads of player 1 a frame 1.10, 2.56, 4.02 before and 1.10 each time now; rollbacks (290) and frames run again (590) the same.
- The benchmark fight is the same byte for byte (1,634 lines), no frame late, p99 17.0 ms and 4,154 MB with both engines. `dev bench compare` against `be4b0a2d`: all the same but the memory, +11 %, for the last commit's engine too.
- The rollback benchmark, one run each: rollback frame 3.67 and 3.76 ms (median), p99 5.10 and 4.97 ms, 193 rollbacks each.
- 118 test files that read the changed folders: 111 pass, 7 skip themselves; `test_rb_page_hash.py` passes. `test_rb_fight_counts.py` (new) was seen to fail with the change broken four ways. Linux, in a container: the
  three changed sources compile, and seven related test files pass.

Phase C5, part 2 of `rollback/` (what the two games found of each other), on the same PC, 2027-01-01:

- The move alone was compared by script, as part 1's: every line but the declarations is the old one. The game id is unchanged. `pairs/split-and-resync` passes on it.
- On the whole of it, `dev play-test pairs`: `split-and-resync`, `sudden-death` and `three-matches` pass, seven fights, none different in the final hashes, no rollback refused. In `split-and-resync` each fight's own DESYNC lines are
  its count (1 and 1 in one game, 2 and 3 in the other), one resync a fight, and the second fight begins at "RESYNC 1": the same rule as in the run kept from before.
- `fights/twenty-matches-rollback`: passed in 416 s. All 20 fights are the same line by line as in part 1's run, 20 of 20 rolled back, none refused. Handles 708 at match 4, 702 at match 20; memory 4,740 and 4,760 MB.
- Nothing wrote to the structure between two fights in any of these runs (a line in the log would say so).
- The engine of `04c8a20a` against this one, one run each. The benchmark fight: the same byte for byte (1,634 lines), no frame late, p99 16.98 and 16.85 ms, 4,164 and 4,158 MB; `dev bench compare`: all the same. The rollback
  benchmark: the fight's log the same byte for byte, 193 rollbacks each, rollback frame 4.18 and 3.98 ms (median), p99 5.99 and 5.71 ms. This one had `7fb43a9c` (shaders) in it too, committed meanwhile.
- 121 test files that read the changed folders: 114 pass, 7 skip themselves. `test_rb_fight_found.py` (new) was seen to fail with the change broken seven ways.

Phase C5, part 3 of `rollback/` (the fight as it is played), on the same PC, 2027-01-01:

- The move alone was compared by script: every line but the declarations is the old one. The game id is unchanged. `pairs/split-and-resync` passes on it, 11,069 final hashes as in part 2's run.
- With the logic, `dev play-test pairs`: all three pass, seven fights, each with one report and one verdict, as many rollbacks as in part 2's run, no rollback refused. 36,690 final hashes are in both runs, none different.
  `fights/twenty-matches-rollback` passed in 412 s: the 20 fights are the same line by line as in part 2's run. Handles 708 at match 4, 704 at match 20; memory 4,750 and 4,766 MB.
- The engine of `f4a6a4b0` against it, one run each. The benchmark fight: the same byte for byte (1,634 lines), no frame late, p99 16.85 and 17.06 ms, 4,129 and 4,157 MB; `dev bench compare`: all the same. The rollback benchmark: the
  fight's log the same byte for byte, 193 rollbacks each, rollback frame 3.17 and 3.25 ms (median), p99 4.44 and 4.36 ms. The benchmarks were not run again with the early pad reads.
- With the early pad reads: the three pairs pass, 36,708 final hashes in both runs, none different. **The 20 matches failed once and passed once.** In the run that failed, match 5's random numbers were others than in the run before (both
  fighters were the same on every frame), and the test counted 19 fights and 21 handles more. Neither came from the pads, as no early read was logged: see "Known issues". The second run passed in 413 s, the 20 fights the same line by line.
- 123 test files that read the changed folders: 116 pass, 7 skip themselves. `test_rb_fight_play.py` (new) was seen to fail with the change broken 16 ways.
- Linux, in a container: the file compiles, and its seven nearest test files pass.

Phase C5, part 4 of `rollback/` (before and after a fight), on the same PC, 2027-01-02:

- The move alone was compared by script: every line but the declarations is the old one. The game id is unchanged. The benchmark fight is the same byte for byte; `pairs/slow-loading` and `pairs/one-leaves` pass on it.
- With the logic, `dev play-test pairs`: all five pass, in 13.5 min. Against the runs kept from part 3, `split-and-resync`, `sudden-death` and `three-matches` have 37,247 final hashes in both, none different; each fight has one report
  and one verdict. In `slow-loading` both games say GO! at logic frame 216, one held for 7 s; in `one-leaves` the lost player is said once and the fight goes on to its end.
- `fights/twenty-matches-rollback`: passed in 413 s. The 20 fights are the same line by line as in part 3's run, as far as both go. Handles 687 at match 4, 704 at match 20, 21 of them taken at once at match 13 (see "Known issues"); memory 4,745 MB at match 5, 4,752 at match 20.
- The benchmark fight: the same byte for byte (1,634 lines), no frame late, p99 16.83 ms, 4,162 MB. `dev bench compare` against `be4b0a2d`: all the same but the memory, +11 %, as since part 1. The rollback benchmark, the engine of
  `f74a23a3` against this one, one run each: the fight's log the same byte for byte, 193 rollbacks each, rollback frame 3.50 and 3.34 ms (median), p99 5.21 and 4.79 ms.
- No rollback was refused, and nothing wrote to one of the structures at rest, in any of these runs (a line in the log would say so).
- 124 test files that read the changed folders: 117 pass, 7 skip themselves. Two of them quoted lines that had changed and passed once they had the new ones; `test_h264_ahead.py` failed beside many and passed alone.
  `test_rb_around_fight.py` (new) was seen to fail with the change broken 34 ways. Linux, in a container: the file compiles, and 13 related test files pass.

A sudden death after a player was lost, on the same PC, 2027-01-02:

- `pairs/sudden-death-alone` (new): one of two games is closed in a fight that ends in a tie, and the other fights the sudden death. Before, it stood still for 29,999 ms at the sudden death's first frame, wrote a second report and showed
  the box again. Now it waits for no frame, and the player is called gone once. The sudden death ends at the same frame, 1868, with the same result.
- `pairs/sudden-death` (8,650 final hashes in part 4's run and this one, none different) and `pairs/one-leaves` pass. The benchmark fight is the same byte for byte, no frame late, p99 17.54 ms (16.83 in part 4's run; one run each).
- 124 test files that read the changed folders: 117 pass, 7 skip themselves. The new checks were seen to fail with the change broken ten ways. The 20 matches, the rollback benchmark and Linux were not run again.

Part 5a of `rollback/`, on the same PC, 2027-01-02, one run each, with the uncommitted time sync of "Online smoothness, step 1" in the engine too. The quick set; the full one comes once, with 5b:

- The move, compared by script: with the structure's name taken off, only declarations and comments differ.
- `pairs/three-matches` (281 s) and `pairs/sudden-death` (140 s) pass after the move and with the logic as it is now. Between the two, 25,847 final hashes are in both runs of each fight, none different; between the move and part 4's kept runs 25,818, none different. Each fight has one report in each
  game, no rollback refused, nothing said to be written at rest. At the eight ends that decide a match the name tags go back ahead of the state map's end instead of after it, as meant. What else differs in the log at the ten ends and eight set-ups is how the run fell: the bots' presses, the report of every 600th save, whether the host's rules came before they were waited for.
- The review moved `match_decided` ahead of the state map's end, where an Online match's report always was. Both pairs were played once more for it, and those are the numbers above; the benchmark fight is of the order before, as nothing in `match_decided` acts outside net mode.
- `pairs/sudden-death` failed once on the way, rightly: the sudden death's own report was missing in both games. Mended, and a test without the game has the case now. Every number here is of the mended engine.
- The benchmark fight is the same byte for byte as after part 4, no frame late, p99 16.85 ms. **After the move it was not, once in two runs:** the menus before the fight had saved twice instead of three times, so the fight began from another random state. The second run of the same engine, and one of the engine
  without the move, were the same byte for byte. That first run came right after the test suite. Why the menus went another way is not known.
- 125 test files that read the changed folders: 118 pass, 7 skip themselves (`test_installer.py` from PowerShell, as Git Bash hides the `whoami` it needs). `tests/test_rb_match_ends.py` is new. It and `test_rb_fight_found.py` were seen to fail with the change broken 36 ways.

Part 5b of `rollback/` and the full set for part 5, on the same PC, 2027-01-02, one run each, with the uncommitted time sync of "Online smoothness, step 1" in the engine too:

- The move, compared by script: with the three structures' names taken off 290 uses, only declarations and comments differ. It applies on the commit before it without the time sync. The game id is unchanged.
- `dev play-test pairs`: all seven pass, in 18 min; no rollback refused, nothing said to be written at rest. Against part 4's kept runs, `split-and-resync`, `sudden-death`, `three-matches` and `slow-loading` have 42,939 final hashes in both, none different. In `one-leaves` the closed game was lost after
  logic frame 1211 (1240 in the kept run), so its fight is another one from there on; the 958 hashes up to there are the same. `slow-opponent` and `sudden-death-alone` passed and were compared with no earlier run.
- `fights/twenty-matches-rollback`: passed in 412 s. The 20 fights are the same line by line as in part 4's run, as far as both go, none refused. Handles 708 at match 4, 708 at match 20; memory 4,751 MB at match 5, 4,775 at match 20.
- The benchmark fight: the same byte for byte as after part 4 (1,634 lines), at the first try and right after the test suite, no frame late, p99 16.85 ms, 4,169 MB. `dev bench compare` against `be4b0a2d`: all the same but the memory, +12 %, as since part 1 (+11 % after part 4).
- The rollback benchmark, the engine after part 4 against this one: the fight's log the same byte for byte (6,334 lines), 193 rollbacks each, rollback frame 3.19 and 3.13 ms (median), p99 4.72 and 4.19 ms.
- Every test file, `tests/core` and `tests/desktop` too: of 347, 312 pass and 34 skip themselves (`test_installer.py` counted from PowerShell, as Git Bash hides the `whoami` it needs). `tests/launcher_localization` fails, as since C3.
- Linux, in a container: the file compiles, and 14 related test files pass.

What `dev` shows while it runs ([`dev/building.md`](dev/building.md)), on the same PC, 2026-12-31:

- In a terminal: `dev run` with the real game (hidden, Vulkan), `dev log` beside it, `--console`, `dev test`, `dev bench startup`, and `dev app` with lines added to its log by hand. No line was lost.
- With a made-up game: its exit code and a last line without its end are kept. A test that hangs, also one that closed its output, is stopped at its limit.
- Only `dev` changed, not the engine. Not run: Play pressed in `dev app`, `dev bench build` and `match` since, `--console` with a game that starts itself again, Linux and macOS.

A new person's start, on the same PC, 2026-12-31: a fresh clone and a plain Python 3.12.14 (no packages), with Visual Studio and the .NET SDK there:

- `dev setup` 25 s on a fast line, `dev game --from` 1.8 min, `dev build` 16 s. `dev run`, `dev bench match` (no late frame) and `dev app` work.
- Before, `dev setup` needed Python 3.14 or the `zstandard` package. Now the project's own Python opens the compiler's archive.
- `dev bench startup` names its renderer. Its short runs used to count as Vulkan failing, which sent later `dev run`s to Direct3D 11.

The test build and a private-room match, on the same PC, 2026-12-31:

- The package's setup, from a real dump on a network drive, with a compiler already there: 9 min with the shaders, 6.1 GB. Its audit finds no game data.
- Two games of that build, through the real menus: one hosts, the other joins by room code, both pick a fighter, the host presses L+R. The fight is played with
  rollback and in step: 2:20 of a 2:30 match, 8,260 frames compared, none different. That run saved a picture every 3 seconds and had no shaders
  loaded: about 43 frames a second, with a stall at each picture. Without pictures and with the shaders loaded: 60 frames a second, no wait for the other game.
- The app opens on the package's own folder, unpacked fresh and built, and asked no outside address in 12 seconds. Its Private room menu was not pressed.
- Tests: `tests/core`, `tests/desktop`, `test_make_test_build.py`, `test_installer.py` (two of its tests need the project's own Python).

Setup's page after that build, on the same PC, 2026-12-31: it stood at "100 / 100" for minutes, while the game's data was checked on a network drive, and its numbers leapt.

- The check is told as it goes, in the log and on the page, with what is being done and the time left. A step shows one percentage, which never goes back; the page counts up
  to a leap of the build's own estimate.
- The log of the owner's build, with the check's new lines put in, was played through the page (`OpenSmash.Tests --setup-log <installer_window.log>`): no stop. A whole new build was not run.
- Tests: `tests/desktop`, `test_data_check.py`, `test_update_hashes.py`, `test_data_copy_stays.py`. The page's new words are in every language already.

## Not verified

- **The test build:** whether the port opened by itself (UPnP) or by hand in the match over the internet, how far apart the two were, and whether the friend's PC had
  a compiler before its setup. No log of that match was read.

- **Two games (`pairs/`):** the relay, a lobby, a room's code and the game's Online mode; the host leaving (also before a sudden death), a game that is killed or loses its line, and a sudden death with a player gone and two or more still there; a game held without saying that it is there (`quiet`); whether memory grows (three matches are too few to say: each game went from 4.8 to 5.6 GB in them); other fighters and stages; a run with `--hidden`.
- **Played tests:** Linux and macOS (the runner and the shortcut are for Windows), the shortcut with other rules than a new save's or more than two players, the benchmark on the engine with the shortcut in it (off, it hooks nothing), a run with `--hidden`, and of the tools that take the shared presses now all but `dev bench`: only loaded, not run. What has no test: `dev play-test --gaps`.
- **C5:** online matches one after the other (the loop mode does most of what they do at their end, not all), a session of hours, and other cards. macOS was not compiled.
  Part 1 of `rollback/`: two games over the direct link and a sudden death were played on it; the match's report of an Online match was only read in the code (a direct-link match writes none, so `pairs/` cannot see what it says of desyncs and resyncs). `tests/core`, `tests/desktop`, `test_installer.py` and the rest of the suite were not run.
  Part 2: the same of that report, and of a sudden death that is waited for and does not come; the second was built alone with a made-up report. On Linux, in a container, the file compiles and its five nearest test files pass; nothing was run there. Not compiled on macOS. More than two players were not played. `tests/core`, `tests/desktop` and the rest of the suite were not run.
  Part 3: an Online match, three and more players, a game that leaves in the fight, and the relay: read in the code alone. `tests/core`, `tests/desktop` and the rest of the suite were not run. Not compiled on macOS; on Linux the game was not run.
  Part 4: the results of an Online match and their countdown, a Quickplay opponent's quit, three and more players, and a tie with no sudden death after it: the results and the tie were built alone, the rest read in the code. `tests/core`, `tests/desktop` and the rest of the suite were not run. Not compiled on macOS; on Linux the game was not run.
  Part 5 of `rollback/`: an Online match, an arena's, a watched one and a relay's. 5b has only the script's comparison for them: no test here runs its Online lines. A tie that no sudden death follows and a rematch with no set-up were built alone, not played. Not compiled on macOS; on Linux the game was not run.
  The full set was run with the time sync in the engine, not on the committed engine with part 5 alone.
  Why the benchmark fight differed once after 5a's move is unknown; it did not after 5b's. The time sync's uncommitted engine changes were in the same tree for every one of its runs, so that run does not say which of the two it came from, if either.
- **C4:** macOS was converted by script and compared, not compiled, the crash handler's move included; its own test build (`tests/test_mac_build.py`) names the new file. No crash was made on Linux after the move. A report of a real crash in the middle of a match, and the rollback's report since it takes its lines from the log, were
  not seen; the crash on purpose was at the start. No match between two games was played on it.
- **C3:** only the benchmark match was played; the game's own menu was tried by tests alone. The carry-over was not tried on a copy of a
  real player's install. macOS was converted by script and not compiled. Nothing was run on Linux but tests.
- **C2:** matches were played on it, on one PC and over the internet, and their logs were not read for these. A match's end, its report, the mastery tag, the arena's note and Discord's room are events now, and only
  tests have seen them. macOS (Metal, its Discord) was not compiled, and nothing was linked or run on Linux.
- **C1:** a real lobby told goodbye and a real router's port given back (only against a made-up lobby); a fatal error in the middle of a match; a save of shaders that takes
  long; macOS (not compiled); the real game on Linux.
- **What v0.6.7 and v0.6.8 brought for online play** (Max ping, mods compared and named, arenas with spectators): their tests pass, no match between two PCs was played, nor one against an OpenSmash-Ultimate of either version. The warning with the
  mods' names was not seen on screen. The shaders' two minutes on a slow disk were tested with a made-up clock, not on such a disk.
- **`tests/launcher_localization` fails** since C3, not since a merge: it looks for the older launcher's settings in `display.ini`. Both go in B4.
- **Shaders on AMD, Intel, a two-card laptop, Linux and the Steam Deck:** nothing of A2 was run there. It builds on Linux. What a review found wrong for these was mended (2027-01-01), from the code and not from a run. NVIDIA installs need one new preparation after it.
- **B1 on macOS and on a real Linux PC.** macOS's source list is the same as before; nothing was compiled there. The real game was not run on Linux.
- **macOS:** since 2027-01-01 the engine is compiled, linked and put into its app on GitHub at every push (`.github/workflows/foundation.yml`, an Intel Mac, for Apple's chips). Between phase C3 and then it did not compile. It was not started on a Mac since
  the foundation changed, and no game library was made there with `dev`.
- F5 debugging, `dev setup --accept-microsoft-licence`, and fetching the .NET SDK.

## Decisions

[0007](adr/0007-independent-successor.md) independent successor · [0008](adr/0008-one-build-tool-on-ninja.md) one build tool ·
[0009](adr/0009-repository-layout-and-dependency-rules.md) layout · [0010](adr/0010-one-table-of-settings.md) settings ·
[0011](adr/0011-the-game-is-complete-without-its-launcher.md) the game without its launcher ·
[0012](adr/0012-workspace-install-and-game-id.md) workspace and game id · [0013](adr/0013-explicit-runtime-lifetimes.md) lifetimes ·
[0014](adr/0014-performance-against-an-accepted-baseline.md) performance. All accepted; 0008, 0012 (developer's side) and 0014 exist, the
rest are plans. [0015](adr/0015-ready-is-asked-of-the-driver.md) to [0017](adr/0017-the-pipeline-list-is-computed.md), shaders: accepted and built. 0003 and 0006 (ranked) are paused, 0005 is superseded.

## Known issues

- **This branch must not be released to upstream's players yet:** its launcher does not know an old install's folder. An update is to convert those installs
  ([0018](adr/0018-an-update-converts-an-old-install.md), accepted, built in phase G).
- **Two engine builds exist** until phase B4: `dev`, and the older scripts that packaging, the installers and the updater call.
- Slow tests: `tests/desktop` (13 minutes), `tests/core` and `test_rb_page_hash.py` (over 2 minutes each). To split in B3.
- Shaders: what is still open is at the end of [`architecture/shaders.md`](architecture/shaders.md); mods are the largest part of it.
- On Linux `test_kernel_waits.py` fails in a container (also before B1).
- `[power]` lines of the Linux log are in no list of what a pre-release may send (`OpenSmash.Core/BetaClean.cs`).
- `tests/test_compact.py` fails now and then on a busy PC; not of A2.
- `fights/twenty-matches-rollback` no longer fails for the two reasons of its own seen on 2027-01-01. A match whose fighters lie where the last one's did is a new fight (`test_fight_test.py`). The 21 handles taken once at any moment are Windows' own, for the
  text input of a window that gets the keyboard for the first time: whenever somebody clicks the game. The test knows them by their kinds and leaves them out once; the limit stays at 3, and `result.json` has each match's handles by kind.
  Left: the 20 matches passed once with the first change, before the second, and neither the same address nor the late step is known to have come in that run; both are tested without the game.
- Vulkan, not Direct3D 11, is the Windows default on AMD, NVIDIA and Intel cards; section 8 of the architecture says otherwise.
- The ranked proof of concept is still in the engine, off unless `SSBU_COMPETITIVE=1`. It is not being worked on. Its open
  points are in [`research/2026-12-30-phase-1-first-ranked-matches.md`](research/2026-12-30-phase-1-first-ranked-matches.md).
- **Leaving is not clean (to do, set aside by the owner on 2026-12-31).** When the host closes the game or leaves the room, the other player gets a raw
  "Error Code: 2618-0006" box (next-test-1, over the internet, the host's window closed on the results screen). Wanted: the game that leaves says so, and the other player
  reads that they left and is back at the menu, with no box. From reading the code, not fixed or reproduced: the box is `error_dialog` (`engine/sdk/hle_env.c`); a player lost
  in the fight gets another, `net_gone_box` (`engine/rollback/hle_rb_core.c`); "Opponent disconnected" is for Quickplay alone.
- **A friend's GameCube controller is taken for a Pro Controller in a sudden death and on the results:** what the other game said of its player is forgotten after every fight, a tied one too (`savestates`, `rb_slot_remote_gc`). On the friend's own PC it stays a GameCube controller, so the two games may come apart. Read in the code, not seen in a run.
- **A match with a sudden death reports its second fight alone:** the desyncs, resyncs and hashes of the first fight are wiped as the sudden death begins, before the match's report is written (`online_report_match`). Ranked reads that report; to be decided with ranked. Read in the code, not seen in a run.
- **A player who takes over a free slot gets the input delay of the one who left:** with the delay on Auto the host keeps what it had chosen (`net_forget_player` leaves `hs_delay_ready` and `net_delay`), so a friend further away plays with too few frames. Direct and relay matches, not Quickplay. Read in the code, not seen in a run.
- **With three or more players, a lost direct path is measured wrongly:** `path_trip` puts every player's round trips in one ring and compares their median with one player's, so this game's input delay may grow too much or not at all. Read in the code, not seen in a run.
- **A watcher may report a match to the lobby as the game's own netcode's:** `online_report_match` leaves before it sets `online_reported`. Only if the arena scene's end is not taken, or with `SSBU_RB_ARENA_END=0`. Read in the code, not seen in a run.

## To decide

- **When the bugs found while `rollback/` was moved are mended.** Each was checked against the code by the planning session, which agrees with the placing; none was seen in a run, none is begun. The GameCube controller's mend has the owner's word; the others wait for it. Each is under "Known issues", but for the seed. A mend is a commit of its own, with a test and its entry in the changelog, never part of a move:

  | Bug | Proposed | Why |
  |---|---|---|
  | The friend's GameCube controller forgotten | directly, before part 6 | it may take two games apart in a sudden death, `pairs/` can play that, and it frees `ch_peer` and `rules_*` for a structure |
  | The delay kept for a newcomer | directly, after it | small, and a test can have one game leave and another join |
  | One seed for every match of a direct run | the owner decides whether it is a bug; then as the two above | the next matches' draws come from the same seed ("Part 5 as planned" in the architecture) |
  | The path measured wrongly with three or more | with the link, the last part of C5 | no test plays three games |
  | The watcher's report | when something can play an Online match (a stand-in for the lobby) | rare, and no test reaches it; never tried on the official lobby |
  | A sudden death's match reports its second fight alone | with ranked | ranked is what reads it |
- What to take for the product from Brawl Online and 4Glory, which the owner named on 2027-01-01 as references for the goals beside the seven for the structure: a replay of every online
  match, the set and its history in one place, a page of rules. What each does and how far it was read: section 2 of the architecture. Nothing of it is decided or begun; the test in which two games play a match is built, as T5.
- Which settings ranked gets of its own, when it is taken up again: a limit on the opponent's ping is the first candidate (Quickplay has one). Everything else is shared with the
  other modes and in the one `settings.ini` ([0010](adr/0010-one-table-of-settings.md)).
- Mod support as a long-term goal: the order of work and what a native mod is ([proposal](research/2026-12-31-mod-support.md)). Its first step, measuring which popular mods
  work today, needs no phase to be finished.
- Before a first release: must two players' game libraries come from the same compiler version (ADR 0012)?

## Next action

**The mend of the friend's GameCube controller** ("Known issues"), a piece of its own with a pair test that plays a sudden death with one, then the plan for part 6 of `rollback/`, the states and the copy of memory: the last and largest part. Part 5 is reviewed and committed, not pushed.
The test build `next-test-2` (up to part 3 of `rollback/`) is on the fork since 2027-01-01; a match over the internet on it is not written down yet. After each part, `dev play-test pairs` beside the 20 matches. The benchmark
fight and the 20 matches are compared after each. B2 to B5 are independent of one another, but B4 needs B3. Still open
from A2: runs on an AMD card, a two-card laptop and a Steam Deck.
