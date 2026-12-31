/* Competitive rules (SSBU_COMPETITIVE=1): every online match plays SSBU Arena's official ranked rule (0.2.84's) (competitive_rule.h:
 * 1 on 1 stock, 3 stocks, 7:00, launch rate 1.0x, no items, no Final Smash meter, no hazards, no stage morph, no pause),
 * whatever ruleset the player picked or the room host sent; offline matches keep the player's own rule (comp_online). Ported from SSBU Arena's competitive.c and ranked_rule.c; the
 * rule copies and the match block were checked on 13.0.5 (docs/research/m98-4-ranked-rule-hash.md in the notes repo, and
 * the "[competitive] the game's rule" line below, which decodes the player's own rule as the game loads it).
 *
 * The rule lives in three copies of one struct in the game's data (13.0.4 0x710530454c, 0x7105309924, 0x710530f49c; 13.0.5 is
 * the data page 0x1000 later, game_addr()). Profile 1 cleared five of their bytes; with only part of the rule forced the
 * launch rate, the item list and the fields not understood still came from each player's save (Arena found two games
 * simulating different fights that way), so profile 2 keeps the whole settings block (+ 0x50 .. + 0x87) at the image.
 * The match block's rule header (+ 5 rule kind, + 0x48 time, + 0x4c stocks, + 0x54 item frequency) and each player's panel
 * state (+ 5 rule kind, + 8 time, + 0xa stocks) are written as the match is set up: the header is built from the copies
 * before the records, the records from the panels, so a set-up that started from the player's own rule still plays this one.
 *
 * Where: the player record builder runs once per player as a match is set up, before the battle takes its copy of the rule,
 * and the graphics frame end runs once a frame (also on a rollback's re-run frames, in the same order on both peers, so the
 * rule stays identical); both write the image, in a networked match only. No thread, no polling. The rule editor still shows and saves the player's
 * choices: it works on its own buffer, and the save's rule sets are never written here.
 * Both players of a rollback match must run it (the rules must match): the rollback hello carries the profile hash
 * (hle_rb_net.h rbn_rule_hash, which covers the values enforced and the integrity below: the build, no mods or plugins,
 * the game data), and a flagged game refuses a peer without the same one. The profile also loads no mod and no plugin
 * (competitive_options, below: core/play_state.h game_alone).
 *
 * At each fight's start the rule really played is read back and hashed (cr_hash, the layout of Arena's rule hash, so the
 * official rule gives CR_OFFICIAL_HASH as on Arena) and logged once; competitive_rule_last() keeps it for a later report. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "include/engine/setting.h"
#include "game/competitive/competitive_rule.h"
#include "core/play_state.h"
#include "core/events.h"
#include "core/frame_hooks.h"
#include "core/game_addr.h"
#include "rollback/hle_rb_net.h"
#include "core/host.h"

enum { COMP_PROFILE = 3 };   /* (1 hashed the offsets it cleared, 2 the values it enforces and the game's integrity) */
enum { COMP_ORDER = 300 };   /* (after rollback, netplay and the fight test: it only writes rule bytes) */
static const u64 rule_copy[3] = {0x710530454cull, 0x7105309924ull, 0x710530f49cull};   /* 13.0.4's; game_addr() moves them */

static u64 copy_block(int i) { u64 r = game_addr(rule_copy[i]); return r ? r + CR_OFF : 0; }

/* The image on the three copies; a copy that differs is written again (the game loads the player's rule into them at boot and
 * when a ruleset is picked). The first few times, the rule the game had put there is logged, decoded: on 13.0.5 that is the
 * check that the copies and the field offsets are where this file says (a player's rule reads as one: sane time, stocks,
 * launch rate). */
