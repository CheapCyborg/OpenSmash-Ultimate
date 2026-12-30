---
status: accepted
date: 2026-12-30
---

# The game is complete without its launcher, and owns its online services

Once started, the game needs no other program of ours. The engine owns the account session while it runs, asks for its own
tickets, and talks to the competitive, profile, statistics, leaderboard and news services. The app installs, updates,
configures, signs in and launches, and may be closed. No service address is in the code: `endpoints.json` names them.

Accepted by the project's owner on 2026-12-30, who asked for the first draft's rule ("the app owns everything with HTTPS") to
be reconsidered. **Nothing of it is implemented.** It follows phases C and D. It keeps the replaceable boundary of
[0004](0004-own-ranked-ladder-behind-a-replaceable-boundary.md); the row of that record on the rule's hash is superseded, as a
hash equal to Arena's is not a goal.

## What is true today

The refresh token and its renewal are in the app (`OpenSmash.Core/Account.cs`). The app writes a lobby ticket to a file and
renews it at half its life (`OnlinePass.KeepFresh`); the engine only reads it. So closing the launcher ends online play when the
ticket ends. The engine already makes HTTPS calls from four files, each with its own code.

## Why this is not obvious

Keeping accounts in the app is simpler and keeps a long-lived secret out of a program that also runs players' mods. That
risk is real and is answered, not ignored: the session is stored protected by the system, tickets are short-lived and for one
audience, and the competitive service judges results, so that a tampered game gains nothing by holding its own session.
It does not protect a player from a mod they chose to run with their own rights; no split into two programs would either.

## In practice

- **A refresh token can be used once.** Two programs that refresh sign each other out. One store, one lock; while the game runs
  only the engine refreshes.
- **Signing in is in the app** (the owner, 2026-12-30), through the browser (PKCE); the game starts signed in. Queueing again, results, rating and
  leaderboards are in the game: nobody goes back to the app to play the next match. Only a session that can no longer be renewed
  sends a player there, and the game picks the new one up without a restart.
- One HTTPS client in the engine, never on the guest's threads, certificate checks always on.
- Services are described by versioned schemas in `contracts/services/`, tested in both languages on the same examples.
- An unreachable service is a state the game plays on with, and a result that was not sent is kept and sent later.
- Development builds name this PC only (0004's rules for development).

## Considered

- **The app stays open as the session's owner:** what we have. The game is then never a complete program.
- **A background service of ours:** a third program to install, update and explain.
- **Tickets that last for days:** removes the need to renew and the ability to revoke.
