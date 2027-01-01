/* The engine's switches, by name: SSBU_* in the environment, each a row of settings.inc.
 *
 *     static int on = -1;
 *     if (on < 0) on = setting_on(SSBU_RB_SM);            a FLAG: its default is in the table
 *     int limit = setting_number(SSBU_RB_PENDING_MAX);    a NUMBER: the same
 *     const char *folder = setting(SSBU_CAPTURE);         any row, as it is written (NULL: not set)
 *
 * A name without a row does not compile, and nothing else in the engine asks the environment for one (tools/repo/settings.py, run by
 * the tests, which also writes docs/reference/settings.md). What a player's settings.ini holds is in the table too; core/saved.h
 * reads and writes it.
 *
 * A read looks at the environment each time: keep the answer where it is asked for every frame. Here and not in core/, because
 * platform/ asks too. Not part of the game library's interface. */
#pragma once
#include <stdlib.h>

enum {
#define FLAG(name, otherwise, scope, text) SETTING_##name,
#define NUMBER(name, otherwise, scope, text) SETTING_##name,
#define WORDS(name, scope, text) SETTING_##name,
#define SAVED(section, key, file, old, env, values, otherwise, apply, text)
#define KEPT(file, key, env, values, otherwise, apply, text)
#include "settings.inc"
#undef FLAG
#undef NUMBER
#undef WORDS
    SETTINGS
};
enum {   /* (only the kind asked for has the name: a number read as a flag does not compile) */
#define FLAG(name, otherwise, scope, text) SETTING_FLAG_##name = otherwise,
#define NUMBER(name, otherwise, scope, text) SETTING_NUMBER_##name = otherwise,
#define WORDS(name, scope, text)
#include "settings.inc"
#undef FLAG
#undef NUMBER
#undef WORDS
#undef SAVED
#undef KEPT
    SETTING_KINDS_END
};

static inline const char *setting_named(const char *name) { return getenv(name); }   /* (name: SETTING_NAME's, handed on by a helper) */
static inline int setting_flag(const char *v, int otherwise) { return otherwise ? !(v && *v == '0') : v && *v == '1'; }
static inline int setting_int(const char *v, int otherwise) { return v && *v ? atoi(v) : otherwise; }

#define SETTING_NAME(name) ((void)SETTING_##name, #name)
#define setting(name) setting_named(SETTING_NAME(name))
#define setting_on(name) setting_flag(getenv(#name), SETTING_FLAG_##name)            /* on by default: all but 0; off by default: only 1 */
#define setting_number(name) setting_int(getenv(#name), SETTING_NUMBER_##name)

/* The names in the environment that begin as ours do and are no row, each once in the log, with the nearest one that is. */
void settings_say_unknown(void);
