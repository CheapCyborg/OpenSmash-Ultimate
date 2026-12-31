# One client, one engine: Ranked as a mode of OpenSmash

Research record and proposal, 2026-12-30. Status: under review. Decisions taken from it are in
[`docs/adr/`](../adr/); where the project stands today is in [`docs/STATUS.md`](../STATUS.md).

**Objective.** Find out whether SSBU Arena's ranked play can become a mode of OpenSmash, so that a player installs,
updates and starts one program, and what the shortest responsible path to a local demonstration is.

**What was looked at.** OpenSmash-Ultimate at upstream `main` `7ddc7d11` plus the two commits of `feat/ranked-poc`;
SSBU Arena at upstream `main` `18b38e2`; the last public copy of the lobby server, in this repository's history at
`25b2e991^`. Everything was read; **no game, build or test was run for this record**, and no server was contacted.
Times and sizes are the documents' own claims.

---

## 1. Summary

- **Recommendation:** Ranked becomes a mode of OpenSmash's own engine, judged by a referee service of our own. The
  hand-off to SSBU Arena is retired. The two engines are not merged, and Arena is not kept as a hidden second engine.
- **Why it is feasible:** Arena's ranked is small. It is one game on a fixed rule and six stages, found through the
  game's own Quickplay, with the game's own rematch screen. The proof of concept on this branch already enforces
  that rule on OpenSmash's engine and gets the same rule hash as Arena, `ed6b277e`.
- **The biggest unknown:** no ranked match has been played on OpenSmash's engine yet, and its rollback has not been
  measured against Arena's on one PC.
- **The main dependency, removed:** Arena's referee and both projects' live lobbies are closed source. The lobby
  server that was public until 2026-11-18 is GPL-3.0, standard-library Python, and enough to start from.
- **Ladder:** our own, for development and testing, because we cannot write to the official one. It sits behind a
  boundary that lets the official servers take its place later ([ADR 0004](../adr/0004-own-ranked-ladder-behind-a-replaceable-boundary.md), section 7.3).
- **Order of work:** demonstrate first, with new files and a small diff; restructure after. Upstream landed 1,146
  commits in the 12 days to 2026-12-30, 1,018 of them by one author, and every file we move stops merging from it.
- **Next milestone:** one full ranked match between two copies on one PC, with a verdict, and its numbers beside
  Arena's.

---

## 2. What exists today

### 2.1 The two projects

| | OpenSmash-Ultimate | SSBU Arena |
|---|---|---|
| Engine | Kernel-level replacement of the console (`runtime/`, about 107,000 lines of C) | Replacement of the console's SDK (`runtime/`, about 88,000 lines); no shared binary interface with OpenSmash's |
| Rollback | `runtime/hle_rb_*.c`, protocol 18; Windows, Linux, macOS | Its own; Windows, Linux and macOS play together since 0.2.95 |
| Game update | 13.0.5 | 13.0.5 only (older ones behind `SSBU_ARENA_OLD_GAMES=1`) |
| Launcher | `OpenSmash.Avalonia`: about 32,000 lines, painted by its own code, shipped as `OpenSmash.exe` on three systems | WPF on .NET Framework 4.8 |
| Ranked | Starts SSBU Arena through a hand-off ([`docs/reference/ssbu-arena.md`](../reference/ssbu-arena.md)); shows Arena's rank, board and replays | Rule lock, Quickplay queue, result report; the referee is closed |
| Server | Private since 2026-11-18 (`25b2e991`) | Private |
| Accounts | One Supabase project, shared by both | The same |

```mermaid
flowchart LR
  L[OpenSmash.exe, the launcher] -->|starts| G1[ssbu.exe, OpenSmash's engine]
  L -->|hand-off, ticket on stdin| A[SSBU-Arena.exe] --> G2[ssbu_native.exe, Arena's engine]
  G1 --> OL[OpenSmash's lobby, private]
  G2 --> AL[Arena's lobby and referee, private]
  L --> SB[(Accounts and the ranked ladder)]
  AL --> SB
```

