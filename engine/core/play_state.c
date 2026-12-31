/* play_state.h's values. */
#include "core/play_state.h"
#include "core/fixed_seed.h"
#include "core/host.h"

static volatile LONG fight, stale;
volatile long long game_fight_frame, game_first_fighter_frame;
int game_fight_on(void) { return (int)fight; }
int game_fight_stale(void) { return (int)stale; }
int game_fight_set(int on) { return (int)InterlockedExchange(&fight, on); }
void game_fight_stale_set(int s) { stale = s; }

static const char *alone;
const char *game_alone(void) { return __atomic_load_n(&alone, __ATOMIC_ACQUIRE); }
void game_alone_set(const char *why) { __atomic_store_n(&alone, why, __ATOMIC_RELEASE); }

static const TestPlayer *player;
const TestPlayer *test_player(void) { return __atomic_load_n(&player, __ATOMIC_ACQUIRE); }
void test_player_set(const TestPlayer *p) { __atomic_store_n(&player, p, __ATOMIC_RELEASE); }

int (*fixed_clock)(uint64_t lr);
