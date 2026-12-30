---
status: accepted
date: 2026-12-30
---

# Our own ranked ladder for now, behind a boundary the official servers can take over

> 2026-12-30: the boundary stands. Its row on the rule's hash is superseded by
> [0011](0011-the-game-is-complete-without-its-launcher.md), and addresses will come from one endpoints file.

Development and testing use a referee, a ladder and accounts of our own, on the developer's PC. Nothing in the game or
the launcher may assume they are ours: moving to the official servers later is a change of configuration plus a server
release agreed with their maintainers, not a rewrite.

Accepted by the project's owner on 2026-12-30: we cannot use the official servers, so we test on our own, and want to
be able to move to theirs with coordinated updates.

## The boundary

| What | Kept fixed on our side |
|---|---|
| Lobby | Its address comes from `online_server.txt` / `SSBU_NET_RELAY`, never from the ranked code |
| Accounts | The service comes from `config/account_service.json` / `OPENSMASH_SUPABASE_URL` |
| Referee | One setting names it; the proof of concept's "this PC only" guard is the development default |
| The rule | Arena's layout (`runtime/competitive_rule.h`), but not its hash since 2026-12-30: ours is `8a598e3f`, Arena's `ed6b277e` (a stock match needs another rule kind in the match header). To settle with their maintainers |
| The result report | Carries at least what Arena's carries |
| Rank and board | Read through `OpenSmash.Core/RankedBoard.cs` alone; our referee answers in the official ladder's shape |

A change that breaks a row of this table needs a new decision record.

## Why this is not obvious

- A shared ladder is not a shared queue. The two engines cannot play each other, so players on OpenSmash's engine meet
  only each other, whichever ladder records the match.
- "Their servers" means OpenSmash's own lobby gaining a referee that writes to the shared ladder. OpenSmash and Arena
  speak different lobby protocols, so Arena's lobby cannot take OpenSmash's games as it is.
- Their referee is private. Its rating formula, ticket checks and dispute rules are known from client comments only,
  so ours is designed, not copied, and the two ladders' numbers will not be comparable.

## Rules for development

- No development build writes to the official ladder, lobby or accounts.
- The local environment binds to this PC and turns off STUN, UPnP and the results upload, as `tools/dev/ranked_pair.py` does.

## Considered

- **Waiting for access to the official servers:** makes every step depend on other people's schedule.
- **Building our ladder with no regard for theirs:** cheaper now, a rewrite later.

Research: `docs/research/2026-12-30-unified-client-proposal.md`, section 7.
