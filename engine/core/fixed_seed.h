/* SSBU_FIXED_SEED: what the clocks and the random bytes give when a run has to come out the same each time (docs/dev/test-runs.md).
 * Arithmetic alone; tools/dev/fighttest.c runs it. */
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define FIXED_TICK 0x123456789ull      /* what the clock reads that seed generators give */
#define FIXED_TIME 1700000000ull       /* the same for the time of day (POSIX seconds) */
#define FIXED_GOLDEN 0x9E3779B97F4A7C15ull

/* Set and not empty: n, as strtoull reads it (any base). */
static inline int fixed_seed_parse(const char *text, uint64_t *n) {
    if (!text || !*text) return 0;
    *n = strtoull(text, NULL, 0);
    return 1;
}
static inline uint64_t fixed_mix(uint64_t z) {
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
/* The random bytes' stream: splitmix64 from n * golden + 1, 8 bytes a step (the last cut). */
static inline uint64_t fixed_stream(uint64_t n) { return n * FIXED_GOLDEN + 1; }
static inline void fixed_fill(uint64_t *state, void *buf, uint64_t size) {
    for (uint64_t i = 0; i < size; i += 8) {
        uint64_t z = fixed_mix(*state += FIXED_GOLDEN);
        memcpy((uint8_t *)buf + i, &z, size - i < 8 ? (size_t)(size - i) : 8);
    }
}
/* The kernel's random entropy (svcGetInfo 11, sub-id sub): one number for each, as the console
 * keeps one set for the process. */
static inline uint64_t fixed_entropy(uint64_t n, uint64_t sub) { return fixed_mix(fixed_stream(n) + FIXED_GOLDEN * (sub + 1)); }

/* Whether the clock read at this return address gives the constant (FIXED_TICK, FIXED_TIME) in this run. NULL: a run without a fixed
 * seed (play_state.c; hle_fight_test.c sets it). */
extern int (*fixed_clock)(uint64_t lr);
