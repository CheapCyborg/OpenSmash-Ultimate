# Why online matches feel laggy, and what to do about it

2027-01-02, asked for by the owner. Research and a plan: nothing in the engine was changed, and no match was played for it. The suspicion to test was
"it cannot be that everyone has a slow PC; the game itself does something wrong online".

## The short version

**The suspicion is right in part.** The game does not make every match laggy: of 34 fights in players' own logs, 18 ran at 59 to 60 frames a second. But it has one clear fault that turns
*one* slow PC into a bad match for *both* players, and it does little to keep a PC from being slow or to say which PC it is.

A few words first. **Rollback** means your game does not wait for the other player's buttons. It guesses them (the last ones held), and when a guess was wrong it goes back and plays those frames
again, hidden, before the next picture. Going back two frames is invisible. Going back seven is a jump on the screen, and if the repair takes longer than one frame (16.7 ms) it is a stutter too.

What makes it feel bad, in order of what to fix:

| | Cause | How sure |
|---|---|---|
| 1 | **The game cannot follow an opponent whose PC runs below about 57 frames a second.** Yours runs ahead to the limit of 7 frames, then stands still again and again, and every wrong guess is repaired at the full 7 frames | That it happens: **very sure** (code, a model, and two measurements by others). How many of the complaints it explains: **not known** |
| 2 | **Some games do not hold 60 while online,** and not only on slow PCs: the `display` pacing mode was seen at 45 and at 55 on fast monitors. Cause 1 passes it on to the opponent | That it happens: **sure**. How often: not known |
| 3 | **Repairs take too long on players' PCs.** On this PC a rollback takes 3 to 4 ms. In players' logs the *average* one takes 13 ms in the middle fight, and over a whole frame in 8 of 21 | **Sure** for the versions logged (0.5 to 0.6.4); not measured on today's |
| 4 | **The way is long.** Quickplay and Ranked always go through a lobby server, and rooms do unless the player allows a direct connection | That it is so: **sure**. What it costs each player: not known |
| 5 | **Bursts of lost or late packets** (Wi-Fi). The input delay is chosen once before the fight, and nothing in the fight reacts | Likely, from a model only. Our test link cannot make a burst |

**The first three things to do:**

1. **Follow a slower opponent's pace.** It exists: [PR #920](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/pull/920), open upstream since 2026-12-31, same licence as ours. Bring it here and play one pair before and after.
2. **Make the played tests measure smoothness,** not only "the same fight in both games": one slow PC, bursts, time stood still, depth of rollbacks. Without it every later step is a matter of opinion.
3. **Find and say who is slow.** Notice a game held under 60 by its display pacing and change to the clock; tell both players, during the match, whose PC cannot keep up.

**What the first step does not do:** a match against a 52-frame PC still runs at 52, as both games must play the same frames. It becomes evenly a little slow instead of jerky. Only causes 2 and 3 make it fast.

## What players report

Read: all 334 issues and the comments of the upstream repository up to 2027-01-01, and about 30 logs attached to them. Discussions are off there, and Discord, where most complaints probably are, was not read.
So the counts say what *kinds* of trouble exist, not how common each is. 33 issues are about how online play feels or connects; the sorting is mine.

| Kind | Issues | Which |
|---|---|---|
| Low frame rate, slow motion | 9 | [501](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/501), [839](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/839)\*, [818](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/818)\*, [907](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/907), [886](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/886), [467](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/467), [726](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/726) and [727](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/727) (SSBU Arena), [92](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/92) (old code) |
| Stutter and freezes | 6 | [785](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/785), [208](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/208), [915](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/915), [753](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/753), [789](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/789), [91](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/91) (old code) |
| Input late, lost or wrong | 4 | [145](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/145), [740](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/740), [715](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/715), [800](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/800) |
| Jumps and wrong pictures | 2 | [508](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/508), [653](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/653) |
| The two games differ (desync) | 3 | [181](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/181), [389](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/389), [699](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/699) |
| Connection, ping, servers | 8 | [924](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/924), [871](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/871), [791](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/791), [786](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/786), [640](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/640), [709](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/709), [828](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/828), [356](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/356) |
| "Lag", nothing more said | 1 | [650](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/issues/650) |

\* The player complained of something else; the slow fight is in the log.

**Few people can say what was wrong, and few logs are kept.** #650 was closed for want of data. In #785 and #907 the player felt stutter, and the log they sent shows no slow fight of that kind.