### 2.2 Why ranked is on Arena's engine today

[PR #696](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/pull/696) added a competitive profile to
OpenSmash's engine. [PR #700](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/pull/700) reverted it the same
day (2026-12-02), giving this reason: official ranked runs on Arena's engine "so OpenSmash and Arena players meet in
one ranked instead of two split ladders". It names no technical fault. The profile was never in a release.

### 2.3 What this branch adds (`feat/ranked-poc`)

Two commits on `main` `7ddc7d11`, off unless `SSBU_COMPETITIVE=1`:

- [`runtime/competitive_rule.h`](../../engine/game/competitive/competitive_rule.h), [`runtime/hle_competitive.c`](../../engine/game/competitive/hle_competitive.c):
  Arena's official rule on every networked match (stock, 3 stocks, 7:00, no items, no Final Smash meter, no hazards);
  one of Arena's six stages; no mod and no plugin loaded; a hash of the rule really played, in Arena's layout.
- [`runtime/hle_rb_net.c`](../../engine/rollback/hle_rb_net.c): the rollback hello carries a profile hash in bytes 40-43. It
  covers the enforced values, the build and the game data; a ranked game plays only a peer that sends the same value.
- [`runtime/net_ranked.c`](../../engine/game/competitive/net_ranked.c): each finished Quickplay match is reported to a referee on this
  PC, and its verdict is shown. Any address that is not this PC is refused, and no account ticket is sent.
- [`tools/dev/ranked_referee.py`](../../tools/dev/ranked_referee.py): a stand-in referee with an Elo ladder.
  [`tools/dev/ranked_pair.py`](../../tools/dev/ranked_pair.py): two games, a local lobby and the referee on one PC.

Tested, by the commits' own account: the unit tests named there and a compile check on Windows. **Not tested: a match
in the game.** `ranked_pair.py` has not run one.

---

## 3. Alternatives

Scores are 1 to 5. Independence from upstream, the player's experience and upkeep by one person weigh 3; reuse of
existing code and migration risk weigh 2, because the fork is free to break compatibility.

| Option | Independence | Experience | Upkeep | Reuse | Risk | Total of 65 |
|---|---|---|---|---|---|---|
| **B. One engine, a Ranked module, our own referee** | 5 | 5 | 4 | 4 | 3 | **56** |
| D. Two engines behind one launcher (upstream today) | 1 | 3 | 2 | 5 | 4 | 36 |
| F. Arena's engine as the only engine | 1 | 2 | 3 | 2 | 2 | 26 |

- **D** needs Arena's releases and its closed referee. It also keeps a second build of about 4 GB, a second rollback
  and a second set of settings.
- **F** loses mods, HDR, new fighters and rooms.
- **Copying Arena's engine code into OpenSmash's** is not possible: the two share no interface. It works only for
  parts that do not depend on the engine, such as the rule and the replay recorder, and B takes those.
- **B's costs:** we own a referee and a ladder; Arena's players do not come with us; the netcode has to prove itself.
- **We would go back to D** if the rule lock causes desyncs that cannot be fixed, or if OpenSmash's rollback is clearly
  worse than Arena's on the same PC and connection.

Decision record: [ADR 0003](../adr/0003-ranked-on-opensmash-engine.md).

---

## 4. Target architecture

```mermaid
flowchart TB
  subgraph Client repository
    UI[Launcher, upstream's] --> RS[Core: RankedSession, new]
    UI --> GL[Core: the launch steps, moved out of the launcher]
    RS --> GL --> RT[ssbu.exe]
    RT --- CP[hle_competitive.c and net_ranked.c, new files]
  end
  subgraph Server repository
    LB[Lobby and relay] --- RF[Referee, new]
    RF --> DB[(Ladder)]
    AC[Accounts and tickets]
  end
  RT <-->|relay, result, verdict| LB
  RS -->|rank and history| RF
  UI --> AC
```

| Responsibility | Owner | Who has the last word |
|---|---|---|
| Rule, stage and integrity lock | The game (`hle_competitive.c`) | The game, checked by the other game and by the referee |
| Queue and pairing | The game's Quickplay, in a pool of ranked games only | The lobby |
| Match record, verdict, rating | The referee, inside the lobby | The server alone |
| Checks before the start, the result after, the rank card | `RankedSession` in `OpenSmash.Core` | The server; the launcher shows a copy |
| Settings, mods, presets | Launcher and Core, as today | The player's PC |

Design choices:

- **The queue stays in the game** for now ([ADR 0006](../adr/0006-ranked-queue-in-the-game.md)). It reuses Quickplay and
  the rollback handshake, and the launcher then needs to know only three things: starting, playing, and the result.
- **Ranked has its own pool.** HDR already separates its players with lobby codes
  ([`tools/hdr_queue.py`](../../tools/hdr_queue.py)); Ranked does the same, so a ranked game never meets a casual one.
- **Two repositories.** The tests already look for a checkout of the lobby server beside this one, at
  `../opensmash-server` or `OPENSMASH_SERVER_DIR` ([`tests/netproto.py`](../../tests/netproto.py)). Arena's
  repository becomes a reference, not a dependency.
- **New code in new files.** `runtime/hle_rb_core.c` is 7,800 lines and changes upstream every day; the proof of
  concept touches it in about ten places and should stay near that.

---

## 5. The life of a ranked session

```mermaid
stateDiagram-v2
  [*] --> Checking: Play Ranked
  Checking --> Blocked: an update, mods or the account
  Checking --> Launching
  Launching --> Searching: the game is in the ranked pool
  Searching --> Handshake: paired, the match record opened
  Handshake --> Searching: the other game differs
  Handshake --> Fight
  Fight --> Reporting: the game is over, or a player left
  Reporting --> Verdict: the referee answers
  Verdict --> Searching: a rematch, or the next match
  Verdict --> [*]: quit, the launcher shows the result
```

The launcher owns Checking, Blocked and Launching. The game owns Searching to Verdict. The referee owns the match
record: open, one report in, then one of `recorded`, `forfeit`, `nocontest`, `void`.

| Case | The proof of concept today | Proposed |
|---|---|---|
| The other game has another build or no profile | This game closes (`comp_close` in `hle_rb_core.c`, `ExitProcess`) | Back to the search; nothing recorded |
| Only one report arrives | A lone "the other player left" wins after 20 s | The lobby decides from the traffic it relayed, never from one game's word |
| The same report twice | The first of each side counts | The same, keyed by match and side |
| The referee does not answer | The game gives up after 40 s; the match is unrated | The report is kept on disk and sent again at the next start |
| A desync | No contest | The same; repeated cases close the search to that player for a while |
| A client that is too old | Not handled | Refused as it joins; reject reason 8 exists (`runtime/net_relay.c:126`) |
| The queue is left | Nothing to undo | The same: no match record exists before pairing |

---

## 6. Parity with SSBU Arena

Arena has **no** best-of sets, stage striking, spectating, chat or player reports; none was found in its runtime,
fighter SDK or launcher. They are outside parity.

| Feature | On OpenSmash today | Plan | Phase |
|---|---|---|---|
| The rule, its hash, the six stages | In the proof of concept, not yet played | Keep | 1 |
| A ranked-only queue; the rule checked on entry | Missing | A lobby-code pool; the hash sent as the game joins | 2 |
| Result, verdict, forfeit | Proof of concept: this PC only, Windows only | A referee in the lobby, on every system | 2-3 |
| Rating, tiers, seasons, placement games | Arena's are closed | Our own; a rating for each fighter to begin with | 3 |
| Rank card, board, last matches | There (`OpenSmash.Core/RankedBoard.cs`), reading Arena's ladder | Read from the configured ladder | 2 |
| Rating and tier emblem in the game | Mastery panel only (`runtime/hle_mastery_panel.c`) | Port; Arena's hooks the same place | 3 |
| Replay recording | Missing; the viewer is there and reads Arena's files | Port the recorder (about 900 lines) and the model extractor | 3 |
| A Ranked entry in the game's menu | Missing | After the demonstration | 3 |
| Name tags, profile picture, stage backgrounds | Missing | Port | 6 |
| Public replay links, the benchmark | Missing | Later, or not at all | 6 |
| Battle Arena (Squad Strike), several game updates, the light archive | Taken out of Arena on 2026-12-29, or unused there | Dropped | - |

Removing the hand-off breaks the launcher's replay pages until the recorder and extractor are ported: the viewer
extracts its models with Arena's own script (`OpenSmash.Core/Arena/ReplayModels.cs`).

---

## 7. Servers

### 7.1 What can be reused

The tree at `25b2e991^` has `tools/ssbu_relay.py` (lobby, rooms, matchmaking, relay), `tools/ssbu_online_lobby.py`
(adds the game server and the HTTP endpoints) and `tools/nex/` (the game server, with matchmaking by rating and an Elo
ladder). It takes `--bind`, `--port` and `--state`.

Today's game should still join it: the newer ticket and client-level fields at the end of the join message are
ignored by that server, and no core message number has changed. Not compared in full: the direct-rooms path, which
Ranked does not use. **Not tried.**

### 7.2 What has to be written

1. **A referee inside the lobby.** It opens the match record at pairing, from both players' tickets; takes one report
   from each side; and decides forfeits from the traffic it relayed.
2. **A ladder** it writes to, and the two reads the launcher makes (own rank, the board).
3. **Two test accounts.** [`tools/dev/fake_accounts.py`](../../tools/dev/fake_accounts.py) fakes sign-in, profiles and
   lobby tickets for one fixed user and has no ranked calls.

Where the game is believed today, everywhere: the winner, the stocks, the rule hash and the integrity value are all
the game's own word. `hle_competitive.c` says so itself: the integrity value "proves nothing to a server". Two
players who agree to cheat defeat any scheme built on agreement; limits on how often one pair may play are the
defence, as Arena's launcher comments describe for its own ladder.

### 7.3 Our own ladder now, the official one later

We cannot write to the official ladder, so development and testing use our own. Moving to the official servers later
should be a change of configuration and a coordinated server release, not a rewrite. What keeps that true:

| Boundary | What stays fixed on our side | What changes on the day |
|---|---|---|
| Lobby address | The game reads it from `online_server.txt` / `SSBU_NET_RELAY` | The address |
| Accounts | The launcher reads the service from `config/account_service.json` or `OPENSMASH_SUPABASE_URL` | The address and key |
| The rule | The same hash as Arena's, `ed6b277e`, in Arena's layout (`competitive_rule.h`) | Nothing: their server compares against that value already |
| The result report | Carries at least what Arena's report carries: match, side, winner, how it ended, stocks, checksums, desyncs, fighters, stage, rule hash | The official lobby learns to read it |
| Rank and board | One reader, `RankedBoard.cs`, which already reads the official ladder's shape; our referee answers in that shape | The address |
| The referee's address | One setting; the game's ranked code never names a host | The address, and the loopback-only guard of the proof of concept goes |

What needs the official maintainers:

- **Their lobby has to accept ranked games on OpenSmash's engine.** OpenSmash and Arena speak different lobby
  protocols today (`SN` on port 39421, `SU` on port 39010), so this means a referee in *OpenSmash's* lobby that writes
  to the shared ladder, not Arena's lobby taking OpenSmash's games.
- **A shared ladder is not a shared queue.** The two engines cannot play each other, so players on OpenSmash's engine
  meet only each other, whichever ladder records it.
- **Unknown, because their server is private:** the rating formula, the ticket checks, the dispute and disconnect
  rules, and the live minimum client levels. Known gap in our report: Arena's also carries a preparation-check block
  that ours does not have.

### 7.4 Keeping development away from the official servers

`ranked_pair.py` binds to this PC, turns off STUN and UPnP, and sets `SSBU_RESULTS_LOBBY=off`. `net_ranked.c` refuses
a referee that is not on this PC. The accounts service has to be overridden too, or a signed-in launcher talks to the
official one.

---

## 8. Proof of concept

| Scope | What it adds | Real | Stood in for | Size |
|---|---|---|---|---|
| 1. Technical proof | `ranked_pair.py` passes: two copies, a local lobby and referee | Engine, rollback, rule lock, Quickplay, the reports | Bots as players; the stand-in referee | S |
| **2. Developer demonstration (recommended)** | The launcher's Ranked starts OpenSmash itself; two local accounts; the referee in the lobby; the rank card read from it; the result in the launcher | Everything in the client | Accounts; a ladder without seasons | M |
| 3. Extended prototype | Replay recording, the rating in the game, user data in its own folder | - | - | L |

Scope 2 is the smallest that shows a player the single experience. Scope 1 is its first gate. Scope 3 adds nothing
that convinces anyone further.

**The demonstration, about five minutes:**

1. One command starts the local lobby, referee and accounts.
2. Open the launcher: it finds the install and shows the profile.
3. Choose Ranked: the rank card shows 1500, from the local ladder.
4. Press Play: mods off, the checks pass, the game starts in the ranked pool.
5. A second copy joins the queue; the two are paired, play one game, and the verdict appears.
6. Quit: the launcher shows the new rating and the match in the history.
7. Recovery: start another match and close one copy; the other is given the win by forfeit.
8. Start Modded, to show that normal play is as it was.

---

## 9. Problems worth fixing

Only those with a consequence; none is a condition for the demonstration unless the last column says so.

| # | Problem | Where | When |
|---|---|---|---|
| D1 | A fork can update itself back to upstream: the repository's name is written into about 20 files | `OpenSmash.Core/Releases.cs`, `tools/install_opensmash.ps1:204`, `tools/runtime_fetch.py`, `tools/launcher_fetch.py` | Before any release of ours |
| D2 | A Windows update of the sources has no hash and is copied file by file, with no way back | `tools/install_opensmash.ps1:1335` | Phase 5 |
| D3 | Ranked's variables can reach a normal game: they are not in the list the launcher clears | `OpenSmash.Avalonia/Core/Commands.cs:99` | Phase 2 |
| D4 | The launch path is in the launcher's assembly, so it can be tested only through the window | 27 files in `OpenSmash.Avalonia/Core`; `MainWindow.Play.cs` | Phase 4 |
| D5 | The launcher's surface is one class of about 20,000 lines; a new page touches about 12 switches | `OpenSmash.Avalonia/Visuals/ClassicSurface*.cs` | Left alone: Ranked is added as a menu, not a page |
| D6 | The player's data is inside the folder an update replaces | [`docs/player/playing.md`](../player/playing.md); `SSBU_DATA_ROOT` is a start | Phase 5 |
| D7 | `ssbu-recomp/` cannot be deleted yet: one of its files is in every Windows and Linux build | `ssbu-recomp/runtime/tex_decode.c`, through `tools/recomp.py:1898` | Phase 4 |
| D8 | `OpenSmash.Core`'s tests run only when a release is made | `.github/workflows/release.yml:121` | Phase 2 |
| D9 | The update channel is read from two files | `OpenSmash.Avalonia/Updates.cs:195`, `OpenSmash.Core/Updater.cs:98` | Phase 5 |
| D10 | The fast build depends on a list tied to one exact `tools/occ_opt.c`; change the file without the list and the build takes hours | `tools/occ_build.py:12` | A standing cost of any fork |

What is good and should be kept: one launcher for three systems; controller, touch and screen-reader support over one
hit list; careful handling of a stopped start; hashes on the launcher, the prebuilt runtime and the first install's
sources; the shipped rollback's wire tests in the general test run.

---

## 10. Install, repository and documents

- **Install.** The player's own dump, the keys and the recompilation on their PC cannot be avoided. The whole source
  repository as the install format, three scripting languages, and a local build of the runtime that the release's
  then replaces, can. Left for Phase 5.
- **Documents.** Kept small: [`AGENTS.md`](../../AGENTS.md) at the root, [`docs/STATUS.md`](../STATUS.md),
  decisions in [`docs/adr/`](../adr/) in the form the two existing ones have, and findings in `docs/research/`.
- **Superseded.** `docs/FORK-ARCHITECTURE.md` (2026-12-18, uncommitted in the `feat/launcher-v2` checkout) proposed
  two engines behind one launcher. This record replaces it.

---

## 11. Roadmap

| Phase | Objective | Left out | Done when | Size |
|---|---|---|---|---|
| 1. Prove the engine | A ranked match between two copies on one PC | Launcher, accounts | Five passes in a row; the numbers beside Arena's | S |
| 2. Developer demonstration | Scope 2 of section 8 | Replays, restructuring | The demonstration runs from a clean start | M |
| **Gate** | Show the other developers; choose between pull requests upstream and an independent fork | | The owner's decision | - |
| 3. Server and parity | A hosted referee, accounts, the ladder, the replay recorder, the rating in the game | Install changes | Two PCs play a rated match over the internet | L |
| 4. One client | The launch steps in Core; the hand-off (about 3,900 lines), the WinForms project and `ssbu-recomp/` deleted | A rewrite of the launcher's surface | The test suites pass without those folders | M |
| 5. Install, update, data | Hashed, staged updates; one channel; the player's data outside the program's folder | - | An update stopped halfway leaves a working install | L |
| 6. Polish and release | The rest of parity; Ranked on three systems; release checks | - | Section 6's table is closed | M |

The sizes of phases 3 and 5 are the least certain: both depend on hosting choices not yet made. Each phase is
detailed at its own gate.

### Phase 1, task by task

1. Take the lobby server's tree from this repository's history (`25b2e991^`) into its own folder beside this one.
2. Build the game in this worktree.
3. Write the scripted input that takes 13.0.5 from the title screen to Quickplay's search.
4. Run `ranked_pair.py` with bots until it passes five times in a row; fix what breaks.
5. Run it again with 80 ms of simulated delay (`SSBU_NET_SIM`); record rollbacks, catch-up time and frame rate; put
   Arena's numbers from the same PC beside them.
6. Two cases that must fail cleanly: one game without the profile; one game closed during the fight.
7. Write the result as a research record and bring ADR 0003 to a decision.

Left out on purpose: the launcher, accounts, replays, any restructuring.

---

## 12. Risks

| Risk | What is done about it |
|---|---|
| OpenSmash's rollback is worse than Arena's. Upstream's guide gives about 1.8 ms for each frame re-run; about 0.6 ms was measured on Arena, on another PC and date | Both measured on one PC in Phase 1, before anything else is built |
| The rule lock desyncs under rollback | The profile writes game memory through the rollback's own write marks; Phase 1 proves or disproves it |
| Upstream's pace leaves the fork behind | New files, small diffs, a merge every week until the gate |
| A split ladder, upstream's reason for PR #700 | The boundary of section 7.3; the demonstration is the argument; the fork does not depend on the answer |
| Today's game has moved past the old lobby | Phase 1 finds out |
| Two games need about 12 GB of memory | `ranked_pair.py` checks before it starts |

---

## 13. Open questions

| Question | Recommendation | Blocks |
|---|---|---|
| Demonstrate first with a small diff, or restructure first? | Demonstrate first ([ADR 0005](../adr/0005-demonstrate-first-restructure-after.md)) | Everything |
| The queue in the game or in the launcher? | In the game for now ([ADR 0006](../adr/0006-ranked-queue-in-the-game.md)) | Phase 2 |
| Which rating system? | A plain Elo for each fighter in the demonstration; chosen properly in Phase 3 | Phase 3 |
| Where is the referee hosted, and whose accounts? | Not needed before Phase 3 | Phase 3 |

---

## 14. Not verified

- No game or build was run: every time and size here is a document's claim.
- Both live servers are private; what they do is known from the clients' comments only.
- Behaviour on Linux and macOS, and whether every test suite passes today.
- Which paths `SSBU_DATA_ROOT` covers.
- Whether the old lobby still serves today's game.
