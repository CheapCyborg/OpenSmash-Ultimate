---
status: accepted
date: 2026-12-30
---

# State has a named lifetime: application, guest, player, online session, mode, match

Each has its own beginning, end and reset. Ending one ends those inside it. A mode or a match ends without ending the program;
only a failure of the application or the guest does that, through one function.

Accepted by the project's owner on 2026-12-30. To be built in phase C, with the settings and the events.

## Why this is not obvious

"Until the process ends" is the lifetime of all state today, and it hides mistakes: a counter nobody resets does no harm when the
program closes after the match. The engine ends itself from 73 places. Returning to the menus instead means finding what each
match leaves behind, and what is missed shows up as a desync in the *next* match.

## In practice

- State is a structure owned by its lifetime and zeroed at the beginning, not `static`s with a reset function that forgets one.
- Transitions happen at a frame boundary on the guest's frame thread.
- Proof is repetition in one process: no growth in handles or memory, and the same checksums as in a fresh process.
- **The guest runtime is not restartable in one process,** and this does not promise it: guest code holds addresses into its memory,
  and nothing puts them back.
- Player and online session are beside the guest runtime: signing in survives a lost lobby.

## Considered

- **Reset functions called by hand:** what the reference projects do; works until one is forgotten.
- **Restart the program between modes:** simple, seconds long, and loses the session a complete game needs (0011).
