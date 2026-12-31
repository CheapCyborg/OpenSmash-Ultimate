/* What the game is doing now, for any system that asks: kept here, below everyone, and written by whoever knows. A question is asked
 * here; a moment something happens is an event (events.h). Every value may be read on any thread. */
#pragma once
#include "include/engine/recomp.h"

/* The fight. Its flag is the game's own ready-go: it stays set through a pause, and when a match is left from its pause menu or by a
 * lost connection it stays set until the next one. `stale` says that: the flag is set, but the fight's scene has been left. */
int game_fight_on(void);
int game_fight_stale(void);
extern volatile long long game_fight_frame;   /* the fight's frame while a test run counts them, 0 outside fights and without one */
extern volatile long long game_first_fighter_frame;   /* the first fighter's battle frame, as SSBU_FIGHT_HASH counts it; 0 before one */
int game_fight_set(int on);                   /* (hle_fight_test.c, the game's thread, at each frame's end) what it was before */
void game_fight_stale_set(int stale);

/* The game alone: no mod, plugin, code patch or new fighter in this run, whatever is set up on disk. The reason, for the log, or NULL.
 * Set at EV_OPTIONS or not at all. */
const char *game_alone(void);
void game_alone_set(const char *why);

/* A test run that plays by itself, NULL without one. Set at EV_MODULES. */
typedef struct TestPlayer {
    int (*pads)(void);                     /* 1: the player's own pads play now, and not `buttons` */
    u64 (*buttons)(i32 *lx, i32 *ly);      /* player 1's buttons and left stick */
    void (*fighter)(u64 record);           /* puts the run's fighter in a record the game is about to make one from */
} TestPlayer;
const TestPlayer *test_player(void);
void test_player_set(const TestPlayer *p);
