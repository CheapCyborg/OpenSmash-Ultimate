/* A switch that is written wrong does nothing, and nothing said so: the log does now (setting.h, settings_say_unknown). */
#include <stdio.h>
#include <string.h>

#include "include/engine/log.h"
#include "include/engine/setting.h"

#ifdef __APPLE__
#include <crt_externs.h>
#define ENVIRONMENT (*_NSGetEnviron())
#elif defined _WIN32 && !defined __linux__
#define ENVIRONMENT _environ
#else
extern char **environ;
#define ENVIRONMENT environ
#endif

static const char *const NAMES[] = {
#define FLAG(name, otherwise, scope, text) #name,
#define NUMBER(name, otherwise, scope, text) #name,
#define WORDS(name, scope, text) #name,
#define SAVED(section, key, file, old, env, values, otherwise, apply, text)
#define KEPT(file, key, env, values, otherwise, apply, text)
#include "include/engine/settings.inc"
};

/* How many letters are added, left out or changed between the two, no more than most (else most + 1). */
static int apart(const char *a, size_t n, const char *b, int most) {
    size_t m = strlen(b);
    int row[80];
    if (m + 1 > sizeof row / sizeof *row || (n > m ? n - m : m - n) > (size_t)most) return most + 1;
    for (size_t j = 0; j <= m; j++) row[j] = (int)j;
    for (size_t i = 1; i <= n; i++) {
        int before = row[0];
        row[0] = (int)i;
        for (size_t j = 1; j <= m; j++) {
            int here = before + (a[i - 1] != b[j - 1]);
            before = row[j];
            if (row[j] + 1 < here) here = row[j] + 1;
            if (row[j - 1] + 1 < here) here = row[j - 1] + 1;
            row[j] = here;
        }
    }
    return row[m];
}

void settings_say_unknown(void) {
    char **all = ENVIRONMENT;
    for (; all && *all; all++) {
        const char *end = strchr(*all, '=');
        if (strncmp(*all, "SSBU_", 5) || !end) continue;
        size_t n = (size_t)(end - *all);
        int best = 3;
        const char *near = NULL;
        for (size_t i = 0; i < sizeof NAMES / sizeof *NAMES && best; i++) {
            int d = apart(*all, n, NAMES[i], 2);
            if (d < best) { best = d; near = NAMES[i]; }
        }
        if (best && near) LOG_I(settings, "%.*s is no setting of the game: is %s meant?", (int)n, *all, near);
        else if (best) LOG_I(settings, "%.*s is no setting of the game (the launcher and the tools have some of their own)", (int)n, *all);
    }
}
