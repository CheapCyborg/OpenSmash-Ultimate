# Settings

Written by `python tools/repo/settings.py --write` from [`settings.inc`](../../engine/include/engine/settings.inc): change that, not this page.

Two kinds. **Saved settings** are in the files of `config/`, which the launcher and the game's own menu change. **Switches** are environment
variables, for one start; one that names a saved setting wins over the file. Players need the first table only.

The switches for developers are for tests, comparisons and finding faults. They can go away at any time, and some change how a fight runs: online,
both players need the same.

## Saved settings

### `display.ini`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| `window` | How the window covers the screen | windowed, borderless, fullscreen | `windowed` | from the next start | `SSBU_WINDOW` |
| `width` | The window's inside, across | 320 and up | `1280` | from the next start |  |
| `height` | The window's inside, down | 180 and up | `720` | from the next start |  |
| `pacing` | What the frames are timed by | clock, vrr, display | `clock` | from the next start | `SSBU_PACING` |
| `frame_rate` | Frames a second drawn in offline fights | 60, 120, 240 | `60` | at once | `SSBU_FRAME_RATE` |
| `motion` | What the pictures between two steps of the fight show at 120 and 240 | off, interpolate, extrapolate |  | at once | `SSBU_MOTION` |
| `latency` | Frames that may wait for the screen | 1 to 3 |  | from the next start |  |
| `low_latency` | Shows a frame sooner | 0, 1 |  | from the next start | `SSBU_LOW_LATENCY` |
| `runahead` | Not used any more: run-ahead is off for everyone | any |  | from the next start |  |
| `hide_cursor` | Hides the mouse over the game | 0, 1 |  | from the next start |  |
| `overlay` | The frame rate and other numbers over the picture | 0, 1, 2 |  | from the next start |  |
| `overlay_scale` | How large those numbers are | 0.25 to 2 |  | from the next start |  |
| `net_ping` | Shows the delay to the opponent online | 0, 1 |  | from the next start | `SSBU_NET_PING` |
| `gpu` | Which graphics card draws | auto, a number, part of a card's name |  | from the next start | `SSBU_GPU` |
| `render_scale` | How finely the picture is drawn | a factor |  | from the next start | `SSBU_RENDER_SCALE` |
| `renderer` | What draws the game | auto, vulkan, direct3d11 |  | from the next start | `SSBU_RENDERER` |
| `renderer_menu` | The game menu's last choice, kept from older launchers that write renderer | as renderer |  | from the next start |  |
| `aspect` | The picture's shape | a picture's shape |  | from the next start | `SSBU_ASPECT` |
| `view` | What a wider picture shows | a view's name |  | from the next start | `SSBU_VIEW` |
| `timer` | Where the timer is in a wider picture | a timer's name |  | from the next start | `SSBU_TIMER` |
| `volume` | The master volume | 0 to 100 |  | at once | `SSBU_VOLUME` |
| `language` | The game's own language | auto, or a language | `auto` | from the next start | `SSBU_LANGUAGE` |
| `ui_language` | The settings menu's language | auto, or a language |  | at once | `SSBU_UI_LANGUAGE` |
| `show_advanced` | Shows the menu's advanced rows | 0, 1 | `0` | at once |  |
| `experimental_ultrawide_online` | A wider picture online too | 0, 1 | `0` | from the next start |  |

### `controllers.ini`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| `general.keyboard_player` | The player the keyboard plays; 0: none | 0 to 8 | `1` | at once |  |
| `general.background` | Pads work while another window is in front | 0, 1 | `1` | at once |  |
| `general.rumble` | Controllers rumble | 0, 1 | `1` | at once |  |
| `general.gc_switch` | A GameCube adapter's sticks are scaled as on the console | 0, 1 | `1` | at once | `SSBU_GC_SWITCH` |
| `general.switch2_bluetooth` | Switch 2 controllers over Bluetooth (Windows) | 0, 1, 2 | `0` | from the next start |  |

### `launcher.ini`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| `opensmash.hot_reload_mod_assets` | Mods' files are read again in training | 0, 1 | `0` | from the next start |  |

### `online_server.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The lobby | auto, offline, or a server and its code | `auto` | from the next start | `SSBU_NET_RELAY` |

### `online_name.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The name others see | a name |  | from the next start | `SSBU_NET_NAME` |

### `online_direct.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | Players may connect straight to each other | on, off | `on` | from the next start | `SSBU_NET_DIRECT` |

### `online_rooms_relay.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | Rooms and arenas always go through the lobby's relay | on, off | `on` | from the next start |  |

### `online_protocol.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The version of the online play's messages | 2, 3 |  | from the next start | `SSBU_NET_PROTOCOL` |

### `online_rollback.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | Rollback online | on, off |  | from the next start |  |

### `online_delay.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The game's own online delay, in frames | auto, 0 to 25 | `auto` | at once |  |

### `online_max_ping.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The most delay a Quickplay opponent may have, in ms | off, 25 to 200 | `off` | at once |  |

### `server_region.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The official server | auto, or a region | `auto` | from the next start |  |

### `server_region_auto.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | The region auto found last, and when | written by the game |  | from the next start |  |

### `official_lobby.txt`

| Setting | What it does | Values | Default | Counts | Switch |
|---|---|---|---|---|---|
| its first line | Another official lobby (tests) | an address |  | from the next start | `SSBU_OFFICIAL_LOBBY` |

## Switches: for players

| Switch | What it does | Default |
|---|---|---|
| `SSBU_ASPECT` | Picture shape (16:9, auto or W:H, at most 32:9), over display.ini's aspect |  |
| `SSBU_CONTROLLERS` | Controller settings file to use instead of config/controllers.ini |  |
| `SSBU_DISPLAY` | Display settings file to use instead of config/display.ini |  |
| `SSBU_ELITE_SMASH` | game keeps the game's own Elite Smash checks and names (tests); otherwise Elite Smash is off |  |
| `SSBU_FRAME_RATE` | Pictures per second, 60, 120 or 240, over display.ini; the game's logic stays at 60 |  |
| `SSBU_GC_SWITCH` | 1 scales GameCube adapter sticks and triggers as the Switch does, 0 does not; over controllers.ini |  |
| `SSBU_GPU` | Graphics card to use: auto, part of its name, or warp; over display.ini's gpu |  |
| `SSBU_LANGUAGE` | Game language, over display.ini's; auto or unset follows display.ini, then the system |  |
| `SSBU_LOW_LATENCY` | 1 or 0 turns low latency on or off, over display.ini's low_latency |  |
| `SSBU_MASTERY_TAG` | The online results tag shows mastery points; 0 shows the game's own number | on |
| `SSBU_MOTION` | Pictures between logic frames above 60 fps: off, interpolate or extrapolate |  |
| `SSBU_NET_PING` | 0 hides and 1 shows the ping in online rollback fights and rooms, over display.ini's net_ping |  |
| `SSBU_OVERLAY` | Frame rate overlay at start: 0 hides it, another number shows it; unset follows display.ini |  |
| `SSBU_PACING` | Frame pacing: clock, vrr or display, over display.ini |  |
| `SSBU_POWER_PROFILE` | Linux power profile request: 0 never asks, 1 asks even on battery or in power saver |  |
| `SSBU_RENDERER` | Renderer to use over display.ini: auto, direct3d11 or vulkan (macOS: metal or vulkan) |  |
| `SSBU_RENDER_SCALE` | Draws the game at this multiple of 1920x1080, over display.ini: auto, or 0.5 to 4 |  |
| `SSBU_RUNAHEAD` | Frames of experimental run-ahead, 0 to 3, over the default of off; also turns savestates on | -1 |
| `SSBU_SKIP_MOVIES` | Ends every movie after this many samples (1 means 12); unset or 0 plays them in full |  |
| `SSBU_SPEED` | Game speed as a multiple of 60 frames a second; 0 is uncapped |  |
| `SSBU_TIMER` | Where the match timer is shown, over display.ini: right, center, left or hidden |  |
| `SSBU_UI_LANGUAGE` | Language of the settings menu over the saved choice, e.g. en or zh-CN; auto follows the system |  |
| `SSBU_VIEW` | View with a picture wider than 16:9, over display.ini: wide, zoomed or hybrid |  |
| `SSBU_VOLUME` | Master volume, 0 to 100, over display.ini |  |
| `SSBU_WINDOW` | Window mode over display.ini: windowed, borderless or fullscreen |  |
| `SSBU_WINDOW_SIZE` | Window size as WIDTHxHEIGHT, over display.ini |  |

## Switches: given by the launcher or a script, for one start

| Switch | What it does | Default |
|---|---|---|
| `OPENSMASH_CLEAN_EXIT` | Records a session as cleanly ended when the game quits itself; 0 or off: only a window close records it |  |
| `OPENSMASH_EXIT_REPORT` | Logs a last line when a crash the report handler misses ends the process; 0 or off turns it off |  |
| `OPENSMASH_LAUNCHER_VERSION` | The launcher's version, set by it at Play; shown in the menu and used to word the online sign-in message |  |
| `OPENSMASH_SHADERS_ANYWAY` | 1 or nostart plays without the shader preparation: only the menus' shaders are loaded ahead |  |
| `SSBU_COMPETITIVE` | 1 makes every online match play the competitive ranked rules, with no mods | off |
| `SSBU_CWD` | Working folder to switch to at start (macOS app) |  |
| `SSBU_DATA_ROOT` | Folder for save, cache and other per-run data instead of the usual one |  |
| `SSBU_DISCORD` | 0 turns Discord presence off; 1 allows it in headless runs; on macOS it is the Discord application id |  |
| `SSBU_ERROR_DIALOG` | 0 shows no error message box, only the log and report |  |
| `SSBU_HEADLESS` | 1 runs as a test: window off screen without focus, no error boxes, no Discord presence |  |
| `SSBU_INPUT` | Scripted presses on a timetable, as seconds:BUTTON[/hold seconds], comma-separated |  |
| `SSBU_LOG` | File that takes standard output and error (macOS app) |  |
| `SSBU_MAKES_SAVE` | Set by the launcher for its first-save run: hidden window, not counted as a failed Vulkan start |  |
| `SSBU_MARKS_SECOND` | Set by the game on that one restart so that it never restarts again |  |
| `SSBU_MODS` | Folder of native mod DLLs to load |  |
| `SSBU_NET_BACKEND` | yuzu selects the yuzu-compatible room client; unset uses the OpenSmash network |  |
| `SSBU_NET_BIND` | IP address the built-in relay listens on alone, for example 127.0.0.1 for tests |  |
| `SSBU_NET_DIRECT` | 0 sends all online traffic through the lobby; 1 allows direct connections between players |  |
| `SSBU_NET_HOST` | 1 runs the relay inside this game and joins it, to host a private room |  |
| `SSBU_NET_NAME` | Player name shown to others online |  |
| `SSBU_NET_PORT` | Port of the relay; 39420 by default |  |
| `SSBU_NET_PROTOCOL` | Netplay protocol version to ask for: 2 or 3 |  |
| `SSBU_NET_RELAY` | Lobby or relay to join, as address[:port], or lan for a private room on the local network |  |
| `SSBU_NET_ROOM` | Lobby or room code to join; smash, the default, is the public lobby |  |
| `SSBU_OFFICIAL_LOBBY` | Server used as the official lobby instead of the chosen or measured region |  |
| `SSBU_ONLINE_TICKET` | Signed-in account's lobby ticket, sent to official lobbies only |  |
| `SSBU_ONLINE_TICKET_FILE` | File the lobby ticket is read from when it is not given directly |  |
| `SSBU_PRIVATE_PLAY` | Private play for this start only: host to host a room, or a host's room code to join |  |
| `SSBU_RESTART_FROM` | Set by the game when it restarts itself: the old process id, which the new one waits up to 15 s for |  |
| `SSBU_SHADERS_PREPARED` | Set by the game for the one restart after it prepared shaders, so it does not prepare them again |  |
| `SSBU_VK_WARM_ONLY` | 1 runs only the windowless Vulkan shader preparation pass instead of the game | off |
| `SSBU_YUZU_LIBDIR` | Folder with enet.dll and libzstd.dll for yuzu rooms; default is yuzu beside the game |  |
| `SSBU_YUZU_PASSWORD` | Password of the yuzu room to join |  |
| `SSBU_YUZU_PROXY_PROFILE` | Game packet format in yuzu rooms: eden (default) or yuzu |  |
| `SSBU_YUZU_SERVER` | yuzu room server to join, as host:port |  |
| `SSBU_YUZU_TOKEN` | Optional token sent when joining a yuzu room |  |

