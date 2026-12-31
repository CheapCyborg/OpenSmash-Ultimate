/* What the game's Online step says to rollback (hle_online_delay.c, which wraps the step, writes them; the game's thread). */
#pragma once

extern int online_step_own_match;   /* the step is at its match state, and the game's own netcode plays the match */
extern int online_step_pads_off;    /* the game's pad lockstep is switched off for rollback's match now */
