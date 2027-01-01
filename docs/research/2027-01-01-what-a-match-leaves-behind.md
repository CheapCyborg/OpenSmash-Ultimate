# What a match leaves behind

2027-01-01, for phase C5. First with rollback off; [with it on](#with-rollback-on) is below. 20 one-minute matches in one process (two CPU fighters, Battlefield, Vulkan, four times the speed, the generators set at each fight), with
rollback off. Handles by kind and every private region of memory were read at the same place of each fight, from outside. One PC (RTX 4090, Windows 11), one run each.

## Measured

| At match 20 | Before | Handles closed | Page table reused as well |
|---|---|---|---|
| Handles, match 2 → 20 | about 4 more a match (774 at the end) | 689 → 689 from match 8 on | 674 → 670 |
| The heap the page table is in | | 20 MB, and 2.5 MB more a match | 20 → 22 MB |
| Private memory, match 4 → 20 | about 4,550 → 4,786 MB | 4,421 → 4,553 MB (regions) | 4,437 → 4,512 MB (regions) |

The fights are the same in all of them: the first 3,600 frames of matches 1 to 19, and match 20 as far as it was played.

## Two leaks, both closed

- **The host's handles of ended guest threads.** The game ends four threads a match. Without `SSBU_THREAD_RECYCLING` the kernel keeps their records on purpose, as a rollback's state
  names them, and kept the host's handle with them. It is closed now as the next thread is made. Whether a thread ever ran was read from that handle
  (`kernel_rb_check`, `kernel_rb_never`), so the record says it by itself (`host_closed`); without that, a state from before a thread was made would be taken.
- **The GPU's page table.** Addresses are given out upwards and never again (`alloc_va`), over 1 GB a match, and each 4 MB takes 8 KB of table. Empty parts go to the next addresses now. They are
  not freed, as the GPU thread reads the table without the lock. The addresses themselves still only go up: 1 TB is some 800 matches in one session, by calculation.

## Growth that ends by itself

- **Fighters.** A fighter's module stays once loaded: 3 to 5 MB each. The game loaded a new one at the character select before nearly every match, as its CPU player is another each time. That is
  all of the rest: 78.6 MB in 19 matches, 78.9 of it by size. It ends when every fighter was loaded once.
- **Textures.** Kept up to a budget (2,048 MB here); about 500 MB from the third match on. The driver maps the card's memory into the process in blocks of 32 MB, so it counts as private
  memory: blocks = the renderer's image memory / 32 MB + upload blocks + 4, exactly, at each of four matches.

## What to know next time

- **"Private memory" is mostly not the heap.** List the regions and group them by size before looking for a leak in the code. Three guesses made from totals were wrong (upload blocks a
  fight keeps, records of textures, and the save's challenge screen).
- **A growth of the same size each match is the thing to look for,** not the largest one.
- **A debugger that leaves while the game throws kills it:** the guest's exceptions are the host's, and one taken as handled returns to where it must not.
- **The seed must be fixed to compare two rollback runs** (`SSBU_FIXED_SEED=1 SSBU_DETERMINISTIC=1`). The bench does not set it.

## With rollback on

The same day: 20 matches in the loop mode (Mario and Donkey Kong, one minute, a changed pad guessed wrong and rolled back two frames), four times the speed.

| | Match 2 | 3 | 8 | 14 | 20 |
|---|---|---|---|---|---|
| Private regions, as it was (MB) | 5,495 | 5,660 | 5,693 | 5,759 | 5,781 |
| The loop mode ends a match as an online one does | 4,426 | 4,633 | 4,790 | 4,747 | 4,829 |
| Emptied chunks given back as well | 4,425 | 4,667 | 4,701 | 4,784 | 4,726 |
| of that, blocks under 8 MB | 395 | 398 | 390 | 401 | 399 |

Handles: 713 at match 2, 706 at match 20, in all three. No rollback was refused.

- **The loop mode did not end a match as an online one does.** It kept the states and the copy of memory (`rb_ring_drop`, `rb_shadow_drop`), so it measured 1 GB that no online match keeps, and did
  not test what an online match does at its end. It does both now.
- **A leak, online matches included: 2 MB a match.** The copy of memory is made in chunks of 2 MB by guest address. A thread's stack is mapped at an address of its own, picked at random, so nearly
  every match's made one more chunk, kept for the session (up to 2 GB, the whole area for stacks). Chunks with nothing in them go at a match's first save now (`chunks_empty_drop`): no state is kept
  then and every guest thread is held. 20 went in 19 matches.
- The chunks of the alias area still grow in number (1,180 at match 4, 1,320 at match 11, 1,358 at match 20). Their copies are only reserved, and the area bounds them.
- **The fights are the same,** the first 3,600 frames of each, in the first two runs. In the third, match 4 has 16 other lines: the script's "stick down" for the menus came just before the fight
  began, and Donkey Kong began it crouched. All lines after that are the same. A script must stop pressing before the fight.

## Not covered

Online matches: what only they do at the end (the kernel's put-off give-backs, the link, the room) was not run. Other fighters and stages with rollback on. Other cards, other systems. Real speed.
A session of hours.
