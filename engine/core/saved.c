/* config/settings.ini (saved.h). */
#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "core/config_folder.h"
#include "core/host.h"
#include "core/saved.h"
#include "core/settings.h"
#include "include/engine/setting.h"

#ifdef _WIN32
#define SEP "\\"
#else
#define SEP "/"
#endif

static const struct { const char *section, *key, *file, *old, *otherwise; } ROWS[] = {   /* (old "": the old file is one line) */
#define FLAG(name, otherwise, scope, text)
#define NUMBER(name, otherwise, scope, text)
#define WORDS(name, scope, text)
#define SAVED(section, key, file, old, env, values, otherwise, apply, text) {#section, #key, file, old, otherwise},
#define KEPT(file, key, env, values, otherwise, apply, text)
#include "include/engine/settings.inc"
#undef FLAG
#undef NUMBER
#undef WORDS
#undef SAVED
#undef KEPT
};
static const char OWN_LOBBY[] = "online_server.txt";   /* (in the port's folder: the one a download comes with, which an update may change) */
static const char HEAD[] =
    "; What you set in OpenSmash: the launcher and the game's menu (Esc) write it, and you can.\n"
    "; A setting that is not here is the game's default. All of them: docs/reference/settings.md\n"
    "; A comment needs a line of its own.\n";

static int is_file(const char *path) {
    DWORD a = GetFileAttributesA(path);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

static const char *display_of_a_test(int row) {   /* SSBU_DISPLAY: a display.ini of its own */
    const char *env = strcmp(ROWS[row].file, "display.ini") ? NULL : setting(SSBU_DISPLAY);
    return env && *env ? env : NULL;
}

/* As it was before settings.ini. in_config: only a file that is in config/. */
static int old_get(int row, char *out, int size, int in_config) {
    char path[80];
    const char *file = ROWS[row].file;
    snprintf(path, sizeof path, "config" SEP "%s", file);
    if (!is_file(path)) {
        if (in_config || !strcmp(file, OWN_LOBBY) || is_file("config" SEP "version.ini")) {   /* (config/ made: what is beside it does not count) */ out[0] = 0; return 0; }
        snprintf(path, sizeof path, "%s", file);
    }
    if (!ROWS[row].old[0]) return settings_line_read(path, out, size);
    if (strcmp(file, "display.ini")) return settings_ini_get(path, "opensmash", ROWS[row].old, out, size);
    if (!settings_ini_read(path, NULL, ROWS[row].old, out, size, INI_LAST)) return 0;
    /* (#429: a launcher of the v0.3.0 alphas wrote renderer = d3d11 at every Play; renderer_menu was the menu's own choice then) */
    char chosen[64];
    if (row == SAVED_display_renderer && !_stricmp(out, "d3d11") && settings_ini_read(path, NULL, "renderer_menu", chosen, sizeof chosen, INI_LAST) && chosen[0])
        snprintf(out, (size_t)size, "%s", chosen);
    return 1;
}

int saved_get(enum Saved s, char *out, int size) {
    if (size > 0) out[0] = 0;
    if ((unsigned)s >= SAVED_SETTINGS || size < 1) return 0;
    const char *test = display_of_a_test(s), *path;
    if (test) return settings_ini_read(test, NULL, ROWS[s].old, out, size, INI_LAST);
    path = config_path(CONFIG_SETTINGS);
    if (is_file(path) ? settings_ini_read(path, ROWS[s].section, ROWS[s].key, out, size, INI_WHOLE) : old_get(s, out, size, 0)) return 1;
    return s == SAVED_online_server && settings_line_read(OWN_LOBBY, out, size);
}

int saved_set(enum Saved s, const char *value) {
    if ((unsigned)s >= SAVED_SETTINGS) return 0;
    const char *test = display_of_a_test(s), *path;
    if (test) return settings_ini_set(test, NULL, ROWS[s].old, value);
    path = config_path(CONFIG_SETTINGS);
    if (!is_file(path)) saved_carry_over(path);   /* (it could not be written at the start: a file of this one setting would hide the old ones) */
    return is_file(path) && settings_ini_write(path, ROWS[s].section, ROWS[s].key, value, INI_WHOLE);
}

void saved_carry_over(const char *path) {
    enum { SIZE = 32768 };
    char v[512], there[512], *text = malloc(SIZE);
    const char *section = "";
    int n = 0, count = 0, fresh = !is_file(path), ok = text != NULL;
    if (!ok) return;
#ifdef _WIN32
#define NL "\r\n"
    for (const char *p = HEAD; *p; p++) { if (*p == '\n') text[n++] = '\r'; text[n++] = *p; }
#else
#define NL "\n"
    n = snprintf(text, SIZE, "%s", HEAD);
#endif
    for (int i = 0; i < SAVED_SETTINGS && ok; i++) {
        if (!old_get(i, v, sizeof v, !fresh) || !v[0]) continue;
        if (!strcmp(ROWS[i].file, "display.ini") && !_stricmp(v, ROWS[i].otherwise)) continue;   /* (the game wrote that file with every default in it) */
        if (!fresh) {   /* (settings.ini was there first, the launcher's: what it says stands) */
            if (settings_ini_read(path, ROWS[i].section, ROWS[i].key, there, sizeof there, INI_WHOLE)) continue;
            ok = settings_ini_write(path, ROWS[i].section, ROWS[i].key, v, INI_WHOLE);
        } else {
            if (strcmp(section, ROWS[i].section)) n += snprintf(text + n, (size_t)(SIZE - n), NL "[%s]" NL, section = ROWS[i].section);
            n += snprintf(text + n, (size_t)(SIZE - n), "%s = %s" NL, ROWS[i].key, v);
            ok = n < SIZE - 1024;
        }
        count++;
    }
    if (fresh && ok) ok = settings_file_write(path, text, (size_t)n);
    free(text);
    if (!ok) {
        fprintf(stderr, "[config] cannot write %s: the settings are read from the old files\n", path);
        return;
    }
    if (count) fprintf(stderr, "[config] %s: %d setting%s carried over from the files before it\n", path, count, count == 1 ? "" : "s");
    for (int i = 0; i < SAVED_SETTINGS; i++) {   /* (launcher.ini is the launcher's: it stays) */
        char from[80], to[80];
        snprintf(from, sizeof from, "config" SEP "%s", ROWS[i].file);
        if (!strcmp(ROWS[i].file, "launcher.ini") || !is_file(from)) continue;
        snprintf(to, sizeof to, "config" SEP "old" SEP "%s", ROWS[i].file);
        CreateDirectoryA("config" SEP "old", NULL);
        if (!MoveFileExA(from, to, MOVEFILE_REPLACE_EXISTING)) fprintf(stderr, "[config] %s stays beside settings.ini and is not read any more\n", from);
    }
}
