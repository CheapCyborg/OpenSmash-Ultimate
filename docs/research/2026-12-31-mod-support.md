# Mod support: what exists, what is possible, what to aim for

2026-12-31. Asked by the owner: great support for Switch mods and for native mods made for this program. Read: our code and its reports, the mods'
public pages, and how N64: Recompiled does it. Nothing was built or run for this note.

## What players use

GameBanana lists about 37,000 submissions for the game. Its most downloaded are plugins and movesets: the CSK Collection and One Slot Effects (over
240,000 downloads each), then movesets that need them (Shadow, Sonic Re-Imagined, Sans, Waluigi). HewDraw Remix and Playable Bosses are developed to this day.

| What | How a mod does it on the Switch | Here |
|---|---|---|
| Skins, sounds, stages, UI | files, through ARCropolis | works |
| Movesets | a Rust plugin on Smashline 2 and lib_paramconfig | works, the plugin recompiled on the player's PC |
| New characters | extra costumes of a fighter and a tile of the select screen, by the CSK Collection | works, past the console's 91 tiles too |
| Effects of one costume | One Slot Effects: about 60 hooks in the middle of functions | works, as released |
| A fighter with a kind of its own | not done on the Switch by any mod found here | the fighter registry; Windows, off by default |
| Native mods | - | `hook.h` DLLs and fighters as C++ source; Windows only |

The evidence is [the plugin report](2026-10-24-skyline-plugins-report.md): 27 of 27 characters passed twice, 12 of them new ones, on macOS in October. On Windows with
Vulkan, 19 mods' plugins played 3 matches in November. Neither has been repeated on this branch, and nothing was run on Linux. `docs/dev/skyline-plugins.md` still describes the first prototype: its "known limits" are partly gone.

So Switch mods already become native code. What is missing is not the conversion. It is these four:

1. **Waiting.** A hook in the middle of a function exists only where the build put one, so a new plugin can mean building part of the game again.
2. **Exact addresses.** Plugins name addresses of one version of the game. Each release of a standard plugin has to be checked, and sometimes moved.
3. **No standing test.** Nobody knows today which of the popular mods work; the bench that measured it runs on macOS only.
4. **Native mods are no product.** Three interfaces, one system, no manifest, no page for authors, and the problem below.

## The decision that matters: what a native mod is

Rollback saves and puts back the game's memory and its threads' stacks. A DLL's own variables are in neither. A native mod that counts something in a fight would keep the
count through a rollback, and the two games would part. A DLL also has to be made for each system, and can do anything on the player's PC.

N64: Recompiled met the same choice. Its normal mods are written in C, compiled for the **console's** processor and recompiled on the player's PC; that makes one file for
every system. It advises against DLLs but for what needs them ([their guide](https://hackmd.io/fMDiGEJ9TBSjomuZZOgzNg)).

**The same fits here, and better:** we recompile ARM64 plugins already, and what such a mod remembers is in the game's memory, so rollback should cover it (to be tested).

| | Fight mods | Tools and looks |
|---|---|---|
| Written in | C, C++ or Rust, with our header | the same |
| Shipped as | one ARM64 file, recompiled on the player's PC | that, or a library for each system |
| May change the fight | yes; both players need the same | no |
| Uses | events, hooks, fighters, parameters, saved settings | events, drawing, menus |

A mod gets names ("a match ended", "this fighter's status"), not addresses. Then a mod outlives a version of the game, and many need no hook of their own.

## Proposed order

1. **Measure.** The bench on Windows and Linux; the 20 most used code mods, twice each; a table in the repository. Small, and independent of the phases.
2. **No waiting.** Ship the hook points of the known standard plugins with the game's build, so that turning on a mod that uses only those builds just the mod.
3. **Common needs in the engine.** Effects per costume, more tiles and characters, parameters of one costume: as features of ours that answer the plugins' own calls.
   Smashline 2 and ARCropolis stay as released: they change often, and mods depend on their exact behaviour.
4. **The mod kit** (after phase D, whose hooks and events it exposes): the header, a template, `dev mod new/build/run`, a manifest (name, version, what it
   needs, whether it changes the fight), its settings in the menu, and reloading at the next match.
5. **Later:** a fighter with a kind of its own, made with the kit, on every system.

## Limits

- **Not every Switch mod will run.** One that writes code by itself, or reaches into the console's system, has nothing to reach here.
- **Converting is done on the player's PC, never shared.** GameBanana's page of the CSK Collection forbids re-uploads, some plugins state no licence, and what comes out of the recompiler
  may hold parts of the game. Building our own version of a feature means writing it, not copying the plugin; HewDraw Remix is AGPL-3.0, ARCropolis GPL-3.0.
- **Online:** a mod that changes the fight must be the same on both PCs. The check exists (`engine/rollback/mod_play.h`); the kit's manifest would make it exact.
- **Source from a Switch plugin** (a decompiled mod, to edit) is possible for simple move scripts only and is the author's to give. Not proposed.
