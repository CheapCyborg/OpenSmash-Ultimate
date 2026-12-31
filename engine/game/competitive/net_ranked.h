/* A ranked match's result to the referee, and its verdict (net_ranked.c). Proof of concept: a referee on this PC only. */
#pragma once
#include "game/competitive/net_results.h"

#define RANKED_CHECK_EVERY 300   /* logic frames between two fight hashes in the report */
#define RANKED_CHECKS 128        /* (at most: 7 minutes are 84) */

int competitive_on(void);                       /* hle_competitive.c */
int competitive_rule_last(uint32_t *hash);
const char *competitive_stage(void);

/* (game thread, the fight over) the match both games just played, queued for the referee; shows its verdict when it comes */
void ranked_report(const MatchPlayed *m, long long desyncs, long long resyncs);
/* (main, before the game runs) nothing without SSBU_COMPETITIVE=1 */
void ranked_start(void);
/* (tests) "host:port" of this PC alone: 1 and the port; anything else 0 */
int ranked_referee_port(const char *where);
