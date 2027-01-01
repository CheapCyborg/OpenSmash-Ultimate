/* What the player set: config/settings.ini, one line for each SAVED row of include/engine/settings.inc.
 *
 *     char v[16];
 *     int on = saved_get(SAVED_display_overlay, v, sizeof v) && atoi(v);
 *     saved_set(SAVED_display_overlay, "1");
 *
 * The file holds only what was set: a setting that is not there is the game's default. The launcher writes it too (OpenSmash.Core/SavedSettings.cs),
 * and players do by hand: every line that is not changed stays, comments included. A comment has a line of its own; all after the = is the value.
 *
 * Before settings.ini each setting had its place in display.ini or in a file of one line. hle_config.c carries those over once
 * and puts them away in config/old. Until that worked (a folder that cannot be written), they are still read where they are. */
#pragma once

enum Saved {
#define FLAG(name, otherwise, scope, text)
#define NUMBER(name, otherwise, scope, text)
#define WORDS(name, scope, text)
#define SAVED(section, key, file, old, env, values, otherwise, apply, text) SAVED_##section##_##key,
#define KEPT(file, key, env, values, otherwise, apply, text)
#include "include/engine/settings.inc"
#undef FLAG
#undef NUMBER
#undef WORDS
#undef SAVED
#undef KEPT
    SAVED_SETTINGS
};

/* 1: set, the value into out; 0: not set, out is empty. Reads the file each time: keep the answer where it is asked for every frame. */
int saved_get(enum Saved setting, char *out, int size);
/* value NULL: not set any more. Returns 1 when written. */
int saved_set(enum Saved setting, const char *value);
/* What the old files say and settings.ini does not, into it; then the old files into config/old. hle_config.c, once at the start. */
void saved_carry_over(const char *settings_ini);