static int said_game_rule;
static void comp_keep(void) {
    for (int i = 0; i < 3; i++) {
        u64 b = copy_block(i);
        if (!b || !memcmp(P(u8, b), CR_IMAGE, CR_LEN)) continue;
        if (said_game_rule < 6) {
            char t[240]; cr_describe(P(u8, b), t, sizeof t);
            int d = cr_first_diff(P(u8, b), CR_IMAGE);
            fprintf(stderr, "[competitive] the game's rule on copy %d (%#llx): %s; the competitive rule written over it (first difference at + 0x%x)\n",
                    i, (unsigned long long)(b - CR_OFF), t, CR_OFF + d);
            said_game_rule++;
        }
        memcpy(rt_writing(b, CR_LEN), CR_IMAGE, CR_LEN);
    }
}

/* the match block's rule header (a set-up's) */
static void comp_header(void) {
    u64 mb = GAME_ADDR(MATCH_BLOCK);
    if (ld8(mb + 5) != CR_MB_KIND) st8(mb + 5, (u8)CR_MB_KIND);
    if (ld32(mb + 0x48) != CR_MB_TIME) st32(mb + 0x48, CR_MB_TIME);
    if (ld32(mb + 0x4c) != CR_MB_STOCK) st32(mb + 0x4c, CR_MB_STOCK);
    if (ld32(mb + 0x54) != CR_MB_ITEMS) st32(mb + 0x54, CR_MB_ITEMS);
}

/* The stage: one of SSBU Arena's six, in its normal form (its competitive.c k_stages). The gathering may have picked any
 * stage; both games change it alike, before the battle reads it: a legal pick stays, another is drawn from the match's seed,
 * which the handshake has made the same on both. */
static const char *const STAGES[6] = {"battle_field", "battle_field_s", "end", "poke_stadium2", "animal_village", "animal_city"};
static const char *stage_now = "";
static u64 comp_hash40(const char *s) {
    u32 c = 0xffffffffu; size_t n = 0;
    for (; s[n]; n++) { c ^= (u8)s[n]; for (int k = 0; k < 8; k++) c = c >> 1 ^ (0xedb88320u & (0u - (c & 1))); }
    return (u64)n << 32 | (u32)~c;
}
u64 rb_match_seed(void);   /* (hle_rb_core.c) */
static void comp_stage(void) {
    u32 cur = ld32(GAME_ADDR(STAGE_CHOICE_INDEX)); if (cur >= 3) cur = 0;
    u64 sel = GAME_ADDR(STAGE_CHOICES) + 0x20ull * cur, was = ld64(sel), ids[6];
    u32 form = ld32(sel + 8); int at = -1;
    for (int k = 0; k < 6; k++) {
        char n[40]; snprintf(n, sizeof n, "ui_stage_%s", STAGES[k]);
        ids[k] = 0x6900000000000000ull | comp_hash40(n);
        if ((was & 0xffffffffffull) == (ids[k] & 0xffffffffffull)) at = k;
    }
    int legal = at >= 0;
    if (!legal) {
        u64 z = rb_match_seed() ^ 0x72616e6b65647374ull;
        z = (z ^ z >> 30) * 0xbf58476d1ce4e5b9ull; z = (z ^ z >> 27) * 0x94d049bb133111ebull; z ^= z >> 31;
        at = (int)(z % 6);
        st64(sel, ids[at]);
    }
    if (form) st32(sel + 8, 0);
    stage_now = STAGES[at];
    fprintf(stderr, "[competitive] stage: %016llx form %u -> %s, normal form%s\n", (unsigned long long)was, form, stage_now, legal ? " (a legal pick, kept)" : "");
}
const char *competitive_stage(void) { return stage_now; }   /* (net_ranked.c: the report) */
/* The stage block's own hazards flag, match block + 0x430: the Online match's set-up does not write it from the switch, and
 * copies a stage block again after the records (Arena 0.2.84), so it is kept at 0 from the set-up on. */
static int haz_writes;
static void comp_stage_hazards(const char *when) {
    u64 a = GAME_ADDR(MATCH_BLOCK) + 0x430;
    if (!ld8(a)) return;
    st8(a, 0);
    if (haz_writes++ < 20) fprintf(stderr, "[competitive] the stage's own hazards flag was on (%s): off\n", when);
}

