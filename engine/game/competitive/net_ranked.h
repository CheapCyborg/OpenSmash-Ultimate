/* A ranked match's result to the referee, and its verdict (net_ranked.c). Proof of concept: a referee on this PC only. */
#pragma once
#include "game/competitive/net_results.h"

#define RANKED_CHECKS 128   /* the fight hashes in the report, one every MATCH_CHECK_EVERY frames, at most (7 minutes are 84) */

int competitive_on(void);                       /* hle_competitive.c */
int competitive_rule_last(uint32_t *hash);
const char *competitive_stage(void);

/* (tests) "host:port" of this PC alone: 1 and the port; anything else 0 */
int ranked_referee_port(const char *where);
