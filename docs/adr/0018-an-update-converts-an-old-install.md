---
status: accepted
date: 2026-12-31
---

# An update converts an old install; nobody installs again

If this project is ever released to upstream's players, they press Update where they always do, in the OpenSmash launcher or in
RecompLauncher, and end up on the new version. Nobody is asked to reinstall, to find their game files again or to copy a save.

Asked for and accepted by the project's owner on 2026-12-31, who puts those players at about 20,000. **Nothing of it is built**; it is part of phase G. It amends [0007](0007-independent-successor.md) in one point: old installs are still not *kept working as they are*, but they are
*carried over*. New code never has to run in the old layout.

## What happens today

Read from the code of v0.6.7 and of this branch, not run:

- **The launcher replaces itself first,** then starts again in the old folder with `--updated` and goes on (`OpenSmash.Avalonia/UpdateLauncher.cs`).
  Ours does not know that folder: it looks for `engine/`, an old one has `runtime/` (`Core/Project.cs`). The player would see the first-start screen.
- **The old folder's own script** then fetches the new sources and copies them over the old ones, file by file
  (`tools/install_opensmash.ps1`, `Update-FromZipLocked`). A stopped one is done again; there is no way back to the version before. It refuses a
  download without `tools/recomp.py`, which phase B2 moves.
- **RecompLauncher does not use our updater.** It puts the release's zip in place and takes away what only the old zip had. Our code first runs after that, as
  `recomplauncher-prepare.cmd` or `OpenSmash.exe --play`. It counts `save/` and `miis/` in the install's folder as the player's.
- **Both take releases from upstream's repository alone.** So this reaches those players only if we are released there.

## The decision

**1. The player's files do not move.** The install's folder becomes the data folder: `save/`, `mods/`, `miis/`, `album/`, `screenshots/`, `config/` and `dump/` stay
where they are, on the drive the player chose. The new program goes into one folder of its own in there, replaced whole from then on.
`OpenSmash.exe` stays at the top, because shortcuts, Steam and RecompLauncher start it.

**2. The new launcher converts, never the old folder's script.** What an old version touches is a short fixed list, kept and tested: the release's file
names and `opensmash-release.json`, `OpenSmash.exe` with `--updated` and `--play`, the RecompLauncher zip and its prepare step. All else may change.

**3. The steps can be stopped at any point and go on from there:**

| Step | What | If it fails |
|---|---|---|
| Look | Reads only: version, space, what must be built again, which settings have no place in the new version | Says why; nothing was changed |
| Ask | One screen, below. Later is an answer | The old version plays on |
| Prepare | Downloads and builds in the new folder, in the background, at low priority; waits while a game runs | The old version plays on |
| Carry over | Copies the save and settings into `before-update/`; writes the new settings from the old | The copy is put back |
| Try | Starts the new version once, to its first frame | The old version is started again, and the reason is shown |
| Switch | The shortcut's program is the new one | |
| Clean up | The old program and its build go, after the new version has started well several times, or when the player says so. Never the save's copy | Left; tried again later |

**4. The game files are used again.** The extracted game is not extracted again and the player's original files are not asked for. The compiled game is built again when its
id differs, which it will at this step.

**5. The player is told before, in plain words:** how long, how much space, that the game can be played meanwhile, what is kept (save, mods, Miis, pictures), and by
name each setting that goes back to its default. "Some settings may be reset" is not enough when we know which.

**6. RecompLauncher's players get the same, but for one thing:** the old program is gone before our code runs, so it cannot be played meanwhile and there is no going
back to it. Its prepare step does the conversion and shows its progress; `--play` on a folder not converted yet opens the window and converts instead of failing.

## How it is rolled out

1. On made-up old installs, in the tests: `tests/test_avalonia_old_install.py` does this for the change of launcher already.
2. On copies of real installs: v0.6.7 and some older ones, both routes, each step stopped half way.
3. On the testing channel, for those who chose it.
4. For everybody. A release that is withdrawn stops further conversions; those already converted go back by their own copy.

Players on the old and the new version will most likely not be able to play each other. When the lobby stops taking the old one is upstream's decision too, and
is said in the launcher before that day.

## What it asks of earlier phases

- **C3 (settings):** the table has a column for a setting's old file and name. It is cheap while the table is written, and guesswork after. *(Built: the game or
  the launcher carries the old files over by itself and keeps them in `config/old/`; going back to an older version has to put them back.)*
- **B2 and B4 (moves and removals):** the list of point 2 stays. Nothing else is kept for old installs.
- **G (packaging):** builds the conversion, and a release waits for it.
- **Saves:** their format does not change without a way to convert them and a copy of the old one.

## Why this is not obvious

- **Moving everything to a clean data folder** (section 15's first draft) is neater. But it moves tens of gigabytes, breaks folders that players linked to another drive
  (`tools/data_location.py`), and hides the save from RecompLauncher. A move is also the step at which data gets lost.
- **Converting in place with the old script** needs the least code. But that script is already on the players' PCs and cannot be corrected.
- **A fresh install that imports the old one** asks each player to do it. It is still worth having for whoever comes without upstream, and it is the same code.

## Open

- Does RecompLauncher run the prepare step at every update, and does it ask for the game's files again? To be tried with it.
- Can compiled parts of the old game be used again, or is it all built again? On the reference PC all of it takes 1.8 minutes; upstream gives 10 on a PC with 6 cores.
- Players who follow `main` instead of releases, and the oldest launchers: does each reach the new `OpenSmash.exe`?
- Linux and macOS replace the launcher in their own way (`OpenSmash.Core/UnixLauncher.cs`). Not looked at yet.
- An install in a folder that cannot be written, or with too little space for both versions: ask to free some, or take the old build away first, with a warning?