static int played_pending;               /* a match was set up: its rule is hashed at its fight's start */
static volatile LONG played_have, played_hash;
static int set_ups;

/* Online matches only (the owner, 02/12): rollback's 1 on 1, the game's Online mode, a relay's or a Local Wireless room's
 * match. Offline ones (local Smash, Squad Strike, Tourney, training, 8 players) play the player's own rule, untouched.
 * Decided once per set-up, at player 1's record, by net_match_on() (hle_rb_core.c: the same "a networked match is set up
 * or under way" the picture shape and the match watch use). Rollback's own record hook runs first (order 150: it arms
 * net mode and agrees an Online match for this set-up), and the battle takes its copy of the rule only after the records,
 * so the rule is the competitive one before anything reads it. Both games of a networked match see one (both are set up
 * as one), so both decide alike; an offline match has no peer to differ from.
 * The player's own blocks are kept at the first online set-up and put back once the networked match is over (no fight,
 * and net_match_on() off: the results passed, the players gone) or when an offline match is set up, so the menus and
 * offline matches show and play the player's rule. Put back outside the fight only: a peer's copies then differ, but no
 * rollback runs any more. */
int net_match_on(void);   /* (hle_rb_core.c) */
static int comp_online;                  /* the match set up last is a networked one: the competitive rule is kept */
static u8 own_rule[3][CR_LEN];           /* the player's own blocks, from before the first write */
static void comp_own_back(const char *why) {
    for (int i = 0; i < 3; i++) { u64 b = copy_block(i); if (b) memcpy(rt_writing(b, CR_LEN), own_rule[i], CR_LEN); }
    comp_online = 0;
    char t[240]; cr_describe(own_rule[1], t, sizeof t);
    fprintf(stderr, "[competitive] %s: the player's own rule back on the three copies (copy 1: %s)\n", why, t);
}

/* the record builder (args: x0 the panel state, x1 the player): before it, the copies, the header and this player's panel;
 * after it, the copies and the header again (the builder is the game's: nothing it does is left to stand) */
static void comp_record_before(Cpu *c, const u64 args[8], void *ctx) {
    (void)c; (void)ctx;
    u64 st = args[0];
    int idx = (int)args[1];
    if (idx == 0) {
        u64 mb = GAME_ADDR(MATCH_BLOCK);
        if (!net_match_on()) {
            if (comp_online) comp_own_back("an offline match is set up");
            played_pending = 0;
            if (set_ups++ < 20)
                fprintf(stderr, "[competitive] match set-up: offline (not a networked match): the player's own rule (rule kind %u, time %u frames, %u stocks, items %u), nothing written\n",
                        ld8(mb + 5), ld32(mb + 0x48), ld32(mb + 0x4c), ld32(mb + 0x54));
            return;
        }
        if (!comp_online) {
            for (int i = 0; i < 3; i++) { u64 b = copy_block(i); if (b) memcpy(own_rule[i], P(u8, b), CR_LEN); }
            comp_online = 1;
        }
        if (set_ups++ < 20)
            fprintf(stderr, "[competitive] match set-up: a networked match: the header had rule kind %u, time %u frames, %u stocks, items %u: the competitive rule's written\n",
                    ld8(mb + 5), ld32(mb + 0x48), ld32(mb + 0x4c), ld32(mb + 0x54));
        played_pending = 1; InterlockedExchange(&played_have, 0);
        comp_stage();
    }
    if (!comp_online) return;
    comp_keep();
    comp_header();
    if (st) { st8(st + 5, (u8)CR_PANEL_KIND); st16(st + 8, (u16)CR_PANEL_TIME); st8(st + 0xa, (u8)CR_PANEL_STOCK); }
}
static void comp_record_after(Cpu *c, const u64 args[8], void *ctx) {
    (void)c; (void)args; (void)ctx;
    if (!comp_online) return;
    comp_keep();
    comp_header();
    comp_stage_hazards("the records");
}

