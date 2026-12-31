# How a player's install is built

What `OpenSmash.exe` sets up on a player's PC, and the switches for it. For working on OpenSmash itself, use the `dev` command: [Building](building.md).

`python tools\build_game.py` does all of it from a PowerShell window in the OpenSmash folder: it asks for the folders with the game, the keys and
the firmware, gets a compiler when there is none, prepares the files and builds. If it stops, run it again: finished steps are skipped. `--jobs N`
sets how many files compile at once (fewer when memory is short), and `--check` only tries the compiler.

## Requirements

| Item | Requirement |
| :--- | :--- |
| Operating system | Windows 10 or 11, 64-bit. |
| CPU | x64 with AVX2, FMA, BMI1, BMI2 and LZCNT for the default build; at the least x86-64-v2 (SSE4.2 and POPCNT), with the build for it ([the instruction set](#the-instruction-set)). |
| Graphics | A Direct3D 11 GPU and a working driver. |
| Python | **3.10 or newer**, with the packages from `requirements.txt` (`pycryptodomex`, and `zstandard` on Pythons before 3.14, which has `compression.zstd` built in). `OpenSmash.exe` makes `deps/venv` from the newest 3.10 to 3.14 there is (Python 3.10 also gets `tomli`, for mods' `config_param.toml`), or puts a copy of 3.14 into `deps/python` when there is none. |
| C toolchain | `clang-cl` and `lld-link` with Microsoft's C runtime and a Windows SDK: either `deps/llvm` with `deps/msvc` from `tools/msvc_deps.py` ([without Visual Studio](#the-compiler-without-visual-studio)), or Visual Studio 2022 or newer, or its Build Tools, with **Desktop development with C++** (which includes a Windows SDK) and **C++ Clang tools for Windows**. `tools/cc.py` takes `deps` when both folders are there, else finds Visual Studio's `clang-cl`; set `SSBU_CLANG` to use another (it wins over both). It must be clang 17 or newer: an older one is not used, and `OpenSmash.exe` downloads its own: when it sets the game up, and when it updates from one release to the next. **An install that follows `main`, or one with `SSBU_CLANG` set to an older compiler, does not get one during an update**: the update stops, says so, and the game does not start until Setup has run again with an internet connection (**Set up and build again**), or `SSBU_CLANG` is removed or names a newer one. |
| Game inputs | Version 13.0.5 only: its ExeFS (from the 13.0.5 update's Program NCA), an unencrypted RomFS with the 13.0.5 update applied (or a layered one from `tools/update.py`), and six firmware fonts. Keys for reading packages. `tools/build_game.py` checks main's build ID and data.arc's version. |
| Disk space | About 17 GB for the game data, which stays where it is, and about 8 GB for the install while `OpenSmash.exe` builds it (about 6 GB once built, with *Save disk space*). |

To keep OpenSmash's Python packages apart from others, use a virtual environment:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Folder layout

```text
OpenSmash/
  OpenSmash.exe               sets everything up, builds and starts the game
  docs/                       these guides
  engine/                     the program that runs the game (source)
  tools/                      the recompiler and helper tools (source); tools/dev/ holds the developers' diagnostics
  dump/
    exefs/                    main, sdk, subsdk0, rtld, main.npdm
    modules/
      romfs.cfg               where the RomFS is: a file path, then a byte offset
      aoc.cfg                 optional: installed DLC
    nro/                      fighter and item modules; bases.txt after the build
    fonts/                    the six firmware fonts
    shadercache/              compiled shaders, made while playing
  deps/
    SDL3/                     optional: SDL3's Windows development package
    python/                   optional: the Python OpenSmash.exe set up
    llvm/, msvc/              optional: the compiler without Visual Studio
  third_party/                the music and movie codecs' sources (libopus, libvpx)
  build/                      generated C, objects, ssbu.exe, play.log
    codecs/                   the codec libraries, built from third_party
  save/                       your save, made when you first play
  version.txt                 the game version, 13.0.5 (written by tools/build_game.py)
```

`dump/`, `deps/`, `build/`, `save/`, `version.txt`, keys and packages are ignored by Git.

## Other ways to point at the RomFS

`dump/modules/romfs.cfg` holds two lines: the path of the file with the RomFS, then the byte at which the RomFS starts in it.

```text
D:\MyDump\romfs.bin
0
```

- **A plain RomFS image** (`romfs.bin`) starts at 0. `powershell -NoProfile -ExecutionPolicy Bypass -File tools\Configure-Game-Data.ps1` asks for it and checks its header before writing the file.
- **A decrypted NCA** has its RomFS further in. `python tools/nca.py romfs-cfg <nca> --keys <dir> --out dump/modules/romfs.cfg` finds the offset and writes the file. It refuses an NCA whose RomFS section is encrypted.
- **The 13.0.5 update over the game's own data** uses a layered RomFS made by `tools/update.py`: see [the 13.0.5 update](../player/game-version.md#how-the-update-is-applied).

The program and the data must both be 13.0.5's.

## Audio and video codecs

The game's music is Opus, and its movies are VP9. Their decoders, libopus and libvpx's VP9 decoder, come with OpenSmash as source in `third_party/` and are compiled into the game by the build (`tools/codec_libs.py`, a few seconds the first time): nothing to install. [`third_party/README.md`](../../third_party/README.md) says which upstream versions and files they are. A few movies are H.264 instead (Sephiroth's Final Smash): on Windows, Windows' own H.264 decoder (Media Foundation) plays them, so nothing is added to the build; on Linux, FFmpeg's libavcodec plays them, if its headers are there when the game is built ([Linux](../player/linux.md)); on macOS they stay black for now.

To link your own builds of them instead, set these before the build command, in the same PowerShell window:

- **libopus:** list your static Windows x64 `.lib` files in `SSBU_OPUS_LIBS`, separated by semicolons:

  ```powershell
  $env:SSBU_OPUS_LIBS = 'D:\Codecs\opus.lib;D:\Codecs\opus_sse41.lib'
  ```

- **libvpx:** set `SSBU_VPX_DIR` to a folder with `include/` and `lib/Win64/Release/libvpx.lib`:

  ```powershell
  $env:SSBU_VPX_DIR = 'D:\Codecs\libvpx'
  ```

[`tools/cc.py`](../../tools/cc.py) has the exact link settings.

## SDL3 somewhere else

Instead of `deps/SDL3`, set `SSBU_SDL3_DIR` to the extracted `SDL3-<version>` folder before building:

```powershell
$env:SSBU_SDL3_DIR = 'D:\Libraries\SDL3-3.x.y'
```

The runtime is compiled against SDL3's headers only and loads `SDL3.dll` when it starts; the link step copies the DLL next to `build/ssbu.exe`. Without SDL3, the build still works, and XInput (Xbox) pads 1–4 are players 1–4. SDL3 is under the zlib license ([third-party notices](../../NOTICE.md)).

## The compiler without Visual Studio

`python tools\msvc_deps.py install` (which `OpenSmash.exe` and `python tools\build_game.py` run when no compiler works yet; the latter downloads while it prepares the game files) sets up two folders. It needs no administrator rights and installs nothing into Windows:

| Folder | What it holds | Where it comes from | Download | On disk |
| :--- | :--- | :--- | ---: | ---: |
| `deps\llvm` | LLVM's `clang-cl` (the compiler), `lld-link` (the linker), `llvm-lib` and clang's own headers | LLVM's official release on GitHub (<https://github.com/llvm/llvm-project/releases>), the one `tools/msvc_deps.py` names, checked against its SHA-256 | 276 MB | 226 MB |
| `deps\msvc` | Microsoft's C runtime (the static one the game uses, with its headers) and the Windows SDK's headers and 64-bit libraries | Microsoft's servers (`download.visualstudio.microsoft.com`): the packages Visual Studio's own installer uses, as Visual Studio's channel list (<https://aka.ms/vs/18/stable/channel>) names them, each checked against the SHA-256 the list gives | 294 MB | 319 MB |

For comparison, the Visual Studio Build Tools with the C++ workload and Clang are about 4 GB to download and 12 GB on disk, by Microsoft's own figures in that list.

**Microsoft's license.** The C runtime and the Windows SDK are Microsoft's software, under Microsoft's license terms for the Visual Studio Build Tools: <https://go.microsoft.com/fwlink/?LinkId=2327714> (the address the channel list gives). They aren't part of OpenSmash or covered by its license, and OpenSmash never includes them: they come straight from Microsoft to your PC, for building the game there. Before it downloads anything of Microsoft's, `msvc_deps.py` shows that address and asks whether you accept the terms; the only thing it reads before your answer is the channel list, to find the address. LLVM is free software under the Apache License 2.0 with LLVM exceptions.

How it works:

- Of Microsoft's packages it keeps what the build uses, laid out as clang-cl's `/winsysroot` option expects: `VC\Tools\MSVC\<version>\include` and `lib\x64` (`libcmt`, `libvcruntime`, `oldnames`), and `Windows Kits\10\Include\<version>\ucrt`, `um`, `shared` with `Lib\<version>\ucrt\x64` and `um\x64`. The SDK's `.msi` files are unpacked with `msiexec /a`, an administrative install, which only extracts their files.
- The C runtime and the SDK are the versions the Build Tools would install: the ones Visual Studio's current release recommends.
- `tools/cc.py` builds with `deps\llvm` and `/winsysroot deps\msvc` whenever both folders are there (each has a `windowsmash.json`, written last, that records versions, sources and sizes), before any Visual Studio. `SSBU_CLANG` still wins over both. `python tools\build_game.py --check` says which compiler it used.
- `python tools\msvc_deps.py plan` lists what it would download, without downloading; `status` shows what is set up and its sizes; `remove` deletes both folders, after which the build looks for Visual Studio again.
- Unpacking LLVM's archive takes about 1.2 GB of memory for a few seconds. The downloads go to `deps\downloads` and are deleted afterwards.

## The instruction set

The game is compiled for one of two instruction sets ([`tools/isa.py`](../../tools/isa.py)):

| Name | Processors | What the code may use |
| :--- | :--- | :--- |
| `avx2`, the default | Intel since Haswell (2013), AMD since Excavator (2015) | AVX2, FMA, BMI1, BMI2, LZCNT |
| `x86-64-v2` | Intel since Nehalem (2008), AMD since Bulldozer (2011) | SSE4.2 and POPCNT, no AVX |

`x86-64-v2` is expected to run slower: the Switch's fused multiply-add is a call into the C runtime there (`fma()`), and nothing is vectorised wider than 128 bits. How much slower is not measured. Below x86-64-v2 the game can't run.

The build takes `avx2` when this PC's processor has AVX2, else `x86-64-v2`. It asks Windows which extensions the processor has (Windows 10 version 2004 or later; on Linux, `/proc/cpuinfo`); when Windows can't be asked, the installer goes by the processor's name and tells the build `avx2` when the name says AVX2 (it also stops for a processor family whose name says it has no SSE4.2). Otherwise the build keeps what the game was built for last (`avx2` for a game an older version built, as they all were), and takes `x86-64-v2` for a first build. To choose yourself, for example to build for another PC, set `SSBU_ISA` to `avx2` or `x86-64-v2` before building. Once a build for it has finished, the choice is kept for later builds, the installer's included (unless the processor is known to lack what it needs); a build stopped before then does not keep it, so set it again. `SSBU_ISA=auto` goes back to choosing by the processor:

```powershell
$env:SSBU_ISA = 'x86-64-v2'
python tools\build_game.py
```

`build\isa.txt` (on Linux, `build-linux/isa.txt`) says what the game was built for. When today's choice is another, the game is built again, all of it: every object's compile command changed ([incremental builds](how-it-works.md#incremental-builds)). A game an older version built is built again once, all of it, for either: it was compiled with other flags. libopus is compiled for the same one, its AVX2 code for `avx2` only.

The game checks the processor as it starts, before any of its own code runs. One built for AVX2, started on a processor without it, stops with a message box saying what the processor lacks and to run `OpenSmash.exe` again, instead of crashing at its first AVX instruction. If the message comes back (a Windows older than 10 version 2004, where neither the installer nor the build can ask Windows: the processor's name says AVX2 where the PC, a virtual machine say, has none, or the name says nothing and the game was built for AVX2 before), set `SSBU_ISA=x86-64-v2` as above and run `OpenSmash.exe` again. Once that build has finished, the installer keeps the choice.

## What the build does

`tools/recomp.py all` translates each module (`main`, `subsdk0`, `sdk` and the fighter modules) to C, makes the relocation images and registries, compiles everything with `clang-cl`, compiles the runtime, and links `build/ssbu.exe`. Builds after the first are incremental: a file is compiled again when its C, the runtime headers it includes, the compile flags or the compiler change ([how](how-it-works.md#incremental-builds)). The first build gives each fighter module an address and records it in `dump/nro/bases.txt`; keep that file with your build, and don't copy it from another build.

A file the compiler crashes on is compiled again on its own once the others are done, then at `/O1`. A file still compiling well past its estimate (never sooner than 10 minutes; time the PC spends asleep doesn't count) is stopped and compiled again with its longest functions unoptimised, then whole at `/Od` ([the compile ladder](how-it-works.md#the-compile-ladder)). Such a file stays compiled that way until its C or the flags change. Each file's compile time is kept in `build\compile_times.json`, so the next build's time left is closer. Three switches, set before building:

| Switch | What it does |
| :--- | :--- |
| `SSBU_COMPILE_LIMIT=<seconds>` | Every game file gets this time limit instead of one from its estimate. `0`: no limit, and files compiled another way are compiled again the normal way. |
| `SSBU_OPTNONE_ABOVE=<instructions>` | For benchmarking only; off unless set. Compiles every function longer than this unoptimised from the start, and the rest of its file at the level it would have without them. |
| `SSBU_LONGEST_FIRST=1` | For benchmarking only; off unless set. Starts the files that took longest last time first, instead of in the manifest's order. |

Before compiling, it lists imported symbols that nothing provides in `build/imports.unresolved.txt`; a *strong* one there is the first sign that the game needs something the runtime doesn't have yet ([the imports check](how-it-works.md#the-imports-check)). It also checks that each of the runtime's hooks into the game's code finds the 13.0.5 function it expects, and stops if one doesn't ([code tied to the game version](how-it-works.md#code-tied-to-the-game-version)).

Close the game before building again: the link step replaces `ssbu.exe`. A successful build doesn't prove that every mode works.

If the log says the runtime *harvested* a fighter module at run time, the module was missing from `dump/nro/`: extract or collect it and build again. If the runtime traps, keep the matching part of the log and note the build revision. The linker map in `build/` helps to read host stack frames.

## A runtime update without a rebuild

A build made with `python tools/build_game.py --game-dll` keeps the game in `build\ssbu_game.dll` and the runtime alone in `build\ssbu.exe`. A runtime release (`runtime-v<n>` on the project's GitHub releases, built by `.github/workflows/runtime-release.yml` from no game data) then replaces only the runtime: close the game and run `python tools\runtime_fetch.py runtime-v<n>`. It takes the release's file for your build's instruction set, checks it against the release's SHA256SUMS, keeps the old one as `ssbu.exe.old`, and puts it back if the new one does not accept your game library.
