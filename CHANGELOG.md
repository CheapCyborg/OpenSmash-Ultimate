# Changelog

What changed in OpenSmash Next, newest first: every bug fixed, every feature, and what behaves differently. What is true today is in [`docs/STATUS.md`](docs/STATUS.md), and how
something was measured is in [`docs/research/`](docs/research/).

- **Each entry says what a person would notice,** then the cause in a few words, then the commit. An entry is written in the
  same commit as its change, so it gets that commit's id later: with the next change to this file, at the latest at the release.
- *(read in the code)*: the bug was found by reading and was not seen in a run.
- *(upstream too)*: we offered the same fix to OpenSmash-Ultimate.
- What upstream fixed itself comes in with its versions, and is in [its own release notes](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/releases).

## Unreleased

### Fixed

- **A sudden death after a player disconnected stood still for 30 seconds,** and told you a second time that they were lost. The sudden death forgot who was gone and waited for them. It starts at once now (`063e190e`).
- **Leftovers of the last match around a fight** *(read in the code)*. A fight that had no set-up of its own repeated the last match's "GO!" line in its log and told the other players
  that it was at GO!. Whether A was down as the last results screen ended was remembered until the next one; at most a line of the log was missing for it. What belongs to the time before a fight, a tie, a lost player and the results is cleared whole now, each in one place (`e8c7b3bd`).
- **A friend's name tag could stay in your list** *(read in the code)* when a match was called off before its fight and the next one was played without rollback. It is taken out as the next match is set up, whichever way that one is played.

### For developers

- `dev play-test pairs` can close one of the two games in the fight or hold it before the fight, and can play on through a sudden death alone: `one-leaves`, `slow-loading` (`3ad3db8d`), `sudden-death-alone` (`063e190e`).
- The 20-match test no longer fails for two reasons of its own: a match counted as part of the one before it, and handles that Windows takes once (`4de9b93c`).

## next-test-2 (2027-01-01)

Made on upstream's v0.6.8 (`81554bad`).

### Fixed

- **Every match left about 4 Windows handles and 2.5 MB of memory behind,** so a long session kept growing. Ended threads and empty parts of the graphics memory's table were never given back (`26dd51ea`).
- **Every match with rollback left 2 MB more behind,** online matches included: copies of the stacks of threads that were gone (`49615e66`).
- **A rollback report counted every fight since the start as one** in three of its lines: pad reads, saves held up by a thread, and rollbacks from the wait for the display (`36f740dc`).
- **The first moment of a second online fight could read the last fight's buttons** *(read in the code)* (`727761fd`).
- **On a PC with two graphics cards, prepared shaders could be thrown away** for an empty set left by another program. Found by Piaka11 *(upstream too)* (`7fb43a9c`).
- **Shader preparation on AMD, Intel and Linux** *(read in the code, upstream too)*: shaders that those drivers have no use for were made and loaded at each start, and some cards were given the wrong kind (`a0e36936`).
- **Setup looked stuck at "100 / 100" for minutes** with the game on a network drive. It says what it is checking now, and its percentage never goes back (`6e36a31f`).
- **A player's name could slip into a pre-release's crash report** *(read in the code)*: only some of its lines had names taken out (`1b87a1c2`).

### Changed

- A crash report ends with the last 200 lines of the log (`1b87a1c2`).

### For developers

- `dev play-test`: tests that play the real game, by themselves (`4c7130ee`), and two games that play each other (`04c8a20a`).
- `dev test` keeps the result of every file, and `dev test --last` shows them again (`c2d2dc66`).
- One log for the whole engine, with a tag and a level for each message (`1b87a1c2`).
- The macOS build compiles again; the settings table had broken it (`7c2e1943`, `438d27c5`).

## next-test-1 (2026-12-31)

The first test build: a zip for two people to play each other directly. It was made on upstream's v0.6.7 (`6d2f9d6d`).

### Fixed

- **Prepared players still waited for shaders or stuttered** (`c91134d0`, *upstream too*). Several causes:
  - What NVIDIA's driver prepared beside an open game went where no later game looks for it.
  - A game that restarted itself compiled everything again.
  - Our own shader file spoiled NVIDIA's, which cost 2 s and 900 MB at each start.
  - 53,565 pipelines that nobody had been seen to use were not prepared at all. Your PC works them out from your own game files now.
  - Shaders that the driver had lost went unnoticed. They are made again before the menus.
- **Shader preparation with nothing to do took 66 s.** It takes 4 s (`c91134d0`, one RTX 4090).
- **Closing the window, Quit, a restart and the game's own exit each tidied up only in part.** All of them now save the shaders, tell the lobby, and give the router's port back (`1e171d5b`).
- **Running out of memory in an online session looked like a crash.** It ends with its reason now (`eea268a4`).

### Added

- A test build that stays away from the official lobby, ranked play, accounts and updates (`a531fd0f`).

### Changed

- **Your settings are in one file,** `config/settings.ini`, instead of `display.ini` and a dozen others. Old ones are carried over once and kept in `config/old/` (`c2c901fe`).
- A switch that the game does not know is said in the log (`a604bb79`).
- The folder `runtime/` is `engine/`. An install that still has `runtime/` is not recognised yet, so an old install cannot be updated to this version (`f44f5701`).

### For developers

- One command, `dev`, sets up, builds, runs, tests and measures, with pinned tools (`95f147a6`), also with Python 3.11 to 3.13 (`4df5f986`).
- Every engine switch is in one table (`a604bb79`), features hear of things by events (`6b2cd48f`), and each folder may use only what its rules say (`cf564ea5`).
- The old install, play and launcher scripts in the root are gone (`905f16c2`).
- Ranked play, a proof of concept, is paused and off unless `SSBU_COMPETITIVE=1` (`6b106d12`).