/* the rule a match really plays, read back at its fight's start (read only) */
static void comp_played(void) {
    CrPlayed p; memset(&p, 0, sizeof p);
    for (int i = 0; i < 3; i++) { u64 b = copy_block(i); if (b) memcpy(p.copy[i], P(u8, b), CR_LEN); }
    u64 mb = GAME_ADDR(MATCH_BLOCK);
    p.mb_kind = ld8(mb + 5); p.mb_time = ld32(mb + 0x48); p.mb_stock = ld32(mb + 0x4c); p.mb_items = ld32(mb + 0x54);
    p.hazards = ld8(GAME_ADDR(STAGE_HAZARDS)); p.stage_haz = ld8(mb + 0x430);
    u32 h = cr_hash(&p);
    InterlockedExchange(&played_hash, (LONG)h); InterlockedExchange(&played_have, 1);
    char t[240]; cr_describe(p.copy[1], t, sizeof t);
    int same = !memcmp(p.copy[0], p.copy[1], CR_LEN) && !memcmp(p.copy[1], p.copy[2], CR_LEN);
    fprintf(stderr, "[competitive] fight start: rule hash %08x (the official %08x: %s); copy 1: %s%s; match block: kind %u, time %u frames, %u stocks, items %u; hazards switch %u, the stage's %u\n",
            h, CR_OFFICIAL_HASH, h == CR_OFFICIAL_HASH ? "the official rule" : "NOT the official rule", t, same ? "" : " (the three copies differ)",
            p.mb_kind, p.mb_time, p.mb_stock, p.mb_items, p.hazards, p.stage_haz);
}
/* the frame end: the rule kept while a networked match is on (its re-run frames too), nothing outside one */
static void comp_frame_end(Cpu *c, const u64 args[8], void *ctx) {
    (void)c; (void)args; (void)ctx;
    if (!comp_online) return;
    if (!game_fight_on() && !net_match_on()) { played_pending = 0; comp_own_back("the networked match is over"); return; }
    comp_keep();
    comp_stage_hazards(game_fight_on() ? "in the fight" : "a frame's end before the fight");
    u64 items = GAME_ADDR(MATCH_BLOCK) + 0x54;   /* (the item frequency, every frame as profile 1 did: items came out without it) */
    if (ld32(items) != CR_MB_ITEMS) st32(items, CR_MB_ITEMS);
    if (played_pending && game_fight_on()) { played_pending = 0; comp_played(); }
}

/* The hash of the rule the last match really played (cr_hash, read at its fight's start): 1 and *hash, or 0 when none was
 * taken (the profile off, or no fight yet since the last set-up). For a later result report to the server, as Arena's RH. */
int competitive_rule_last(uint32_t *hash) {
    if (!played_have) return 0;
    *hash = (uint32_t)played_hash;
    return 1;
}

int competitive_on(void) {
    static int on = -1;
    if (on < 0) on = setting_on(SSBU_COMPETITIVE);
    return on;
}
/* With the profile on, the mod and plugin loaders load nothing, for they all ask game_alone: the game's own files only, the player's mod
 * setup left on disk as it is for the next start without the flag. */
static void competitive_options(const void *none) {
    (void)none;
    if (competitive_on()) game_alone_set("competitive profile (SSBU_COMPETITIVE=1)");
}
ON_EVENT(EV_OPTIONS, 10, competitive_options)

/* The profile's integrity (folded into the hello's hash, rbn_rule_hash): FNV-1a 32 over
 *   - the build: the program's commit (tools/build_commit.py stamps it at every link). Not the program's bytes: every
 *     player builds the game on their own PC (their compiler, instruction set, mod hooks), so two good builds of one
 *     commit differ. Not the game library's commit either (logged only): an update that changes only the runtime keeps
 *     the library, with its older commit, when its objects are the same, so two players of one release can differ
 *     there with the same game. A build left unstamped (a developer's) is its program's bytes instead (4 MB, a few ms);
 *   - that no mod and no plugin runs: the mods' count and the code patches' switch as the loaders left them (0 and 0
 *     under the profile; the gates above, not this value, are what keeps mods out);
 *   - the game data actually read: hle_fs.c rt_romfs_arc_identity (data.arc's size, header, file table and 16 samples).
 * It stops two games on different builds or game data from pairing by accident. It proves nothing to a server: a
 * modified client can send any value (the server has to check the build and the result itself). */