### What the logs show

34 fights of 35 seconds or more, in 12 logs, 81 minutes, versions 0.5 to 0.6.4. People attach a log when something is wrong, so these are worse than the average fight, or about something else entirely.

- **Speed over the whole fight:** 59 to 60 in 18 fights, 57 to 59 in 12, under 57 in 4 (52.3, 52.5, 55.4, 55.8).
- **The fights come in stretches of about 10 seconds; 89 of 479 ran under 58.** In 35 of them this PC was behind, in 12 the other one, in 42 neither said so. All 35 come from two players.
- **Standing still waiting for the other game:** 39 seconds in all, 0.8 % of the time. **Almost half of it (18 s) falls in the 3 % of the time in which the other PC was behind.** There this game stood still for 13 % of the time.
  That is cause 1 in real matches. It also shows that most fights do not have it.
- **The worst fight (#501):** 52.5 frames a second at a 170 ms round trip with an input delay of 4: 302 rollbacks a minute, 5 frames deep, 14.6 ms each. Today's rule would give a delay of 6 there.
- **Time per rollback, each fight's average** (21 fights with ten or more): 6.5 to 34 ms, the middle one 13 ms, 8 of them over 16.7 ms. About 2.4 ms per frame played again.
- **The round trip in the fight was what had been measured before it,** within about 15 ms, in all but two fights. Those two (#839) had become *shorter*. So "the delay goes stale" is not what these logs show.

## What the engine does, in numbers

Line numbers are of 2027-01-02, with another session's changes in `hle_rb_core.c`; the function names are what to search for.

| | Today | Where |
|---|---|---|
| Input delay | Chosen once, by player 1's game, from at least 20 round trips over 1.5 s before the fight. 40 ms: 2 frames, 80: 4, 125: 5. One or two more when rollbacks were dear in the last matches. Your press plays one frame later than that number says | `rbn_auto_v5_delay`, `hle_rb_net.c:321`; `net_hello`, `hle_rb_core.c:4377` |
| Changes in the fight | Only when a direct connection is lost and the relay takes over, and only upwards | `path_trip`, `hle_rb_core.c:1852` |
| How far ahead it may run | 7 frames past the other's newest pad, then it stands still, asking again every millisecond | `RBN_MAX_BACK`, `hle_rb_net.h:14`; `hle_rb_core.c:4007` |
| Keeping in step | Twice a second the game *ahead* slows down enough to give back half its lead, at most 4 ms a frame. The game behind never speeds up | `rbn_sync_extra_ms`, `hle_rb_net.c:459` |
| Lost packets | Every packet repeats all pads not confirmed yet (up to 64). One lost packet costs nothing but a little lateness. **This part is good** | `hle_rb_net.c` |
| The way | Quickplay and Ranked: always the relay. Rooms and arenas: the relay, unless `rooms_relay` is `off` | `net_relay.c:506`; `settings.inc:44` |
| Cost of a rollback | This PC: 3.2 to 4.2 ms in the middle, 4.4 to 6.0 for the slowest 1 % ([STATUS](../STATUS.md)). Players: see above | `net_rollback`, `hle_rb_core.c:4146` |
| Frame timing | `clock` by default: a precise timer, not the monitor. Online is held to 60. `display` follows the monitor and is still a choice | `settings.inc:24`; `gpu_display.c` |
| Old settings | `vsync = auto` of an old ssbu-recomp `graphics.ini` is turned into `pacing = display` | `hle_config.c:203` |
| Sound after a rollback | Carries on from where the loudspeaker is, no repeat and no hole since 0.6.4, as the code's comment says | `ipc_audio.c:734` |

### The fault in keeping in step

The rule gives back *half* the lead each time. Against two equal PCs that is right: they come together in under two seconds and stay there. Against a PC that is *always* slower, the lead grows again as fast as it is given
back. At 52 frames a second the other game loses about 77 ms each half second. To give that back by halves, the lead has to be twice as large, about 150 ms or 9 frames. The limit is 7. So the game sits at its limit for the
whole match. Below about 48 frames a second even the full 4 ms a frame is not enough.

To see it, two simulated games were run around the engine's own `hle_rb_net.c`, unchanged, for a minute each, with no game and no cost for a rollback. 40 ms one way, input delay 4. This is the fast player's side; the right half has
PR #920's rule put into a copy of the file.

| Other PC runs at | Today: ahead by | waits | depth | frames played again | With #920: ahead by | waits | depth | frames played again |
|---|---|---|---|---|---|---|---|---|
| 60 | 0 ms | 0 | – | 0 % | 0 ms | 0 | – | 0 % |
| 58 | 43 ms | 0 | 1.0 | 4 % | 43 ms | 0 | 1.0 | 4 % |
| 57 | 72 ms | 0 | 2.0 | 32 % | 31 ms | 0 | 1.5 | 8 % |
| 55 | 102 ms | 0 | 4.0 | 66 % | 43 ms | 0 | 2.4 | 16 % |
| 52 | 180 ms | nearly every frame | 7.0 | 110 % | 5 ms | 0 | – | 0 % |
| 45 | 183 ms | nearly every frame | 7.0 | 103 % | 6 ms | 0 | – | 0 % |

(110 % means that more frames are played a second time than a first. The simulated players change a button about nine times a second.)

**Measured in the real game by others, with the same picture:**

- PR #920, two games on one PC, 30 ms one way, delay 2, 1,200 frames against a 52-frame game: 983 waits became 155, 13.5 s of waiting became 2.0, frames played again 420 became 175. No desync. Two healthy games: nothing changed.
- SSBU Arena, whose rule ours was taken from, in a real match against a player at about 52: 993 rollbacks in 4,200 frames, about 14 frames each, 1,798 waits, 23 seconds of standing still (`FINDINGS.md`, December 2026).

**On a bad line between two healthy PCs** #920's rule made no real difference in the model, better or worse. That was worth checking: Brawl Online writes that its first version of the same idea made two healthy PCs on
a shaky line drag each other down to 32 to 37 frames a second.

### A bad line, in the same model

Both PCs at 60, 40 ms one way, delay 3 or 4. Single losses (2 %) and 20 ms of jitter cost nothing. Five packets lost in a row, about once a second: 3 waits a minute. Ten in a row, a little more often and with 100 ms of jitter: 12 % of the time in waits,
53 frames a second. Twenty in a row, every two seconds or so: 17 %, 50 frames a second. The last two are very bad lines. So the packets are built well and the trouble begins with bursts, which Wi-Fi can make.

## The same questions, in Slippi, Brawl Online and 4Glory

Slippi and Brawl Online were read in their source, 4Glory on its site alone, as its source is not public. Nothing was run, and no code was copied.

| | Ours | Slippi | Brawl Online | 4Glory (its own words) |
|---|---|---|---|---|
| Input delay | Automatic, 2 to 6 (8 on very long ways), same for both | 2 by default, each player's own choice | By ping: 2 under about 73 ms, 3 under 123, 4 under 173, then 5; each player's own | Own choice or automatic, can be changed in the match |
| Furthest rollback | 7 | 7 | 7 | not said |
| The game ahead | Up to 4 ms a frame slower (24 %) | Up to 0.5 % slower | Up to 0.5 % slower | not said |
| The game behind | Nothing | Up to 1 % faster, and up to 3 extra frames | the same | not said |
| At the start | The same rule | Up to 5 frames held in the first 2 s | the same | "smoother early match sync" |
| **An opponent who stays slow** | **Nothing** | Nothing found | **Follows their speed,** if their game says it is late and this one is not | "Adapts faster when a player drops below 60" |
| Press sent | At the frame's first read | The moment it is made, as a hint for the guess (since 3.7.0) | the same | "Subframe inputs" |
| Repairs | At the start of a frame | not looked at | In the idle time before the next frame | not said |
| The way | Relay, or direct in rooms if allowed | Direct | Direct; a relay is only designed | Direct, with a relay behind it |
| Long distances | Limit is off by default | not found | At most 150 (Ranked) or 200 ms, estimated before pairing | Warns before a match with high ping |
| Packets marked urgent for the router | No | Yes | Yes | not said |
| What the player is told | Ping and delay; a note after 1 s of standing still | Ping, frame rate; a warning when you are the slow one | Ping; "X's PC can't keep up" | Depth of rollbacks; a warning that the opponent is slow |
| Ranked match of bad quality | not looked at | Ended, judged by stalls, depth and speed, never by ping | the same idea | not said |

**What to take, as ideas:** follow a slow opponent, and only if that PC says itself that it is late; let the game behind catch up a little; repair in the idle time; say who is slow. Brawl Online's own notes also say that
many a "terrible connection" turned out to be a slow PC or uneven pictures.

**Licences.** Ours is GPL-3.0-or-later. Slippi: `Ishiiruka` GPL-2.0, `slippi-ssbm-asm` GPL-3.0, `slippi-rust-extensions` GPL-2.0. Brawl Online: each part its own, and `core/` has no licence file, though the files opened there say
GPL-2.0-or-later. 4Glory says GPL-3.0; there is no source. GGPO, where the basic method comes from: MIT. Nothing beyond ideas is needed from any of them.

**Two cautions.** Repeating the unconfirmed pads in every packet, as they do, is done here already. And repairing in the idle time was tried here once (`SSBU_RB_WAITRB=1`) and made *more* frames late, so that idea needs a
second look at why, not a switch turned on.

## The causes, ranked

Ranked by how good the evidence is, times how bad it is for the players who have it.

**1. A slower opponent is not followed.** `rbn_sync_extra_ms`, `hle_rb_net.c:459`.
*Evidence:* code, model, two sets of measurements, 13 % standing still in players' logs while the other PC was behind. *To disprove:* the first step below.
*Size:* small, about 100 lines, no change of the messages, works against a game without it. *Risk:* low to middle. It must never slow two healthy PCs; some waits come back when the slow PC recovers.

**2. Games below 60.** Three ways in: a PC that is really too slow (#839: 19 ms a frame); `display` pacing with a G-Sync or FreeSync monitor, where the monitor waits for the game and the game for the monitor
(#467: 45 on a 240 Hz screen while `clock` gives 60; #818: 55.4 on a 240 Hz screen, with 0 % of the frames played again); and hitches such as shaders or #915's.
*To prove:* `display` against `clock` on this PC's 360 Hz monitor cannot show it, as `display` follows only 60, 120 and 240 Hz; set the monitor to 240. *Size:* small for noticing and changing to `clock`; open-ended for the rest. *Risk:* low.

**3. Repairs that miss the frame on ordinary PCs.** `net_rollback`, `hle_rb_core.c:4146`. *Evidence:* the 21 fights above, and
[PR #635](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/pull/635): one repair in seven too long, one in two on weak CPUs. *To prove:* the rollback bench on an ordinary PC; this one is far faster than the players'.
*Size:* large, as the easy parts are done. Cause 1's fix helps, as shallower rollbacks are shorter. *Risk:* high, it is the heart of the engine.

**4. The long way.** `net_relay.c:506`. Your ping to a player is your way to the lobby plus theirs, and there are three regions. #924 has 150 ms to a lobby in their own region. *To prove:* the relay's and the direct round
trip for the same pairs; nobody has those numbers. *Size:* middle, and not only ours: a direct connection shows each player the other's internet address, and the servers are upstream's. *Risk:* privacy.

**5. Bursts and shaky lines.** *Evidence:* the model only. *To prove:* bursts in `SSBU_NET_SIM`, then a pair. *Size:* small for the test; middle for a delay that can grow in the match. *Risk:* players dislike a delay that
changes under their hands. Measure first.

**6. Wrong pictures after a rollback** (#653, open; #508, fixed) look like lag and are not. Each needs its own hunt.

**Not at fault, as far as seen:** the packets and their repeats; the guess (Brawl Online's basic one is the same); the delay going out of date in the fight; the default timing by the clock. The freeze twice a second of
0.6.6 (#915) should be gone: the fix came with 0.6.7, which is merged here. That was not tried.

### What SSBU Arena's findings say here

| Finding (December 2026) | Here |
|---|---|
| `vsync = auto` slows fast monitors, by default | Not the default here. The same fault is in `display`, and an old settings file brings it in |
| Clock sync cannot follow a slower opponent (Arena PR 34) | **The same fault. Their fix was not carried over**; #920 is another one for it |
| Deep rollbacks are what hitches | Holds |
| Rollback turns off when memory is short (Arena PR 32) | No check before a fight was found, and a page of the saved state that cannot be had stops the game (`hle_rb_state.c:788`). Not tried |
| Everything through a relay | Holds, but for rooms with the direct way allowed |
| `shader_load = start` costs 4.2 GB | No such setting here |
| Automatic delay forgets the opponent (Arena PR 36) | Still so: only this PC's own costs are remembered, for two matches |

## How smoothness should be measured

Today's tests answer "did both games play the same fight". They do not answer "was it smooth". What is there:

- **`dev play-test pairs`**: two real games with a slow line between them, on one PC. The right base. It has lag and delay, but no slow PC, no jitter or loss in its settings, and no check of speed.
- **`SSBU_NET_SIM`**: lag, single losses, jitter that keeps the order. No bursts, and the same for both directions.
- **`SSBU_RB_TEST_FRAME_COST_US`**: makes one game slow. 13,000 gave about 52 frames a second here with Arena's build; to be set again for this one.
- **`SSBU_RB_STDBENCH`**: the cost of a rollback, in one game with fixed lag. No second game, so nothing about keeping in step.
- **`dev bench match`**: an offline match's frame times and late frames. Nothing of online.

**Seven numbers per game and fight.** The log has the first five already in some form (of the depth only the average):

| Number | Good | Why |
|---|---|---|
| Speed of the fight | 59.5 or more | Slow motion |
| Time stood still | under 0.2 % | Freezes |
| Rollback depth, middle and slowest 1 % | 2 and 4 | Jumps |
| Frames played again | under 10 % | Work wasted, heat, spirals |
| How far ahead this game is | under one frame | Cause 1, directly |
| Pictures later than 25 ms | under 0.5 % | Stutter as the eye sees it |
| Press to picture, in frames | reported, no limit | So that nobody buys smoothness with delay unseen |

The limits are a proposal, to be set from the first runs.

**The table of lines to play,** one minute each, same seed, about ten minutes in all:

| | One way | Jitter | Loss | Other PC |
|---|---|---|---|---|
| Good | 20 ms | 2 | 0 | 60 |
| Usual, relayed | 50 | 5 | 0.5 % | 60 |
| Far | 100 | 10 | 1 % | 60 |
| Wi-Fi | 30 | 20 | bursts of 5 | 60 |
| Bad Wi-Fi | 50 | 60 | bursts of 10 | 60 |
| **Slow opponent** | 30 | 2 | 0 | **52** |
| Very slow opponent | 30 | 2 | 0 | 45 |
| Slow for 10 s, then well again | 30 | 2 | 0 | 52, then 60 |
| Slow opponent on Wi-Fi | 30 | 20 | bursts of 5 | 52 |
| Fast monitor | 50 | 5 | 0.5 % | 60, one game with `display` at 240 Hz |

Two games on one PC share its processor and graphics card, so the numbers are for before and after, not for what a player gets. One evening with two PCs stays necessary.

## The plan

**The smallest first step, and what would prove it wrong.** A pair with one game slowed to about 52, 30 ms one way, delay 2, one minute, played with today's engine and with #920's rule; then the same with both at 60.

- *Cause 1 is confirmed* if the fast game's time stood still falls to a quarter or less and its frames played again to half or less.
- *It is refuted* if today's engine does not stand still in the first run, or if the new rule changes little.
- *The fix is refused* if the pair at 60 gets slower or waits more than before.

Then, each by itself:

1. The slow PC, jitter, loss and bursts as settings of a pair, and the seven numbers as its report. Worth having before anything else is tuned.
2. Notice `display` pacing under 60 and change to `clock`, with a line in the log. Stop turning the old `auto` into `display`.
3. "The other PC cannot keep up" and "your PC cannot keep up" on the screen. The games tell each other already; only the log says it.
4. Let the game behind run up to 1 % faster after a hitch, if the numbers show that it helps.
5. Measure relay against direct with players who agree to it, then decide about the servers.

## Not verified

- **No match was played and no game measured for this.** The model knows the netcode only: no drawing, no cost of a rollback, a pad changed at random. Its "waits nearly every frame" is harsher than the 58 % of the time in #920's own measurement (13.5 s of about 23).
- **How many players have which cause.** The issues and 12 logs cannot say. The lobby's own reports could; they were not asked for.
- Players' repair times are of versions 0.5 to 0.6.4. Later versions may be faster.
- #920 was read and its rule modelled. It was not built into this engine, and its author did not try it on two PCs.
- That #818 was slow *because of* `display` pacing is an inference from the log: nothing else in it explains 18 ms a frame.
- What effects and particles do across a rollback was not looked at; for sound, only the code's comments were read. Linux and macOS were not looked at, nor matches of three or more players.
- How much time the relay itself adds, apart from the longer way.
- Slippi's pairing service is closed. 4Glory's statements are its own.
