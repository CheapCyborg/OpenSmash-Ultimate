# Phase 1: the first ranked matches on OpenSmash's engine

2026-12-30. Question: can two copies of today's OpenSmash find each other, play Arena's ranked rule on OpenSmash's own
rollback, and get a rated verdict?

**Answer: matching, rollback, the report and the rating work on one PC. The rule did not:** the first matches were timed ones,
not 3 stocks (below). Not answered: how the rollback compares with SSBU Arena's, and how it does with real delay.

## Set-up

Ryzen 7 7800X3D, RTX 4090, 32 GB, Windows 11. Ranked runtime of `60975c4b`; game library of an install of `7ddc7d11`
(byte-identical copy). Lobby server from `25b2e991^`, the local referee, everything on 127.0.0.1.
Run with `tools/dev/ranked_pair.py` and `tools/dev/ranked_quickplay.seq`; the logs are in `build/ranked/` (not in git).

## Matches

| Run | Fight | Result |
|---|---|---|
| `pair-full1` (hidden, bots) | 7:00 on Town and City, tied at 3 stocks, then sudden death | **Recorded by both games**: 1500 -> 1516 and 1500 -> 1484; no desync; 60 frames/s all through |
| `pair-smoke`, `pair-short` (bots) | Stopped by the script's time limit | The official rule, one stage, no desync; no verdict |
| `demo1` (windows, `--quick`) | A game's window was closed after 14 s | Two falls seen; no verdict |
| `quick1` (hidden, `--quick`) | One player fell four times and came back each time | Stopped: this showed the match was timed |
| `stock1` (hidden, `--quick`), the rule corrected | Both games wrote the corrected rule in | **No verdict in its logs**: a full stock match to a verdict was not shown |

## The rule was a timed match

The owner saw it first: the match was "on timer mode". The match header's rule kind (match block + 5) was written as 1, meant as
stock. But 13.0.5 itself builds 1 there for a timed ruleset (rule copies: style 0, 2:30; header: kind 1, 9000 frames, 0 stocks):
the header counts 1 time, 2 stock, where the rule copies and the panels count 0 time, 1 stock. `CR_MB_KIND` is now 2.

The rule hash did not catch it: it only says that the values written are the values read back, and it was "official" in every
timed match. The report did not either: it counted 3 stocks each, which never went down.

The hash covers that byte, so ours is now `8a598e3f` and Arena's stays `ed6b277e`. Arena's source also has 1 there; how its
own matches come out as stock ones was not looked into. This has to be settled before a move to the official servers (ADR 0004).

## Found on the way

- Screenshots (`SSBU_CAPTURE`) stop the game for about half a second each: at one every 2 s the fight ran at 45 frames/s.
  They are off unless `--shots` is given.
- `SSBU_RB_TEST_TIME` does nothing in a ranked match: the profile puts 7:00 back. `--quick` makes a short match instead: one
  player runs off the stage.
- A copy takes 2.7 GB of memory (3.6 GB committed) with a stage loaded and no shaders loaded ahead.
- A game folder needs `dump/fonts` or `third_party/fonts_open`: without either the game stops at its startup scene.

## Gaps

- After a sudden death the report's `checks` are empty: they are taken from the sudden death only, not from the match.
- Is a tie at 7:00 settled by sudden death on the real ladder? Not checked against Arena.
- These runs had almost no delay and few rollbacks. The 80 ms runs, five passes in a row and Arena's numbers are put off.