const char *rt_build_commit(void);          /* (hle_build_commit.c) */
const char *rt_game_library_commit(void);   /* (hle_build_commit.c) */
int mods_running_count(void);               /* (hle_mod_switch.c) */
int rt_code_patches_on(void);               /* (hle_mod_switch.c) */
int rt_romfs_arc_identity(u64 *size, u64 *digest);   /* (hle_fs.c) */
static u32 comp_integrity(void) {
    LARGE_INTEGER f0, t0, t1; QueryPerformanceFrequency(&f0); QueryPerformanceCounter(&t0);
    u32 h = 0x811c9dc5u;
    const char *exe = rt_build_commit(), *lib = rt_game_library_commit();
    char build[120];
    if (exe) {
        h = cr_fnv(h, "commit", 6); h = cr_fnv(h, exe, 40);
        snprintf(build, sizeof build, "commit %.10s, game library %.10s", exe, lib ? lib : "not recorded");
    } else {
        h = cr_fnv(h, "unstamped", 9);
        u64 bytes = 0;
#ifdef _WIN32
        char path[MAX_PATH + 1];
        DWORD n = GetModuleFileNameA(NULL, path, MAX_PATH);
        FILE *f = n && n < MAX_PATH ? (path[n] = 0, fopen(path, "rb")) : NULL;
        if (f) {
            static u8 buf[1 << 16];
            size_t k;
            while ((k = fread(buf, 1, sizeof buf, f)) > 0) { h = cr_fnv(h, buf, k); bytes += k; }
            fclose(f);
        }
#endif
        snprintf(build, sizeof build, "no commit stamped: the program's %llu bytes", (unsigned long long)bytes);
    }
    int mods = mods_running_count(), patches = rt_code_patches_on();
    h = cr_fnv(h, "mods", 4); h = cr_fnv_u32(h, (u32)mods); h = cr_fnv_u32(h, (u32)patches);
    u64 size = 0, digest = 0;
    int data = rt_romfs_arc_identity(&size, &digest);
    h = cr_fnv(h, "data", 4);
    if (data) { h = cr_fnv(h, &size, sizeof size); h = cr_fnv(h, &digest, sizeof digest); }
    QueryPerformanceCounter(&t1);
    fprintf(stderr, "[competitive] integrity %08x: %s; %d mods, code patches %s; game data: %s%llu bytes of data.arc, identity %016llx (%.0f ms)\n",
            h, build, mods, patches ? "on" : "off", data ? "" : "NOT READ, ", (unsigned long long)size, (unsigned long long)digest,
            (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f0.QuadPart);
    return h;
}

static void competitive_start(const void *none) {
    (void)none;
    if (!competitive_on()) return;
    u32 hash = cr_profile_hash(COMP_PROFILE, CR_IMAGE, comp_integrity());
    rbn_rule_hash = hash ? hash : 1;   /* (the rollback handshake compares it, 0 is no rule: hle_rb_net.h) */
    char t[240]; cr_describe(CR_IMAGE, t, sizeof t);
    fprintf(stderr, "[competitive] SSBU_COMPETITIVE=1 (profile %d, hash %08x): every online match plays the competitive rule (offline ones the player's own): %s\n",
            COMP_PROFILE, rbn_rule_hash, t);
    frame_hook_add(FRAME_HOOK_RECORD, COMP_ORDER, comp_record_before, comp_record_after, NULL);
    frame_hook_add(FRAME_HOOK_END, COMP_ORDER, comp_frame_end, NULL, NULL);
}
ON_EVENT(EV_MODULES, 50, competitive_start)
