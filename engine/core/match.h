/* A match as its events say it (events.h: EV_MATCH_START, EV_MATCH_END): facts of the match alone, no name of a fighter, no id of a
 * server, no points. Whoever wants those makes them from this. */
#pragma once
#include <stdint.h>

#define MATCH_PLAYERS 8
enum { MATCH_END_NORMAL, MATCH_END_TIME, MATCH_END_LEFT };   /* the last stock lost; the time limit; a player left, or was lost */
#define MATCH_CHECK_EVERY 300   /* logic frames between two of the fight's hashes kept for a report (rb_match_checks) */

/* What this game saw of the match. A value it does not know is 0 (a place, stocks) or -1 (the player who left), never guessed. */
typedef struct MatchSeen {
    int have;          /* 0: this game did not read the fight, and nothing below holds */
    int me;            /* this game's player, from 0 */
    int end;           /* MATCH_END_* */
    int left;          /* the player who left, -1: none or not known */
    int stock_start;   /* the stocks each player started with, 0 for a time match */
    int n;             /* players */
    struct {
        uint64_t chara;   /* the fighter's ui_chara id, as the player's record had it */
        int stocks;       /* left at the end (0 in a time match) */
        int place;        /* 1 the winner, 2 ...; 0 not known (a tie, a time match's) */
    } p[MATCH_PLAYERS];
} MatchSeen;

/* Raised where rollback reads the fight: its own matches, and an Online match it leaves to the game's own netcode. */
typedef struct MatchStart { int online, n, stock_start; uint32_t limit; uint64_t chara[MATCH_PLAYERS]; } MatchStart;   /* (limit: frames, 0 none) */

/* Raised once for each online match this game played to its end: by rollback for its own, by the Online step for the others. */
typedef struct MatchEnd {
    uint64_t seed;                         /* the seed both games agreed on: the same on every game of this match, and of no other. 0: none */
    int addresses;                         /* (without a seed) its players' virtual addresses, this game's too, in any order */
    uint32_t address[MATCH_PLAYERS + 1];
    int mode;                              /* the match block's melee mode: 14 Quickplay, 20 Battle Arena, any other a Local Wireless room's */
    int players, seconds, rollback;
    int path;                              /* how its datagrams went (net_path_since): 1 straight, 2 the relay, 3 both, 0 not known */
    long long desyncs, resyncs;
    MatchSeen seen;
} MatchEnd;
