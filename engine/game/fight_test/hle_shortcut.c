/* SSBU_SHORTCUT=fight: a test run from the start-up straight into the fight, and from its results into the next one, past the title, the
 * main menu, rules, stage and character select (docs/adr/0019-a-test-starts-in-the-fight.md). For a debug match, which says who fights.
 *
 * Nothing is called that the game does not call itself. The start-up asks for its next sequence by name, and the name is changed once.
 * The Smash sequence goes by steps, each with a function: it opens its screen, waits for it, and then writes which step is next. A step
 * that is skipped writes the fight as next before its screen is opened. The fight, its loading, its end and what is freed after it
 * are the game's, as ever. What the screens would have filled in for a player: dm_seat (fight_test.h).
 *
 * 13.0.5 only. The step functions are reached through pointers; the change of sequence by direct calls too, where a hook is met on
 * Windows alone (engine/mods/hle_detour.c). */
#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <string.h>

#include "include/engine/log.h"
#include "include/engine/setting.h"
#include "core/events.h"
#include "core/host.h"
#include "game/fight_test/fight_test.h"

#define CHANGE_SEQUENCE 0x7103726240ull   /* (the scenes' object, the wanted name, the present one, an argument) */
enum { NAME_TEXT = 8 };                   /* a name: hash, length, then the text; the function makes its copy's hash and length anew */

/* The Smash sequence's object: the step it is on, and for how many frames */
enum { STEP_RUNNING = 0x11c, STEP_NEXT = 0xd0, STEP_FRAMES = 0x124, STEPS_SIDE_BY_SIDE = 19 };
enum { STEP_RULES = 2, STEP_STAGE = 4, STEP_FIGHTERS = 5, STEP_FIGHT = 6, STEP_UNLOCKS = 7 };
static const u64 STEP_FN[] = {0x7102334830, 0x7102335820, 0x71023353a0, 0x7102336340};   /* rules, stage, fighters, unlocks */
enum { STEP_FNS = sizeof STEP_FN / sizeof *STEP_FN };

static u64 change_original, step_original[STEP_FNS];
static int on, asked;

int test_shortcut_on(void) { return on; }

static void change_sequence(Cpu *c) {
    static const char smash[] = "MeleeNormalSequenceScene";
    u64 wanted = c->x[1] + NAME_TEXT;
    if (on && !asked && !strcmp(P(char, wanted), "MenuSequenceScene")) {
        asked = 1;
        for (u64 i = 0; i < sizeof smash; i++) st8(wanted + i, (u8)smash[i]);
        LOG_I(fight, "SSBU_SHORTCUT: the start-up goes to Smash, not to the title");
    }
    rt_call(c, change_original);
}

static void step(Cpu *c, int k) {
    u64 o = c->x[0];
    u32 at = ld32(o + STEP_RUNNING);
    if (on && at < STEPS_SIDE_BY_SIDE && !ld32(o + STEP_FRAMES)) {
        u64 next = o + STEP_NEXT + 4 * (u64)at;
        u32 now = ld32(next);
        if (now == STEP_RULES || now == STEP_STAGE || now == STEP_FIGHTERS || now == STEP_UNLOCKS) {
            st32(next, STEP_FIGHT);
            LOG_I(fight, "SSBU_SHORTCUT: step %u skipped, the fight is next", now);
            return;
        }
    }
    rt_call(c, step_original[k]);
}
static void step_rules(Cpu *c) { step(c, 0); }
static void step_stage(Cpu *c) { step(c, 1); }
static void step_fighters(Cpu *c) { step(c, 2); }
static void step_unlocks(Cpu *c) { step(c, 3); }

static void shortcut_install(const void *none) {
    (void)none;
    static GuestFn *const fns[STEP_FNS] = {step_rules, step_stage, step_fighters, step_unlocks};
    static int done;
    const char *s = setting(SSBU_SHORTCUT);
    if (done++ || !s || !*s) return;
    if (strcmp(s, "fight")) { LOG_W(fight, "SSBU_SHORTCUT: '%s' is not known, only 'fight'", s); return; }
    const char *m = setting(SSBU_DEBUG_MATCH), *list = setting(SSBU_DEBUG_MATCH_LIST);
    if (!(m && *m) && !(list && *list)) { LOG_W(fight, "SSBU_SHORTCUT: not without a debug match, as nobody would fight"); return; }
    int missed = !(change_original = rt_hook_function(CHANGE_SEQUENCE, rt_native(change_sequence, "test shortcut: sequence")));
    for (int i = 0; i < STEP_FNS; i++) missed += !(step_original[i] = rt_hook_function(STEP_FN[i], rt_native(fns[i], "test shortcut: step")));
    if (missed) LOG_W(fight, "SSBU_SHORTCUT: %d of the game's functions not found: nothing is skipped", missed);
    on = !missed;
}
ON_EVENT(EV_GAME_LOADED, 30, shortcut_install)
