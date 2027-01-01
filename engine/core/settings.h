/* Settings files written back (hle_settings.c): settings.ini (through saved.h) and controllers.ini are changed in place, keeping
 * their comments and every line that is not changed, so the files stay what players edit by hand.
 *
 * Started with --online (Play SSBU.bat, tools/linux/play.sh), the game takes its netplay settings from
 * settings.ini itself (net_relay.c); SSBU_NET_*
 * variables still win. */
#pragma once
#include <stddef.h>

void settings_args(int argc, char **argv);   /* host.c's main, first: --online */
int settings_online(void);                   /* started with --online */

/* key = value in an ini file. section NULL: a flat file (display.ini), any line with the key.
 * Returns 1 when found (value copied, its comment after it dropped). */
int settings_ini_get(const char *path, const char *section, const char *key, char *out, int size);
/* Sets key = value in place (its comment after the value kept), or adds it at the end of its
 * section (made at the end of the file when missing). value NULL removes the key. The file is
 * replaced in one step (a .tmp written first). Returns 1 on success. */
int settings_ini_set(const char *path, const char *section, const char *key, const char *value);
/* The same with INI_WHOLE: all after the = is the value, no comment ends it (settings.ini: saved.h); INI_LAST: of a key that is there
 * twice the last, as display.ini was read. */
enum { INI_WHOLE = 1, INI_LAST = 2 };
int settings_ini_read(const char *path, const char *section, const char *key, char *out, int size, int how);
int settings_ini_write(const char *path, const char *section, const char *key, const char *value, int how);

/* The one-line files (server_region_auto.txt, and what settings.ini replaced): the first line that is neither empty nor a '#' comment, as
 * Play SSBU.bat reads it. write replaces that line (or adds it), keeping the comments. */
int settings_line_read(const char *path, char *out, int size);
int settings_line_write(const char *path, const char *line);

/* A whole file in one step, as the writes above (<file>.tmp first). Returns 1 on success. */
int settings_file_write(const char *path, const void *data, size_t size);

/* Starts the game again, with the same command line and folder, and ends this one. With
 * --online, the SSBU_NET_* variables are dropped first, so the files' new values count. */
void settings_restart(void);
/* The same, for a restart that no setting asked for: Host and Join, which the launcher says in the environment, are kept. Returns only when it could not. */
void settings_restart_as_is(void);