## Switches: for developers and tests

| Switch | What it does | Default |
|---|---|---|
| `SSBU_ARC_NEW_SAVE_LANGUAGE` | With no save yet, tells ARCropolis the language the new save will have; on unless 0 |  |
| `SSBU_ARENA_END_NOERR` | Drops the false connection error after a Battle Arena fight's normal end; on unless 0 |  |
| `SSBU_ASYNC_DECODE` | Under DXVK, decodes textures off the render thread; 0 decodes on it |  |
| `SSBU_AUDIO` | Audio output on Windows: waveout picks the older output, none plays as with no sound device (tests) |  |
| `SSBU_AUDIO_HASH` | File that gets one line per audio buffer: index, frames, peak and a hash of its bytes |  |
| `SSBU_AUDIO_LATENCY_MS` | Milliseconds of sound kept queued ahead of the audio device (default 20) |  |
| `SSBU_AUDIO_LOG` | Logs every audio buffer the game appends; on unless unset or 0 |  |
| `SSBU_AUDIO_NULLCLOCK` | With no audio device, still takes the game's sound in real time and drops it; on unless 0 | on |
| `SSBU_AUDIO_TEST_DROP` | from,to in seconds of the run during which the audio device is treated as unplugged (tests) |  |
| `SSBU_BENCH` | Runs a test match with these fighters, as fighter[:costume][,fighter[:costume]], then exits with a result line |  |
| `SSBU_BENCH_MENU_TIMEOUT` | Seconds the bench test may take to get the fighters set up before it fails (default 180) |  |
| `SSBU_BENCH_PLAY` | A number other than 0 lets the player's own pads play the bench match |  |
| `SSBU_BENCH_SECONDS` | Seconds of play in the bench test match (default 20) |  |
| `SSBU_BUILD_COMMIT_CHECK` | Checks the commit stamped into the builds against the sources'; on unless 0 |  |
| `SSBU_CAPTURE` | Folder that shown frames are saved to as pictures |  |
| `SSBU_CAPTURE_AT` | Comma-separated fight frames to capture once each, instead of on a timer (Direct3D 11 and Metal) |  |
| `SSBU_CAPTURE_EVERY` | Seconds between captured frames (default 3) |  |
| `SSBU_CAPTURE_FROM` | First fight frame at which captures are taken (Direct3D 11 and Vulkan) |  |
| `SSBU_CAPTURE_MAX` | Most frames to capture (default 40) |  |
| `SSBU_CAPTURE_SURFACES` | With SSBU_CAPTURE, also saves every colour render target (Direct3D 11 and Metal) |  |
| `SSBU_CAPTURE_TEX_FMT` | Saves only cached textures of this format number when textures are captured (Direct3D 11 and Metal) |  |
| `SSBU_CAPTURE_TO` | Last fight frame at which captures are taken, though they go on after the fight ends (Direct3D 11 and Vulkan) |  |
| `SSBU_CAPTURE_WINDOW` | With SSBU_CAPTURE, also saves the window's picture as fitted into it |  |
| `SSBU_CHARACTERS` | Folder of new fighters, one subfolder with a fighter.json each; unset adds none |  |
| `SSBU_CLOCK` | Clock source on x64: qpc (system timer) or tsc (processor counter) |  |
| `SSBU_CODE_PATCHES` | 1 or 0 turns the mods' code patches on or off for this start, over the setting |  |
| `SSBU_COMPILE_DEVICE` | 0 or 1 forces whether compiler threads first build shaders on a second Direct3D 11 device |  |
| `SSBU_COMPILE_THREADS` | Number of shader compiler threads, within the renderer's limits (Direct3D 11 and Metal) |  |
| `SSBU_COMPUTE_FIRST` | Has compute programs' driver code made on a separate Direct3D 11 device first; 0 turns it off |  |
| `SSBU_CORE_MASKS` | 1 checks and keeps thread priorities and core masks as the console does |  |
| `SSBU_CPU_LIMIT` | n[@first]: keeps the process on n logical processors from first (tests of a smaller PC) |  |
| `SSBU_CRASH_BLAME` | Crash reports name a likely plugin; on unless 0 |  |
| `SSBU_CRASH_BLAME_KNOWN` | Crash reports recognise known plugin-linked crashes; on unless 0 |  |
| `SSBU_CRASH_TEST` | seconds[,hex guest address]: crashes on purpose then, to try the crash report |  |
| `SSBU_CRASH_UNLOADED` | Crash reports look up addresses in DLLs already unloaded; 0 turns it off |  |
| `SSBU_CSK_ADD_DELAY` | Milliseconds added to each character a plugin adds, to imitate a slow PC (tests) |  |
| `SSBU_CSK_GUARD` | Skips a faulty call in the CSK character plugin; 0 lets every call through |  |
| `SSBU_CSK_GUARD_LOG` | 1 logs each call seen by the CSK plugin guard |  |
| `SSBU_CSS_FIT` | Fits the character select grid when there are very many tiles; 0 leaves the hook out |  |
| `SSBU_CSS_HINT` | Prepares the fighter under the select screen's cursor ahead of time; 0 turns it off |  |
| `SSBU_CSS_LOG` | Logs the select screen's pictures and grid layouts; on unless unset or 0 |  |
| `SSBU_D3D_DEBUG` | Set to turn on Direct3D's debug layer, with its messages in the log |  |
| `SSBU_D3D_DRIVER_THREADS` | 0 stops the Direct3D 11 driver from using threads of its own, for measuring |  |
| `SSBU_DCDEFER_ALL` | Keeps memory the game gives back committed outside rollback fights too; on unless 0 |  |
| `SSBU_DCDEFER_ALL_MB` | Most megabytes of given-back memory kept committed that way (default 256) |  |
| `SSBU_DEBUG_AT` | Comma-separated module+0xoffset points where registers and stack are logged |  |
| `SSBU_DEBUG_CAMERA_HUNT` | Set to search memory for camera matrices and log who writes them (ultrawide research, Windows) |  |
| `SSBU_DEBUG_CAM_TRACE` | Logs both cameras every n fight frames (10 if not a positive number) |  |
| `SSBU_DEBUG_CAM_TRACE_OBJ` | Set to add the render camera object's starting data to the camera trace |  |
| `SSBU_DEBUG_END` | Ends the run after this many fight frames, or seconds of fight with an s suffix |  |
| `SSBU_DEBUG_FINAL` | first[,every]: fighters use their Final Smash in turn from that fight frame (every defaults to 600) |  |
| `SSBU_DEBUG_FRAMING_DUMP` | Logs the game's framing camera data every n fight frames (30 if not a positive number) |  |
| `SSBU_DEBUG_MATCH` | Fighters, stage and rules of the match, overriding what the menus chose |  |
| `SSBU_DEBUG_MATCH_LIST` | File of match settings, one line for each new match of the run |  |
| `SSBU_DEBUG_PANES` | Logs the HUD panes whose name, or a parent's name, contains this text |  |
| `SSBU_DEBUG_PANES_MOVED` | Set to log each HUD pane that the widescreen rules move |  |
| `SSBU_DEBUG_REFERENCE_VIEW` | Set to tell the game itself the picture shape; changes fights, for offline comparison only |  |
| `SSBU_DECODE_CHECK` | 1 also decodes each texture decoded in parallel bands whole and compares the results (tests) | off |
| `SSBU_DETERMINISTIC` | A value other than 0 makes the same input give the same fight: fixed random generators and steps |  |
| `SSBU_DET_OFF` | Bit mask of deterministic-mode parts to turn off: 1 generators, 2 input counting, 4 dropped refreshes |  |
| `SSBU_DISCORD_SIGNIN` | 1 signs in to Discord at start when there is no saved sign-in |  |
| `SSBU_DRIVER_STACKS` | Gives graphics driver threads 16 MB stacks; 0 keeps the driver's own sizes |  |
| `SSBU_DUMP_HLSL` | Folder each shader program's translated source is written to |  |
| `SSBU_DUMP_HOST1X` | Folder that gets each video engine execute's method registers and data |  |
| `SSBU_DUMP_MSL` | Folder each shader's Metal source is written to (macOS) |  |
| `SSBU_DUMP_SHADERS` | Folder each distinct guest shader program used is saved to |  |
| `SSBU_DXVK_CACHE_GUARD` | Stops two running copies writing DXVK's shader cache at once and repairs it (Linux); 0 turns it off |  |
| `SSBU_EXACT_F16` | 0 or 1 forces exact 16-bit float packing in Vulkan shaders, over the choice made for the graphics card |  |
| `SSBU_F4_AFTER_END` | Presses F4 (logs a frame's draws) this many shown frames after a test fight ends (Direct3D 11) |  |
| `SSBU_F4_AT` | Presses F4 (logs a frame's draws) at this second; on Direct3D 11 also at this fight frame |  |
| `SSBU_FIBER_RECLAIM_FROM` | Fiber slots in use before unused ones are reclaimed (default 1024, for tests) |  |
| `SSBU_FIGHTER_BIN` | Folder to load new fighters' script libraries from first |  |
| `SSBU_FIGHTER_SRC` | 0 loads no fighter source libraries, leaving the game's own scripts |  |
| `SSBU_FIGHT_HASH` | Writes each fighter's state and a hash every fight frame: 1 to standard output, else to that file |  |
| `SSBU_FIGHT_SCENE` | Checks the game's scene so that a match that was left stops counting as a fight; 0 turns it off | on |
| `SSBU_FIXED_SEED` | Number that the game's clock reads and random bytes for seeding are derived from |  |
| `SSBU_FP_GUARD` | Restores the usual floating point mode when a library changed it; 0 only counts | on |
| `SSBU_FRAME_INDEX` | Which window buffer the game draws into: 1 one frame behind (default), 2 the game's own, 0 immediate |  |
| `SSBU_FRAME_RATE_SLOWDOWN` | 1 lets the game slow down with late pictures, the old way, instead of catching up | off |
| `SSBU_FREEZE_CONFIRM` | Seconds with no frame before the first freeze report (default 15); 0 or 5: at 5 s as before |  |
| `SSBU_FREEZE_TEST` | After this many seconds the vsync thread stops once for 7 s, to try the freeze watchdog |  |
| `SSBU_FS_CRASH_AT` | Ends the process at the nth file-system crash point, to test save safety |  |
| `SSBU_FS_LOCK_STRICT` | 1 refuses to mount or commit a save when its lock cannot be taken |  |
| `SSBU_FUTEX` | ulock uses the older macOS wait call even where the newer one exists (tests) |  |
| `SSBU_GAME_ID_CHECK` | 0 loads a game library that does not match this runtime, after only saying so |  |
| `SSBU_GC_USB` | 0 does not read the GameCube adapter and similar USB devices directly |  |
| `SSBU_GFX_DEBUG` | Bit mask of renderer debug changes, such as 2 no depth test, 16 log one frame's draws |  |
| `SSBU_GFX_FIND` | Looks for other copies in guest memory of shader programs whose name contains this text |  |
| `SSBU_GFX_LOG_AFTER_COMPUTE` | Logs a frame's draws this many seconds after the first compute dispatch |  |
| `SSBU_GFX_LOG_AT` | Comma-separated seconds at which to log a frame's draws, with SSBU_GFX_DEBUG bit 16 (default 10) |  |
| `SSBU_GFX_LOG_CB` | Constant buffer bank number the draw log dumps in full; all means every bank on Direct3D 11 |  |
| `SSBU_GFX_LOG_FRAMES` | Number of frames each draw log covers (default 1, F4 takes 2) |  |
| `SSBU_GFX_LOSE_DEVICE_AT` | Second at which Direct3D 11 acts as if the GPU hung (tests) |  |
| `SSBU_GFX_MAGENTA` | With SSBU_GFX_DEBUG bit 32, turns magenta only draws whose pixel shader name contains this text |  |
| `SSBU_GFX_PS_FILE` | Shader source file that replaces the pixel shader named by SSBU_GFX_PS_FOR |  |
| `SSBU_GFX_PS_FOR` | Name of the pixel shader that SSBU_GFX_PS_FILE replaces |  |
| `SSBU_GPU_THREAD` | 0 runs GPU submissions without the separate renderer thread, for comparison |  |
| `SSBU_GPU_TIMES` | Second from which one frame's GPU times are measured and logged |  |
| `SSBU_GPU_TIMESTAMPS` | Measures each shown frame's GPU time; 0 turns it off |  |
| `SSBU_GPU_WATCH` | GPU address whose covering uploads are logged |  |
| `SSBU_H264_AHEAD` | Opens the Windows video decoder ahead of time during start; 0 turns it off |  |
| `SSBU_HEAP_TRIM` | Linux: returns freed memory to the system before a fight; 0 turns it off |  |
| `SSBU_HID_PLUGIN` | Answers plugins' keyboard, mouse and controller list reads natively; 0 runs the SDK's own code |  |
| `SSBU_HITCH` | Logs each frame longer than this many milliseconds and what the threads did |  |
| `SSBU_HLSL` | Vulkan shader conversion: own uses only the built-in converter, vkd3d sends every program through vkd3d |  |
| `SSBU_HOST_FRAMES` | Set to include the runtime's own stack frames in stack listings |  |
| `SSBU_HOST_PRIORITIES` | 1 makes host thread priorities follow the guest threads' priorities |  |
| `SSBU_ICACHE_FILL` | 0 leaves call-site caches empty, so every call looks up its target (tests) |  |
| `SSBU_ICACHE_LOG` | Set to log how many call-site caches are emptied when a hook or module changes (tests) |  |
| `SSBU_INPUT_VERIFY` | Set to check that cached input buffers still match guest memory when used (debugging) |  |
| `SSBU_INTERP_PROBE` | File for research data on what the game's graphics data does between pictures (Direct3D 11) |  |
| `SSBU_KEPT_VERIFY` | Set to check that kept constant buffers still match guest memory when drawn (debugging) |  |
| `SSBU_KEYBOARD_MOVEMENT` | How keys move the stick: full, ssf2 or leverless; over controllers.ini |  |
| `SSBU_LAT_TRACE` | File that gets a latency trace of refreshes, frames and player 1's inputs |  |
| `SSBU_LOADING_ANIM` | 0 shows no loading animation, leaving the window black while starting |  |
| `SSBU_LOADING_ANIM_FAST` | Loading animation drawing: 2 cached and still parts once (default), 1 cached pictures, 0 the old way |  |
| `SSBU_LOADING_ANIM_SHOT` | BMP file that the loading animation's 10th picture is saved to (tests) |  |
| `SSBU_LOADING_ANIM_STOP` | Stops the loading animation when the game draws but cannot be seen; on unless 0 | on |
| `SSBU_LOG_DISPATCH` | Logs the first n compute dispatches |  |
| `SSBU_LOG_HOST1X` | Logs the first n executes of each video engine with the methods set |  |
| `SSBU_LOG_MOVIE_PACE` | Logs how steadily video frames are decoded while a movie plays; on unless 0 | on |
| `SSBU_LOG_STATS` | Set to also write the overlay's detailed statistics to the log every 5 seconds |  |
| `SSBU_LOG_STENCIL` | Logs the first n writes to the stencil registers |  |
| `SSBU_LOW_LATENCY_HOLD` | With low latency, also holds back the previously shown buffer; 0 holds only the refresh signal |  |
| `SSBU_LOW_LATENCY_HOLD_NET` | Same buffer hold during online fights; 0 holds only the signal online |  |
| `SSBU_LOW_LATENCY_MARGIN` | Milliseconds left for the graphics card when delaying the frame's start (default 4) |  |
| `SSBU_LOW_LATENCY_RB_MS` | Milliseconds a rollback's long frame time is remembered for low latency (default 10000) |  |
| `SSBU_MAP_GUARD` | 1 makes a memory mapping's source inaccessible while mapped, to catch stray accesses |  |
| `SSBU_MARKS_AGAIN` | Restarts the game once when a needed memory area is taken; 0 turns it off |  |
| `SSBU_MASTERY_PANEL` | The online character select shows mastery points; 0 shows the game's own numbers | on |
| `SSBU_MASTERY_PRESENCE` | Discord presence shows fighter mastery; 0 shows GSP and leaderboard position | on |
| `SSBU_MASTERY_REPORT` | Adds mastery data to online match reports; 0 sends the report without it | on |
| `SSBU_MASTERY_TIME_END` | Counts fights ending near the time limit as ended by time in mastery reports; 0 turns it off | on |
| `SSBU_MENU_AT` | Second at which the settings menu is opened (tests) |  |
| `SSBU_MENU_KEYS` | Scripted settings menu keys as seconds:KEY, comma-separated (tests) |  |
| `SSBU_MENU_OSK` | seconds:title, opens the on-screen keyboard at that time (tests) |  |
| `SSBU_MESA_CACHE` | Linux: keeps the game's Mesa shader cache in a folder of its own; 0 turns it off |  |
| `SSBU_MESA_CACHE_GB` | Size limit in GB of that Mesa shader cache (default 4) |  |
| `SSBU_METAL_READY` | macOS: reads the ready-made Metal pipeline archives; 0 does not |  |
| `SSBU_MINIDUMP` | Crash minidumps: 0 writes none, full includes all memory |  |
| `SSBU_MODS_GATE` | Makes the game wait for plugins to finish adding characters; 0 skips the wait |  |
| `SSBU_MODS_GATE_FAST` | Ends that wait as soon as the plugins' round is over; on unless 0 | on |
| `SSBU_MODS_GATE_TRACE` | 1 logs thread sleeps around the mod mount, to check the wait's timing | off |
| `SSBU_MOD_PLAY` | 0 turns off reading and comparing the two games' mods before an online match |  |
| `SSBU_MOD_REFRESH_MB` | Most MB of mod file snapshots held in memory for live refresh; files past it are not refreshed; 0 turns refresh off |  |
| `SSBU_MOD_REFRESH_TRACE` | Set to any value to log watched material files and material refresh details |  |
| `SSBU_MONITOR_RATE_THREAD` | 0 asks the monitor's refresh rate where it is needed instead of on a thread of its own |  |
| `SSBU_MOVIE_AT_60` | 0 leaves the frame rate as set while a movie plays instead of dropping to 60 | on |
| `SSBU_MSL_OLD` | 1 generates the older Metal shader text, under that version's names, for comparison | off |
| `SSBU_MSL_VERSION` | Metal shader language version: 30 by default, 31 for 3.1, 0 for Metal's own choice |  |
| `SSBU_NET_DELAY_LOG` | 1 also logs the online input delay state every 600 calls, not only when it changes | off |
| `SSBU_NET_GAME_OVER` | 0 stops counting and reading the game's own end of an online match | on |
| `SSBU_NET_LAN` | 0 stops a hosted room from announcing itself on the local network |  |
| `SSBU_NET_LAN_PORT` | UDP port of the local network room announcements, for local tests |  |
| `SSBU_NET_LAN_TEST` | 1 sends and listens for room announcements on 127.0.0.1 only, for tests |  |
| `SSBU_NET_LOG` | Network logging: 1 for a summary, 2 for every call |  |
| `SSBU_NET_PENALTY` | game keeps the game's own online penalty and temporary bans; otherwise the penalty is off |  |
| `SSBU_NET_PENALTY_LOG` | 0 stops the log lines about the online penalty | on |
| `SSBU_NET_PENALTY_TEST` | Adds test penalty records in the menus: count, then optionally menu frames to wait and record kind |  |
| `SSBU_NET_PING_STEADY` | 0 turns off keeping the ping overlay still during a rollback match | on |
| `SSBU_NET_RESCUE` | 0 turns off reconnecting to the lobby after a direct connection fails and the lobby stops hearing the game |  |
| `SSBU_NET_ROOMS_RELAY` | On official lobbies, 1 sends rooms and arenas through the relay only, 0 lets them connect directly |  |
| `SSBU_NET_SEND_ERRORS` | 0 stops logging the first packet the system refuses to send, for each reason |  |
| `SSBU_NET_SIM` | Simulated bad link for rollback messages, for tests: delay in ms, then optionally loss percent and jitter ms |  |
| `SSBU_NET_TEST_BLOCK` | Drops every direct packet this many seconds after the start, for tests; 0 from the start |  |
| `SSBU_NET_TEST_GATEWAY` | Address as ip:port of the PCP or NAT-PMP gateway to ask instead of the router, with no UPnP, for tests |  |
| `SSBU_NET_TEST_LEARN` | 0 stops learning a player's address from their hello packets, for tests |  |
| `SSBU_NET_TEST_LOSE` | Silently loses direct packets between two times in seconds, as start,end, or while the file named by @file exists |  |
| `SSBU_NET_TEST_NAT` | Simulates a router of kind 1 to 4 between this game and the others, for tests |  |
| `SSBU_NET_TEST_ROOMS` | Makes each room scan find fake rooms built from a saved file, or clone of the first real one, then optionally a count |  |
| `SSBU_NET_TEST_SAVE_ROOM` | File a room host writes its network data to once a second, for the room list tests |  |
| `SSBU_NET_TEST_UPNP` | 1 makes the simulated test router forward the game's port |  |
| `SSBU_NET_UPNP` | 0 stops asking the router to open or map the game's port |  |
| `SSBU_NEWS` | 0 turns off the news popup |  |
| `SSBU_NEWS_AT` | Shows the news popup this many seconds after the start, for tests |  |
| `SSBU_NEX_ARENA_STRUCT` | 0 reads the online arena search value only as a bare string, the old way | on |
| `SSBU_NEX_LOCAL` | 1 runs the online game server inside the game, for tests |  |
| `SSBU_NO_DEPTH_SAMPLING` | Set to any value to stop using depth buffers as textures; F5 toggles it |  |
| `SSBU_NO_PICTURE_READBACK` | 1 never reads back pictures the 2D engine has written |  |
| `SSBU_NO_RESIDENT` | Set to any value to always read compute shader results back to game memory, for debugging |  |
| `SSBU_NO_RESIDENT_PAGES` | Set to any value to stop checking GPU-resident regions for changes in game memory, for debugging |  |
| `SSBU_NO_UPLOAD_RINGS` | Set to any value to turn off the Direct3D 11 upload ring buffers |  |
| `SSBU_NVMAP_LIMIT` | Lowers the limit of GPU memory handles so that they run out sooner, for tests; at least 64 |  |
| `SSBU_NV_CACHE` | 0 leaves NVIDIA's shader cache in the driver's default folder instead of the game's own |  |
| `SSBU_NV_CACHE_CHECK` | 0 turns off the log line and warning about the NVIDIA shader cache size |  |
| `SSBU_NV_CACHE_EARLY` | 0 sets up the NVIDIA shader cache folder later instead of early in Direct3D 11 startup |  |
| `SSBU_NV_CACHE_GB` | Size in GB given to the NVIDIA driver's shader cache; 8 by default, 0 sets none |  |
| `SSBU_NV_CACHE_MB` | Most MB the game's own NVIDIA shader cache folder may hold; 3072 by default, 0 means no limit |  |
| `SSBU_NV_GUARD` | 0 turns off the checks on GPU address mappings and sync point ids | on |
| `SSBU_ONLINE_COUNTRY` | Two-letter country code reported to online mode; US by default |  |
| `SSBU_ONLINE_SERVER` | Online game server as host:port, or off to turn online mode off |  |
| `SSBU_ONLINE_STUN` | STUN server as host:port that a host asks for its outside address when UPnP opens nothing; off disables it |  |
| `SSBU_PAD_BACKEND` | xinput reads controllers through XInput only instead of SDL3 |  |
| `SSBU_PERF_FIGHTS` | 1 also records performance numbers fight by fight |  |
| `SSBU_PERF_FRAMES` | File every frame's time in milliseconds is written to, one per line |  |
| `SSBU_PERF_SESSION` | 0 turns off counting and writing the session's performance numbers |  |
| `SSBU_PERF_SESSION_ASYNC` | 0 writes the performance report on the thread that shows frames, as before |  |
| `SSBU_PLUGIN_VERSION_WARN` | 0 turns off the warning about plugins built for another game version | on |
| `SSBU_PREPARE_SHADERS` | Vulkan shader preparation at start: 0 skips it, 1 does it even if the cache says it is done |  |
| `SSBU_PRESENT_HASH` | File a line with a hash and brightness grid of each shown picture is written to, on Direct3D 11 |  |
| `SSBU_PRIORITY_QUEUES` | 1 orders the waiters on mutexes, condition variables and addresses by priority, as the console does |  |
| `SSBU_PROFILE_AT` | Starts the profiler this many seconds after the start |  |
| `SSBU_PROFILE_RAW` | Set to any value to also write every sampled stack of a profile raw, for other tools |  |
| `SSBU_PROFILE_SECONDS` | Length in seconds of a profile run, over the caller's own length |  |
| `SSBU_PROFILE_TOP` | Number of lines in the profiler's lists of busiest functions; 25 by default |  |
| `SSBU_QP_UTC_MIN` | This PC's offset from UTC in minutes as used to prefer nearby Quickplay rooms, for tests |  |
| `SSBU_QUIT_NOERR` | 0 lets the game queue its own connection error after the opponent disconnected notice |  |
| `SSBU_QUIT_NOTICE` | 0 turns off watching for an opponent leaving after a fight and the notice about it |  |
| `SSBU_QUIT_NOTICE_LATE_S` | The opponent's silence must begin within this many seconds of the fight's end to count as leaving |  |
| `SSBU_QUIT_NOTICE_ROOMS` | 1 also shows the opponent left notice in arenas and local wireless rooms, not only Quickplay |  |
| `SSBU_QUIT_NOTICE_S` | Seconds of silence after a fight before the opponent is said to have disconnected; 3 by default |  |
| `SSBU_RANKED_REFEREE` | Address 127.0.0.1:port of a local referee that finished Quickplay matches are sent to for rating |  |
| `SSBU_RA_DRAW_HIDDEN` | 1 draws the run-ahead frames that are never shown | off |
| `SSBU_RA_JOBS` | 0 turns off waiting for the game's job batches to finish before a run-ahead save |  |
| `SSBU_RA_JOBS_MS` | Most milliseconds a run-ahead save waits for job batches to finish; 8 by default |  |
| `SSBU_RA_KEEP` | 1 keeps run-ahead on even when the fight runs too slowly |  |
| `SSBU_RA_SHOW_WAIT` | Most milliseconds a run-ahead load waits for the frame to be shown first; 20 by default, 0 does not wait | 20 |
| `SSBU_RA_STATS` | 1 also times shown frames without run-ahead, to compare | off |
| `SSBU_RA_TRACE` | File a line for each real and shown fight state is written to, for run-ahead tests |  |
| `SSBU_RB` | Rollback netplay: 1 turns it on, 0 keeps it from being turned on by default |  |
| `SSBU_RB_ARENA_END` | 0 ends a rollback match in a Battle Arena as over instead of asking the arena's own scene end | on |
| `SSBU_RB_ARENA_NOTE` | 0 hides the note in an arena saying whether rollback is enabled and why not |  |
| `SSBU_RB_ASLEEP` | 0 wakes every guest thread when holding them for a save, instead of leaving sleeping ones asleep |  |
| `SSBU_RB_AUDIO_SPLICE` | How sound is joined after a rollback: 0 none, 1 the older way; unset uses the newer way |  |
| `SSBU_RB_AUTO` | Savestate stress test: frame to save at, frames between loads, then optionally the number of loads |  |
| `SSBU_RB_AUTO_COST_FILE` | File the measured rollback cost used by automatic input delay is kept in |  |
| `SSBU_RB_AUTO_COST_MS` | Rollback cost in milliseconds used by automatic input delay instead of the measured one, for tests |  |
| `SSBU_RB_AUTO_DELAY_LESS1` | 0 does not take one frame off the automatic input delay | on |
| `SSBU_RB_AUTO_DELAY_V2` | 0 uses the older automatic input delay rule |  |
| `SSBU_RB_AUTO_DELAY_V5` | 0 leaves this PC's rollback cost out of the automatic input delay | on |
| `SSBU_RB_BENCH` | Saves at every fight frame for a benchmark, given as first frame,count |  |
| `SSBU_RB_BIND` | Address of this PC the direct rollback link listens on alone |  |
| `SSBU_RB_CATCH_HASH` | 0 compares fight hashes of first-pass frames only, not of frames run again | on |
| `SSBU_RB_CATCH_SLOW` | A rollback catch-up slower than this many milliseconds gets its own log line; 25 by default |  |
| `SSBU_RB_CHECKLOAD` | Checks memory pages against the shadow copy: 1 after saves and loads, 2 after loads only |  |
| `SSBU_RB_CLOCK` | 0 uses the real clock during rollback fights instead of the fixed one |  |
| `SSBU_RB_CLOCK_MOVIE_REAL` | 0 stops other threads reading real time while a movie plays in a rollback fight |  |
| `SSBU_RB_CLOCK_STALL` | Milliseconds the main thread waits mid-frame before other threads' clock moves on; 100 by default, 0 off |  |
| `SSBU_RB_CLOCK_STALL_MOVIE` | The same clock stall limit in milliseconds while a movie plays; 20 by default |  |
| `SSBU_RB_CLOCK_STALL_SYNC` | 0 keeps the time handed out during a clock stall, which can make the two games differ |  |
| `SSBU_RB_COOL_HASH` | 0 turns off checking a cooling memory page by its hash | on |
| `SSBU_RB_COPY_EARLY` | 0 starts the copy threads only once all pages are listed; 2 alternates for tests |  |
| `SSBU_RB_COPY_GATE` | 0 waits for every called copy thread, not only those that took jobs |  |
| `SSBU_RB_COPY_GATE_FLIP` | Every other this many logic frames waits for all copy threads, to compare both ways in one run |  |
| `SSBU_RB_COPY_THREADS` | Number of host threads that copy savestate pages; by default set from the CPU count |  |
| `SSBU_RB_DCDEFER` | Memory given back in a rollback fight stays committed: 1 to the fight's end, 2 until reused, 0 off |  |
| `SSBU_RB_DCDEFER_PRE` | 0 does not keep given-back memory committed from the set-up copy on, only during the fight | on |
| `SSBU_RB_DELAY_RULE` | online picks the input delay by online mode's rule on a direct or relay link too, for tests |  |
| `SSBU_RB_DROPS` | 1 leaves the game's own catching up of dropped frames on in a rollback fight | off |
| `SSBU_RB_EARLY_SEND` | Pad sent at the frame's first read: 1 by default, 0 at the next safe point, 2 both |  |
| `SSBU_RB_FAST` | 0 runs rolled-back frames again at normal speed and shows them, for tests | on |
| `SSBU_RB_FC_LOCAL` | 0 leaves the game in its online mode during a rollback match | on |
| `SSBU_RB_FIBER_FIGHT` | 0 keeps unused thread stacks until the fight ends | on |
| `SSBU_RB_FIBER_FREE` | 0 never deletes thread stacks once a savestate has been made | on |
| `SSBU_RB_FIBER_SCALE` | 0 deletes two unused thread stacks a frame however many are waiting | on |
| `SSBU_RB_FIXCLOCK` | 0 uses the real time of day in rollback matches instead of one all players share |  |
| `SSBU_RB_FS_LOAD` | 1 loads a savestate even when a game file open at its save has been closed since | off |
| `SSBU_RB_FS_ROM` | 0 refuses a load after any game file closed, including read-only RomFS files | on |
| `SSBU_RB_GC_CATCH` | 1 runs the game's Lua garbage collector in the real frame that ends a rollback catch-up |  |
| `SSBU_RB_GC_MS` | Most milliseconds of Lua garbage collection in any real frame of a fight |  |
| `SSBU_RB_GC_RERUN` | 1 also runs the game's Lua garbage collector in frames run again |  |
| `SSBU_RB_GEN_CHECK` | 0 turns off comparing the game's random generator state between players | on |
| `SSBU_RB_GIVE_UP` | 0 keeps retrying a wrong input guess that no savestate can roll back | on |
| `SSBU_RB_GPU_REPROTECT` | Saves between write-protecting GPU memory pages again to catch CPU writes; 60 by default |  |
| `SSBU_RB_GPU_WARMUP` | Saves in a fight before any GPU memory is left out of savestates; 120 by default |  |
| `SSBU_RB_HASH` | 1 hashes the fight state every frame and writes it to build/rb_hash.txt | off |
| `SSBU_RB_HASHALL` | 1 also hashes the fight state in the middle of a rollback catch-up | off |
| `SSBU_RB_HOLD_REPORT` | Number of reports naming threads that do not stop for a save or load, short waits included |  |
| `SSBU_RB_HOLD_SLOW` | Reports threads not yet stopped after this many milliseconds, for tests |  |
| `SSBU_RB_INPUT` | Test input for player 1 on wall time, as period;frame:button[/hold] entries separated by commas |  |
| `SSBU_RB_IO_BARRIER` | 0 turns off the wait that guards events a rollback cannot undo, such as a thread starting or ending |  |
| `SSBU_RB_IO_BARRIER_MS` | Longest wait in milliseconds at the rollback barrier before irreversible events; 1000 by default |  |
| `SSBU_RB_IO_MAINWAIT` | 0 judges a waiting main thread at that barrier by its heartbeat alone | on |
| `SSBU_RB_IO_START` | 0 does not wait at the rollback barrier before a guest thread starts | on |
| `SSBU_RB_IO_TRACE` | 1 logs each guest thread made and ended and each game file opened and closed | off |
| `SSBU_RB_KEEPHOLD` | 0 releases guest threads after a save even when a load follows at once | on |
| `SSBU_RB_KEEP_FIGHTER` | 0 puts the whole player record back after a rollback match, without keeping the fighter's numbers | on |
| `SSBU_RB_KPOOL` | 0 allocates savestate records fresh each time instead of reusing freed ones | on |
| `SSBU_RB_LATE_END` | 0 makes a thread ending in a rollback fight wait first instead of ending for the game at once |  |
| `SSBU_RB_LATE_START` | 0 makes the main thread wait to start a thread mid-fight instead of creating its host thread later |  |
| `SSBU_RB_LAZY_FIRST` | 1 makes the first savestate share memory pages lazily instead of copying them |  |
| `SSBU_RB_LAZY_SHADOW` | 0 keeps a full shadow copy of every memory page |  |
| `SSBU_RB_LEFT_REPORT_NOW` | 1 writes the report for a player who left at once instead of after the fight goes on | off |
| `SSBU_RB_LINK_DELAY_MS` | Holds every received rollback message this many milliseconds, for tests |  |
| `SSBU_RB_LINUX` | Linux rollback netplay: 0 turns it off, 1 turns it on even with an older kernel |  |
| `SSBU_RB_LIST_BITS` | 0 walks all memory when the list of changed pages overflows | on |
| `SSBU_RB_LITE` | Bit mask of presentation work left out of frames run again; 49 by default |  |
| `SSBU_RB_LITE_POST1` | 1 also leaves presentation work out of the start of the last catch-up frame | off |
| `SSBU_RB_LOADNT` | 1 copies memory on a load with non-temporal writes that bypass the cache |  |
| `SSBU_RB_LOAD_APART` | Linux Vulkan: 0 makes a load wait for the last frame on the GPU, 2 also counts rewritten reads for tests |  |
| `SSBU_RB_LOAD_BESIDE_GPU` | 0 copies a load's memory only after the GPU queue has drained | on |
| `SSBU_RB_LOAD_GPU_DONE` | 0 lists GPU-written pages separately even when the GPU queue has already finished | on |
| `SSBU_RB_LOAD_GPU_EARLY` | 0 compares GPU memory pages after the GPU queue finishes, not while it still runs | on |
| `SSBU_RB_LOAD_HOST` | A copy thread puts back the host-side state during a state load; 0 does it after the memory copy | on |
| `SSBU_RB_LOAD_MERGE` | Puts older states' records back in one pass with the load's page list; 0 off, 1 on (default), 2 alternates for tests |  |
| `SSBU_RB_LOAD_PUTS` | Copy threads also put back older states' records during a load; 0 has one thread list them |  |
| `SSBU_RB_LOAD_RETRY_MS` | Milliseconds a load releases and re-holds threads waiting for one to leave a job (default 20) |  |
| `SSBU_RB_LOAD_SIGNALS` | Signals raised during a state load wake their waiters only at its end; 0 wakes them at once |  |
| `SSBU_RB_LOAD_UNDO_SKIP` | A load of an older state skips syncing pages that the undo records will overwrite; 0 turns it off | on |
| `SSBU_RB_LOG` | Writes more rollback lines to the log, with any value other than 0 |  |
| `SSBU_RB_LOOK` | Threads prepare the next save while the game waits for the display; 0 turns it off |  |
| `SSBU_RB_LOOK_THREADS` | Number of threads for the look ahead before a save, 1 to 4 (default 2, or 1 with 4 processors or fewer) |  |
| `SSBU_RB_LOOP_EARLY` | The loop test mode takes in arrived pads before deciding whether to save; 0 restores the older order | on |
| `SSBU_RB_LW_RESTORE` | With 1, a Local Wireless room match gets the game's own set-up back after the fight, as a Quickplay match does |  |
| `SSBU_RB_MAP` | With 1, hooks the game's allocations so that chosen blocks are left out of fight saves and loads (default off) |  |
| `SSBU_RB_MAP_CENSUS` | Counts hot pages by allocation site and writes a report: first save, number of saves, output file |  |
| `SSBU_RB_MAP_SKIP` | File of allocation sites to leave out of states, replacing the built-in list; 0 leaves none out |  |
| `SSBU_RB_MARKS` | Fight saves and loads use the store marks to find written blocks; 0 turns it off |  |
| `SSBU_RB_MARKS_CHECK` | With 1, checks the store marks against the write watch at every save (test) |  |
| `SSBU_RB_MARK_WALK` | Copy threads find the marked pages during saves and loads; 0 has one thread do it |  |
| `SSBU_RB_MAXBACK` | Frames the game runs past a peer's newest pad before waiting, which is also the deepest rollback, 1 to 16 |  |
| `SSBU_RB_MOVIE_END_2D_FRAMES` | Logic frames after which a movie started for 2D rendering counts as ended (default 400) |  |
| `SSBU_RB_MOVIE_END_FRAMES` | Logic frames after which a Final Smash movie counts as ended (default 300) |  |
| `SSBU_RB_MOVIE_FRAMES` | Ties what fighters see of a movie to the logic frame instead of decoding speed; 0 turns it off |  |
| `SSBU_RB_MOVIE_PREP_FRAMES` | Logic frames after preparing a movie at which it counts as ready (default 30) |  |
| `SSBU_RB_MOVIE_WAIT_MS` | Milliseconds to wait for a movie that is not loaded yet before starting it (default 0) |  |
| `SSBU_RB_NET` | Rollback netplay mode: online, relay, net, or loop for a one-game test, with comma-separated settings; off for none |  |
| `SSBU_RB_NET_BOT` | Has a bot play this game's player in net tests; calm keeps the bot on the stage |  |
| `SSBU_RB_NET_BOT_CSTICK` | Number of the player, 1 to 8, whose test bot also jumps and pushes the C-stick in the air |  |
| `SSBU_RB_NET_CHECK_EVERY` | Hashes and compares the fight only on logic frames that are multiples of this number (default 1) |  |
| `SSBU_RB_NET_EARLY` | With 1, clears dropped refreshes outside fights too and fixes the clock from the match set-up | off |
| `SSBU_RB_NET_HIDE` | Only the last frame of a catch-up is drawn; 0 draws every frame run again |  |
| `SSBU_RB_NET_HOLD` | With sleep, the time sync holds a frame by sleeping at the safe point instead of adjusting the display timing |  |
| `SSBU_RB_NET_LAZY` | Leaves out saves of frames that need none in net mode; 0 saves every frame | on |
| `SSBU_RB_NET_LIVE` | Plays this game's player from its own controllers (default unless a bot is set); 0 lets a bot play |  |
| `SSBU_RB_NET_PLAYERS` | Number of players in a networked match, 2 to 4 (default 2) |  |
| `SSBU_RB_NET_SAVE_EVERY` | Saves a state at least every n-th logic frame while pads are guessed (default 2), or auto |  |
| `SSBU_RB_NET_SETTLE_MS` | Longest wait in milliseconds for loading threads to settle on each frame before a fight (default 0, off) |  |
| `SSBU_RB_ONLINE_COUNT` | Counts an online match's players from the game's own table; 0 counts them by recently contacted addresses | on |
| `SSBU_RB_ONLINE_MODE` | Sets up an online rollback fight with this melee mode number instead of the default |  |
| `SSBU_RB_OVER_AFTER` | Frames after the fight at which the delayed netcode's match-over is asked (default 0) | 0 |
| `SSBU_RB_OVER_LATE` | Holds the online step when the other game's end moves it during the rollback fight; 0 turns this off | on |
| `SSBU_RB_PARK_MS` | Longest wait in milliseconds for all game threads to park for a save or load (default 500) |  |
| `SSBU_RB_PATH_DELAY` | Lets the automatic input delay rise during a match to suit the connection; 0 keeps the delay fixed | on |
| `SSBU_RB_PENALTY_SETTLE` | Settles the game's own online disconnect penalty at the end of a match; 0 turns this off | on |
| `SSBU_RB_PENDING_MAX` | Most saves in a row left out while a rollback is still pending (default 8) | 8 |
| `SSBU_RB_PENDING_SAVE` | With 1, saves states even while a rollback is still pending | off |
| `SSBU_RB_PERF` | With 1, logs one line of frame costs at the end of a networked fight | off |
| `SSBU_RB_PHASH` | Compares steady pages by hash: 1 ordinary pages, 2 GPU pages too (default), 0 compares bytes |  |
| `SSBU_RB_PIN` | Pins fight threads to processor cores: 1 picks them, or give three hex masks for main, copy and other threads |  |
| `SSBU_RB_PRE_BARRIER` | With 1, takes the first whole memory copy at the loading barrier instead of at the match set-up | off |
| `SSBU_RB_PRE_HOLD` | Waits longer before the fight for another game that is still loading; 0 turns it off |  |
| `SSBU_RB_PRE_MAX_MS` | Longest wait in milliseconds before the fight for another game that is still being heard from |  |
| `SSBU_RB_PROF` | With 1, the rollback bench also prints the timed parts of saves and loads | off |
| `SSBU_RB_PROFILE` | Runs the sampling profiler for this many seconds, sampling only while frames are run again |  |
| `SSBU_RB_QFREE` | Frees a catch-up frame's display buffer at once; 0 goes through the display refresh thread | on |
| `SSBU_RB_QP_END_DROP` | Handles the other game leaving first as a Quickplay rollback match ends; 0 turns it off | on |
| `SSBU_RB_QUIET_CHECK` | With 1, leaves the game's 31 second quiet-connection check on during rollback matches | off |
| `SSBU_RB_QUIET_MS` | Milliseconds the rollback safe point waits in a fight for other game threads to be waiting (default 4) |  |
| `SSBU_RB_REPORT_AT` | Logs the rollback costs once, this many frames into a fight (test) |  |
| `SSBU_RB_RERUN_ANCHOR_LEFT` | Saves the newest all-real catch-up frame only with at least this many frames left to run (default never) |  |
| `SSBU_RB_RERUN_GUESS_EVERY` | During a catch-up, also saves one of every n guessed frames (default 0, off) | 0 |
| `SSBU_RB_RERUN_KEEP_BACK` | Keeps a state in a catch-up once the newest one is more than this many frames back (default 8) |  |
| `SSBU_RB_RERUN_LAST_DEFER` | Leaves the save after a catch-up's last frame to a later frame when possible; 0 saves at once | on |
| `SSBU_RB_RERUN_LAST_SAVE` | With 1, saves the state after a catch-up's last frame | off |
| `SSBU_RB_RERUN_LAZY` | A catch-up saves only states that a later rollback can return to; 0 saves at a fixed spacing |  |
| `SSBU_RB_RERUN_REAL` | With 1, a catch-up saves once, at the newest frame whose pads are all real (test) | off |
| `SSBU_RB_RERUN_SAVE` | Saves every n-th frame of a catch-up and the last (1 all, 0 last only); setting it turns lazy saving off | 3 |
| `SSBU_RB_RESTORE_ALL` | With 1, restores the whole online match set-up after the fight, not only what the results need |  |
| `SSBU_RB_RESULTS_SKIP` | Ends an online match results countdown once every player has pressed A; 0 turns this off | on |
| `SSBU_RB_RESYNC` | After a desync, rolls back and runs frames again with both games' pads; 0 turns it off | on |
| `SSBU_RB_RESYNC_ANCHOR` | Saves a state at least every n logic frames so a resync always has a near one (default 0, off) |  |
| `SSBU_RB_RESYNC_DEPTH` | Furthest in logic frames that a resync try after the first goes back (default 90, at least 10) |  |
| `SSBU_RB_RESYNC_FIRST` | Furthest in logic frames that the first resync try goes back (default 60, at least 10) |  |
| `SSBU_RB_RESYNC_HOPELESS` | Stops retrying a resync target that had no state to load; 0 keeps asking | on |
| `SSBU_RB_RESYNC_SHORT` | Caps how far back a first resync goes and stops after one that changes nothing; 0 turns this off | on |
| `SSBU_RB_RESYNC_TRIES` | Resyncs allowed while no frame hashes alike before giving up for the fight (default 3) |  |
| `SSBU_RB_RING` | Ring rollback test: first fight frame, interval, depth, load count and optionally states kept |  |
| `SSBU_RB_RING_HIDE` | With 1, the ring test does not draw its catch-up frames except the last |  |
| `SSBU_RB_RING_ROTATE` | With 1, the ring test loads go back 1 up to the set depth in turn and time each depth | off |
| `SSBU_RB_RING_SAME` | With 1, saves at every safe point, even twice for the same logic frame | off |
| `SSBU_RB_RING_STATES` | Number of rollback states to keep |  |
| `SSBU_RB_SAVE_DRAIN` | With 1, a save waits for the GPU's queue to empty before copying memory | off |
| `SSBU_RB_SAVE_GPU` | With wait, a save waits for the GPU's pending work and copies its pages again itself |  |
| `SSBU_RB_SAVE_HOME` | Does not save while a game thread is away running a job; 0 saves anyway | on |
| `SSBU_RB_SAVE_RETRY_MS` | Milliseconds a save retries while a thread is in a job before skipping the save (default 4) |  |
| `SSBU_RB_SD_KEEP_LATCH` | With 1, leaves the online step's match-over flag set when a tie goes to sudden death |  |
| `SSBU_RB_SEED` | Number that seeds the random generators so fights start alike; it must be the same in both games |  |
| `SSBU_RB_SEED_FIGHT` | With 0, SSBU_RB_SEED does not seed the script random generators as the fight starts |  |
| `SSBU_RB_SETTLE_RUNS` | A load releases and commits guest pages in whole runs; 0 turns it off, on macOS 1 turns it on |  |
| `SSBU_RB_SHADOW_DROP` | Releases the memory copy after an online match: 0 keeps it, 1 releases gradually (default), 2 releases all of it |  |
| `SSBU_RB_SHADOW_DROP_MS` | Milliseconds per step spent releasing the memory copy (default 1.5); 0 releases a fixed amount per step |  |
| `SSBU_RB_SKIP` | A mask of job kicks left out of re-run frames; also read as hex address ranges left out of saved states |  |
| `SSBU_RB_SKIPF` | Bit mask of game functions that frames run again skip (default 37, 0 none) |  |
| `SSBU_RB_SKIP_GPU` | Leaves GPU memory out of fight states: 1 on, 2 also a variant applied after a warm-up, unset off |  |
| `SSBU_RB_SLOT_ORDER` | A catch-up gets the display buffers in the order of its first pass; 0 turns this off | on |
| `SSBU_RB_SM` | State map: saves and loads check only recently written pages; 0 checks the whole memory area | on |
| `SSBU_RB_SM_CALL` | State map's assumed cost of one write watch call, counted in pages of range (default 3300) |  |
| `SSBU_RB_SM_CMP` | Compares all hot pages with the copy instead of asking the write watch; 0 asks the write watch |  |
| `SSBU_RB_SM_COLD` | Unchanged saves in a row after which a compared hot page is made read-only again (default 30) |  |
| `SSBU_RB_SM_COLD_NEAR` | Unchanged saves after which pages opened only as neighbours go read-only again; 0 turns it off |  |
| `SSBU_RB_SM_COOL` | With SM_CMP off, unwritten saves in a row before a hot page is made read-only again (default 30, 0 never) |  |
| `SSBU_RB_SM_COOL_CHECK` | Every n saves, compares pages made read-only again with the copy to find missed writes (test) | 0 |
| `SSBU_RB_SM_COOL_GPU` | Lets the GPU's own hot pages become read-only again too; 0 turns it off |  |
| `SSBU_RB_SM_GAP` | Hot page runs closer than this many pages are asked about in one call during a save |  |
| `SSBU_RB_SM_GROUP` | Pages made writable by one write fault, a power of two up to 512 |  |
| `SSBU_RB_SM_HASH` | With 1, compares steady pages by a hash, only where SSBU_RB_PHASH is not in use | off |
| `SSBU_RB_SM_IDLE` | Unchanged saves in a row after which a steady page is asked about again (default 600) |  |
| `SSBU_RB_SM_PAR` | A save asks the write watch about page runs on the copy threads; 0 asks one after another | on |
| `SSBU_RB_SM_PRE` | Logic frames after match set-up at which the state map is turned on (default 60); 0 at the first save |  |
| `SSBU_RB_SM_QGAP` | Hot page runs closer than this many pages are asked about in one call during a load (default 256) |  |
| `SSBU_RB_SM_SCOST` | State map's assumed cost of asking about one steady page, counted in pages of range (default 130) |  |
| `SSBU_RB_SM_SPLIT` | Counts the cost of steady pages when merging page runs in a save; 0 ignores it |  |
| `SSBU_RB_SM_STEADY` | Saves in a row a page must be written to be compared directly instead of asked about (default 2) |  |
| `SSBU_RB_SM_WAIT` | With 1, turns the state map on early, during the wait for other players before a fight | off |
| `SSBU_RB_SPEC` | Delayed spectating of rollback matches in a Battle Arena; 0 turns it off | on |
| `SSBU_RB_SPEC_HOLD` | Frames a spectator buffers before playing (default 60) |  |
| `SSBU_RB_SPEC_LOSS` | Percentage of spectator stream messages to drop (test) |  |
| `SSBU_RB_SPLIT_LOG` | Records each fighter's state and inputs every frame to explain desyncs; 0 turns it off | on |
| `SSBU_RB_STACK_KEEP` | Reuses one buffer per state slot for thread records and stacks; 0 allocates each separately | on |
| `SSBU_RB_STAMPS` | How write stamps are read: 1 per run (default), 2 one span, 3 on copy threads, 0 alternates 1 and 3 | 1 |
| `SSBU_RB_STDBENCH` | Runs the standard rollback bench: warm-up, measured and number of stages (test) |  |
| `SSBU_RB_STDBENCH_TICKS` | File name prefix for writing every tick of each rollback bench segment |  |
| `SSBU_RB_STDBENCH_TRACE` | Traces this many rollback ticks of each bench segment event by event |  |
| `SSBU_RB_STEP_END` | With 1, lets the online step end its session after the fight as the game does | off |
| `SSBU_RB_STEP_RUN` | With 1, runs the game's online step all through a rollback fight | off |
| `SSBU_RB_STRICT` | With 1, refuses a load when a thread waits on something else or a file open at the save was closed | off |
| `SSBU_RB_SUDDEN_DEATH` | Plays a tie's sudden death under rollback; 0 ends the match at time up | on |
| `SSBU_RB_TAG_FIXED` | Looks for the second copy of the name tag list at its known place first; 0 always searches |  |
| `SSBU_RB_TAG_WATCHDOG` | With 1, keeps the freeze watchdog running during the name tag list search |  |
| `SSBU_RB_TAPE` | Records inputs so that replayed frames get the same ones; 0 uses live input in replays | on |
| `SSBU_RB_TEST_DROP` | Drops every saved state before the first rollback from this logic frame on (test) |  |
| `SSBU_RB_TEST_FPMODE` | From this logic frame on, game threads return from system calls with an odd float mode, given in hex (test) |  |
| `SSBU_RB_TEST_FRAME_COST_US` | Spins this many microseconds in every net fight frame to mimic a slow PC |  |
| `SSBU_RB_TEST_HAZARDS` | Test outside Online mode: 0 or 1 sets this game's own stage hazards setting, to force a mismatch |  |
| `SSBU_RB_TEST_IGNORE` | Leaves wrong guesses uncorrected from a given logic frame on, optionally a count, to force a desync (test) |  |
| `SSBU_RB_TEST_LATE_MS` | Delays this game's online match set-up by this many milliseconds (test) |  |
| `SSBU_RB_TEST_LEAVE` | With 1, this game leaves its online matches to the game's own netcode (test) |  |
| `SSBU_RB_TEST_NONAME_DEFAULT` | With 1, uses default controls for players without a name tag during the match (test) | off |
| `SSBU_RB_TEST_OLD_PEERS` | Number of fake addresses from earlier matches added at each online set-up, up to 6 (test) |  |
| `SSBU_RB_TEST_OWN` | On player 1's game, flips a random generator bit from this logic frame until the first resync (test) |  |
| `SSBU_RB_TEST_PRE_STALL` | Stalls the game this many seconds before a fight; add quiet to send nothing meanwhile (test) |  |
| `SSBU_RB_TEST_REFUSE` | Refuses a number of rollbacks from a logic frame on, given as frame,count (test) |  |
| `SSBU_RB_TEST_SETUP_DELAY_MS` | Delays this game's match set-up while it keeps reporting it is there, in milliseconds (test) |  |
| `SSBU_RB_TEST_SPLIT` | Forces a desync on player 1's game from a logic frame for some frames, given as frame,frames (test) |  |
| `SSBU_RB_TEST_SPLIT_KEEP` | With 1, the forced test desync also applies during resyncs, so it cannot be repaired |  |
| `SSBU_RB_TEST_TIME` | Sets the host's match time limit to this many seconds (test) |  |
| `SSBU_RB_TREE` | With 1, times the game's task tree during fights by node class | off |
| `SSBU_RB_TS` | With frames, the time sync skips whole display refreshes instead of stretching them |  |
| `SSBU_RB_UNDO_BLOCKS` | Undo records keep only the changed blocks of a page; 0 keeps whole pages | on |
| `SSBU_RB_UNDO_NT` | A save writes undo records with non-temporal stores; 0 turns it off | on |
| `SSBU_RB_UNDO_ONCE` | A load restores each page once across several states: 0 off, 1 on (default), 2 alternates for tests |  |
| `SSBU_RB_UNDO_POOL` | Undo records share a pool of memory blocks; 0 gives each record its own buffer | on |
| `SSBU_RB_UPNP` | With 1, asks the router to open the netplay UDP port through UPnP |  |
| `SSBU_RB_VERIFY` | Replay check: save at a fight frame, run some frames, then reload and compare: frame, count, rounds |  |
| `SSBU_RB_VI_REACQ` | After a catch-up, takes the shown display buffer back so the next frame waits for the display; 0 off | 1 |
| `SSBU_RB_WAITEND` | Allows a rollback from the frame-end wait as well as the safe point; 0 turns it off |  |
| `SSBU_RB_WAITEND_MAXD` | Deepest catch-up that may start from the frame-end wait, in frames (default 0, no limit) |  |
| `SSBU_RB_WAITRB` | Also rolls back while the game waits for a display buffer: 1 in net mode, 2 in loop mode too |  |
| `SSBU_RB_WAITRB_US` | Least microseconds between rollback attempts while waiting for a display buffer (default 250) |  |
| `SSBU_RB_WAIT_NOTE` | Shows a waiting notice when a fight frame waits 1 s for another player's pads; 0 turns it off | on |
| `SSBU_RB_WALK_EARLY` | Gives the copy threads work while the page list is still being built; 0 waits for the whole list | on |
| `SSBU_READY_CHUNK` | Number of Metal pipelines per pipeline archive (default 512) |  |
| `SSBU_READY_MOST` | Makes at most this many Metal pipelines during shader warm-up, then ends (test) |  |
| `SSBU_READY_OPEN` | Most Metal pipeline archives handled at once, as a single digit; 1 does one after another |  |
| `SSBU_READY_SKIP` | Skips this many of the Metal pipelines still to be made |  |
| `SSBU_REDIRECT_PROBE` | When set, logs extra match set-up data to trace fighter redirects |  |
| `SSBU_REGION_TEST_PINGS` | Fake lobby region pings for tests, like eu=30,na-east=-1; nothing is sent |  |
| `SSBU_REG_FACTORY` | Lets a new fighter's own library factory make its agents; 0 turns it off | on |
| `SSBU_REG_FRAME` | Calls a new fighter's per-frame function once each fight frame; 0 turns it off |  |
| `SSBU_REG_OWNPATH` | Gives a new fighter its own data path when the data has it; 0 turns it off | on |
| `SSBU_REG_OWNSCRIPTS` | Registers a new fighter's scripts found only in its own source under their own names; 0 turns it off | on |
| `SSBU_REG_PORTRAIT` | Gives a new roster row the fighter's own portrait when the data has it; 0 turns it off | on |
| `SSBU_REG_SLOT0` | Uses a one-costume mod's own files for every colour instead of the donor's colours; 0 turns it off | on |
| `SSBU_RESULTS_LOBBY` | Lobby that online matches played are reported to: host:port, off, or auto (default, the official one) |  |
| `SSBU_ROLLBACK_RING` | Keeps guest memory of the last frames: 1 for 8 frames, or 2 to 64; ignored when SSBU_RB is on |  |
| `SSBU_ROM_AES` | 0 reads the game files as if the processor had no AES instructions, for testing |  |
| `SSBU_SCALE_SKIP` | Testing: render target sizes kept at 1x whatever the render scale, e.g. square,960x540 |  |
| `SSBU_SEQ` | Plays player 1's input from a scripted list of steps instead of reading the pad |  |
| `SSBU_SEQ2` | With SSBU_SEQ: player 2's input from its own list of steps, and player 2 is connected |  |
| `SSBU_SEQ_KEYBOARD` | With SSBU_SEQ: a non-zero number keeps the keyboard playing |  |
| `SSBU_SEQ_LOG` | With SSBU_SEQ: logs the last frame's draw calls every this many input polls |  |
| `SSBU_SHADER_BACKGROUND` | 0 turns off background shader preparation for the select screens and keeps every pipeline in memory | on |
| `SSBU_SHADER_CACHE` | Folder the shader and pipeline caches are kept in |  |
| `SSBU_SHADER_IFS` | 0 translates every branching shader as a dispatch loop instead of plain ifs, to compare |  |
| `SSBU_SHADER_KEEP` | Direct3D 11: loaded programs kept before unused ones are released; default 2500, 0 keeps all |  |
| `SSBU_SHADER_KEEP_PREWARM` | Direct3D 11: 1 counts prewarmed programs no draw has used yet toward SSBU_SHADER_KEEP |  |
| `SSBU_SHADER_MATCH_PERHAPS` | Vulkan: extra seconds a match waits for shaders it may only perhaps need; default 8, 0 does not wait |  |
| `SSBU_SHADER_MATCH_WAIT` | Longest a match waits before loading for its shaders, in seconds; default 30, 0 does not wait |  |
| `SSBU_SHADER_NOTES` | Metal: 1 writes each source instruction beside the translated shader line | off |
| `SSBU_SHADER_PREWARM` | Prepares known shaders ahead of use on Direct3D 11 and Metal; 0 turns it off |  |
| `SSBU_SHADER_PREWARM_COMMON` | Direct3D 11: 0 stops the prewarm making the programs any fight draws before the rest of the list |  |
| `SSBU_SHADER_PREWARM_LIST` | Direct3D 11: most programs the shipped prewarm list may bring the queue to; 0 leaves the list out |  |
| `SSBU_SHADER_PREWARM_MB` | Memory limit in MB for shader prewarming on Direct3D 11 and Vulkan; 0 removes the limit |  |
| `SSBU_SHADER_PREWARM_THREADS` | Direct3D 11: shader prewarm threads that keep working during a fight; default 1, 0 pauses them |  |
| `SSBU_SHADER_PREWARM_UNPLAYED` | Direct3D 11: which never-played programs are prewarmed: 0 none, vs vertex only, all every one |  |
| `SSBU_SHADER_PREWARM_WAIT` | Longest wait in seconds for the shader prewarm before the game goes on; 0 does not wait |  |
| `SSBU_SHADER_SETTLE` | Direct3D 11: longest the game settles its shaders before it is ready, in seconds; 0 turns it off |  |
| `SSBU_SHADER_SHARE` | Vulkan: 0 stops the launcher's and the game's shader preparations coordinating with each other | on |
| `SSBU_SHADER_WARM` | Direct3D 11 driver warm pass: 0 off, 1 on for any card, 2 also draws the prewarm programs at start |  |
| `SSBU_SHADER_WARM_ALL` | Direct3D 11: 1 makes the warm pass redraw everything, ignoring what it already did |  |
| `SSBU_SKYLINE_LOG` | 0 quiets the log line for each call a mod plugin makes |  |
| `SSBU_SKYLINE_PROBE` | Any value makes this start a plugin probe: no window or sound, exits once the plugins have loaded |  |
| `SSBU_SKYLINE_PROBE_EARLY` | 1 ends the plugin probe's wait 1 s after the plugins have finished their mods-mounted work |  |
| `SSBU_SKYLINE_PROBE_WAIT_MS` | Longest the plugin probe waits before exiting, in milliseconds; default 60000 |  |
| `SSBU_SLEEP` | ms rounds the guest's sleeps up to whole milliseconds, as before |  |
| `SSBU_STENCIL_SWAP` | Debugging: 0 or 1 overrides whether the front and back stencil faces are swapped |  |
| `SSBU_SWITCH2` | Switch 2 controllers over Bluetooth: 0 off, 1 on, 2 also logs each advertising device |  |
| `SSBU_SWKBD` | How the game's text keyboard is answered: text: followed by the text, or dialog for a dialog box |  |
| `SSBU_TEST_ASPECT_CYCLE` | Test: asks for 16:9, 21:9 and 32:9 in turn every this many seconds |  |
| `SSBU_TEST_MOD_PLAY` | Test: game or maybe reports this copy's mods to online play as if they differed |  |
| `SSBU_TEST_MONITOR_RATE_MS` | Test: adds this many milliseconds of delay to reading the monitor's refresh rate |  |
| `SSBU_TEST_QUIT_AT_END` | Test: the game quits by itself this many milliseconds after a match's fight is over |  |
| `SSBU_TEST_SLOW_FILES` | Test: each write of the performance session file takes this many milliseconds longer |  |
| `SSBU_TEST_VIEW_CYCLE` | Test: switches to the next view every this many fight frames |  |
| `SSBU_TEXTURES` | Test: keeps at most this many textures, 1 to 4095; default 4096 |  |
| `SSBU_TEXTURE_BUDGET` | Texture memory in MB above which unused textures are released sooner |  |
| `SSBU_TEXTURE_KEEP` | Frames an unused texture is kept before release; default 3600, 0 never releases |  |
| `SSBU_TEX_SCAN` | Vulkan: 0 decodes large compressed textures fully to look for clear texels to mend, as before | on |
| `SSBU_THREAD_LIMIT` | Test: size of the kernel's guest thread table instead of 4000 |  |
| `SSBU_THREAD_RECYCLING` | 1 reuses the slots and handles of exited guest threads, as the console does |  |
| `SSBU_THREAD_TEST` | Test: makes and ends this many idle guest threads when the game starts its first thread |  |
| `SSBU_THREAD_TEST_EVERY` | Test: ms[,count[,delay s]] makes a short-lived guest thread every ms milliseconds |  |
| `SSBU_UPPER_HALVES` | Windows: 1 lets the C library's copies and fills use 32-byte registers again |  |
| `SSBU_VI_DEQUEUE_WAIT_MS` | Longest wait for a free window buffer in milliseconds; default 2, at most 20, 0 does not wait |  |
| `SSBU_VI_ORDER` | 0 hands the game the lowest free window buffer instead of taking them in turn |  |
| `SSBU_VI_READY` | Shows a queued picture only once the game has drawn it; 0 turns it off, 2 is a test mode |  |
| `SSBU_VI_READY_POLL_MS` | Longest wait in milliseconds for a queued picture to be drawn; default 12 |  |
| `SSBU_VK_AMD_DEPTH_SELF` | Vulkan: 0 brings back the workaround for AMD cards reading the depth buffer being drawn to |  |
| `SSBU_VK_ASK` | Vulkan: 0 stops asking the driver at draw time for prepared pipelines and programs not yet loaded |  |
| `SSBU_VK_AUTO_SKIP` | Vulkan: 0 neither reads nor writes the list of pipelines skipped after driver crashes |  |
| `SSBU_VK_AUTO_VENDOR` | Test: hex card vendor id that the auto renderer choice treats as AMD |  |
| `SSBU_VK_BLOCK_IDLE` | Vulkan: seconds an upload memory block stays unused before release; default 5, 0 never releases |  |
| `SSBU_VK_CACHE_DROP` | Vulkan: pipeline cache memory freed for a match: 0 never, 1 reload after each, 2 reload only if new |  |
| `SSBU_VK_CACHE_QUIT` | Vulkan: 0 saves the pipeline cache at close without waiting for work under way, as before |  |
| `SSBU_VK_CLEAN_IDLE` | Vulkan: 0 turns off the memory clean-up after loading and after a match | on |
| `SSBU_VK_CLEAN_NET` | Vulkan: any value also does the memory clean-up before a networked match |  |
| `SSBU_VK_COMPUTED` | Vulkan: 0 does not read the second, computed list of pipelines |  |
| `SSBU_VK_COMPUTED_S` | Vulkan: seconds allowed for the computed pipeline list; default at least 90 |  |
| `SSBU_VK_DRAWN_CLEARS` | Vulkan testing: a non-zero number draws every colour clear as a rectangle |  |
| `SSBU_VK_DROP_UNSAVED` | Vulkan: 1 frees the pipeline cache before a fight even if its file does not have all of it |  |
| `SSBU_VK_FAULT` | Vulkan: 0 turns off the driver's device fault details for lost device reports |  |
| `SSBU_VK_GAME_MUTEX` | Vulkan: 0 stops the game marking itself as running for the background shader preparation |  |
| `SSBU_VK_GLSLANG_STAGES` | Vulkan debugging: bit mask of stages glslang translates: 1 vertex, 2 pixel, 4 compute |  |
| `SSBU_VK_GPU_TIME` | Vulkan: logs GPU timings of frames that take over this many milliseconds; 0 is off |  |
| `SSBU_VK_INFOS` | Vulkan: 0 ignores the stored shader program descriptions and translates each program first |  |
| `SSBU_VK_INFO_CHECK` | Vulkan: 1 compares stored program descriptions with fresh translations instead of using them |  |
| `SSBU_VK_LOAD_ALL` | Vulkan: 0 turns off loading every shader and pipeline ahead of play |  |
| `SSBU_VK_LOAD_ROOM_MB` | Vulkan test: free memory in MB that must remain while shaders are loaded |  |
| `SSBU_VK_LOST_KEEPS` | Vulkan, Windows: after a lost device, 0 uses Direct3D 11 next start, 2 treats the card as Intel |  |
| `SSBU_VK_MAKE_LOG` | Vulkan: how many pipelines and programs made in play are logged; default 300, 0 logs none |  |
| `SSBU_VK_MEMO` | Vulkan: reuses lookups for repeated draws; 0 turns it off, check compares it with a full lookup |  |
| `SSBU_VK_MOD_DROP` | Vulkan: 0 keeps shader modules in memory once made instead of remaking them from file |  |
| `SSBU_VK_NET_PARK` | Vulkan: 0 stops warm threads only when a networked match loads, not as its set-up begins | on |
| `SSBU_VK_NO_CROP` | Vulkan test: a non-zero number stops cropping render targets read through a smaller header |  |
| `SSBU_VK_NO_D24` | Vulkan test: 1 uses 32-bit float depth, as on a card without 24-bit depth | off |
| `SSBU_VK_PASS_CLEAN` | Vulkan preparation: 1 makes the shader pass forget its notes of earlier crashes and hangs |  |
| `SSBU_VK_PASS_DIED` | Vulkan preparation: 1 tells the shader pass that its previous run crashed or stopped |  |
| `SSBU_VK_PASS_ECHO` | Vulkan test: 1 prints the preparation's progress to the log | off |
| `SSBU_VK_PASS_FIRST` | Vulkan: whether the game runs shader preparation before loading: 0 never, 1 in test runs too |  |
| `SSBU_VK_PREP_VENV` | Vulkan: 0 runs shader preparation without the installer's virtual environment or chosen Python |  |
| `SSBU_VK_PRESENT_TEST_MS` | Vulkan test: adds this many milliseconds of wait to each present, at most 200 |  |
| `SSBU_VK_REST_OUTSIDE` | Vulkan: 1 leaves pipelines no match needs to the windowless pass, 0 does not; unset depends on card |  |
| `SSBU_VK_SAVE_APART` | Vulkan: 0 saves the pipeline cache while pipelines are still being made | on |
| `SSBU_VK_SAVE_MATCH` | Vulkan: 0 allows saving the pipeline cache between a match's set-up and its fight | on |
| `SSBU_VK_SAVE_SAME` | Vulkan: 1 writes the pipeline cache after a match even if nothing in it is new |  |
| `SSBU_VK_SELFTEST` | Any value turns off the loading animation window |  |
| `SSBU_VK_SKIP_PIPE` | Vulkan: comma-separated pipeline sums that are never given to the driver |  |
| `SSBU_VK_SLABS` | Vulkan: 0 puts small constant buffers in the upload arena instead of fixed slots | on |
| `SSBU_VK_SPARE` | Vulkan: 0 stops keeping an empty block of graphics memory ready during a match | on |
| `SSBU_VK_SPIRV` | Vulkan shader translator when the build has both: glslang (default) or vkd3d |  |
| `SSBU_VK_STACK_LANDING` | Vulkan: spare memory past pipeline threads' stacks: 0 none, 1 one page, 2 large area (default) |  |
| `SSBU_VK_STACK_LANDING_FILL` | Vulkan: byte filling that spare memory: ones (default), zero, or a hex byte |  |
| `SSBU_VK_STACK_LANDING_MB` | Vulkan: size in MB of that spare memory; default 16, 1 to 256 |  |
| `SSBU_VK_START_AGAIN` | Vulkan: 0 stops the game restarting itself after it has prepared shaders |  |
| `SSBU_VK_STILL` | Vulkan: keeps unchanged vertex data on the card; 0 turns it off, 2 also verifies every use | 1 |
| `SSBU_VK_SYSMEM` | Vulkan upload memory: 1 system memory, 0 the card's; default is system memory on AMD only |  |
| `SSBU_VK_TEARFREE` | Vulkan: 0 never uses FIFO to stop tearing, 2 uses it at any monitor rate; default is automatic |  |
| `SSBU_VK_TEST_CRASH` | Vulkan test: ends the process at the pipeline with this record sum, like a driver crash |  |
| `SSBU_VK_TEST_HANG` | Vulkan test: hangs at the pipeline with this record sum, or at all of them |  |
| `SSBU_VK_TEST_LOST` | Vulkan test: treats every submit from this frame on as a lost device |  |
| `SSBU_VK_TEST_OUR_CACHE` | Vulkan test: 1 behaves as on a card from neither AMD nor NVIDIA regarding our pipeline cache | off |
| `SSBU_VK_TEST_SLOW_READ` | Vulkan test: pauses this many milliseconds after each 4 MB read of the pipeline cache |  |
| `SSBU_VK_TEST_SLOW_SAVE` | Vulkan test: pauses this many milliseconds after each 4 MB written of the pipeline cache |  |
| `SSBU_VK_TEST_STILL_MS` | Vulkan test: milliseconds without progress before shader loading is reported stuck and passed by |  |
| `SSBU_VK_TMP_CLEAN` | Vulkan: 0 keeps half-written pipeline cache files instead of removing old ones at start |  |
| `SSBU_VK_VERTEX_INPUT` | Vulkan: 1 lets the card fetch vertices and 0 has the shaders do it, over the automatic choice |  |
| `SSBU_VK_VERTEX_INPUT_LACKS` | Vulkan test: a format number treated as one the card cannot fetch vertices in |  |
| `SSBU_VK_WAIT` | Vulkan: a non-zero number makes draws wait for shaders and pipelines instead of being skipped |  |
| `SSBU_VK_WARM` | Vulkan: 0 makes nothing from the warm list at start; the list is still kept up to date |  |
| `SSBU_VK_WARM_BG` | Vulkan: number of threads making pipelines behind the menus |  |
| `SSBU_VK_WARM_FIRST` | Vulkan preparation: a value other than 0 marks the first step, making the menu and fight pipelines first |  |
| `SSBU_VK_WARM_FIRST_S` | Vulkan preparation: earliest seconds after which the first step reports ready to play |  |
| `SSBU_VK_WARM_FOR_GAME` | Vulkan preparation: 1 lets the pass run while the game that is waiting for it runs | off |
| `SSBU_VK_WARM_GROUPS` | Vulkan: 0 ignores the warm list's groups, so the first frame waits for every listed pipeline |  |
| `SSBU_VK_WARM_KEEP` | Vulkan: pipelines kept in memory, default 6000; all keeps every one |  |
| `SSBU_VK_WARM_MARKER` | Vulkan: 1 keeps the warm start's crash marker until its last thread ends | off |
| `SSBU_VK_WARM_PICK` | Vulkan: number of warm threads during the select screens; 0 uses the menus' number |  |
| `SSBU_VK_WARM_THREADS` | Vulkan: number of warm threads when the game is waiting for them, at most 32 |  |
| `SSBU_VK_WINDOW` | Vulkan: 1 takes CPU-written memory from the first type the driver lists, even a small window | off |
| `SSBU_VK_ZELDA_ARC` | Vulkan: Zelda's down smash arc: 1 draws it on every card, 0 on none; default skips it on RTX 50 |  |
| `SSBU_VULKAN_LOADER` | Path of another Vulkan loader library to load |  |
| `SSBU_WAIT_POPUP_ALPHA` | Opacity of the waiting popup's background, 0 to 255; default 165 |  |
| `SSBU_WAIT_POPUP_MS` | Milliseconds of network wait before the waiting popup shows; default 100, 0 at once | 100 |
| `SSBU_WAIT_POPUP_OFF` | Any value turns off the waiting popup |  |
| `SSBU_WARM_DRIVER` | Replaces the driver identity that decides when the Direct3D 11 warm pass draws everything again |  |
| `SSBU_WARM_GAME_DEVICE` | Direct3D 11: 0 makes the warm pass's devices with the old flags, unlike the game's |  |
| `SSBU_WARM_REST` | Metal: warm threads pause in fights: 0 never, 1 only in rollback fights, 2 in every fight (default) | 2 |
| `SSBU_WARM_STRICT` | 0 runs the Vulkan shader preparation whatever renderer is chosen, as before |  |
| `SSBU_WARM_THREADS` | Thread count for the Direct3D 11 warm pass (1 to 6) and Metal's background warm-up |  |
| `SSBU_WARM_USED` | Metal: file that the shipped shader records the game has drawn with are written to |  |
| `SSBU_WATCHDOG` | 0 turns off the freeze watchdog and its reports |  |
| `SSBU_WATCHDOG_QUIT` | 0 keeps the freeze watchdog on while the game closes |  |
| `SSBU_WATCH_COLD` | Skips write checks on memory unchanged since last time: 0 always checks, 2 checks and counts misses | 1 |
| `SSBU_WAV` | File the first 30 seconds of the game's sound are written to as WAV |  |
| `SSBU_WEB` | URL that every offline web page of a plugin answers with at once, for tests |  |
| `SSBU_WRITE_WATCH` | Linux: protect tracks memory writes by page protection instead of the kernel's tracking |  |
| `SSBU_ZSTD_CHECK` | Test: 1 runs both the game's and the native zstd decoder and compares their results |  |
| `SSBU_ZSTD_NATIVE` | 1 runs the game's zstd block decoder as native code; off by default |  |
