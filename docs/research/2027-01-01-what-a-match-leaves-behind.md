# What a match leaves behind

2027-01-01, for phase C5. 20 one-minute matches in one process (two CPU fighters, Battlefield, Vulkan, four times the speed, the generators set at each fight), with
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

## Not covered

Matches with rollback on, one after the other, and online ones. Other cards, other systems. Real speed. A session of hours.
