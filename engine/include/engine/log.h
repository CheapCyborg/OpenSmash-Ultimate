/* The engine's log: the one way to say something. A line is a level, a tag of log_tags.inc, and what printf would take.
 *
 *     LOG_I(rb, "%d frames run again", n);        "[rb] 7 frames run again", with its end of line
 *     LOG_W(config, "cannot write %s", path);     something went wrong, and the game goes on
 *     LOG_E(boot, ...);                           ... and it does not
 *     LOG_D, LOG_T                                what only its developer wants: not written unless SSBU_LOG_LEVELS asks for it
 *
 *     LOG_PART(fs, "%u files:", n);               a line that is not at its end yet ...
 *     LOG_MORE(" %s", name); LOG_MORE("\n");      ... its rest, or lines below it. Written or not as the thread's last line was
 *     LOG_BARE(display, "display: ...");          a line without its tag in front: words that were there before the tags, and are read
 *
 * All of it goes to one place, in its order: standard error, which the launcher puts in play.log, and the memory of the last lines
 * (log_kept), which a report takes them from. A tag without a row does not compile, and nothing else in the engine prints
 * (tools/repo/log.py, run by the tests). The tests and the app read lines by their words: changing one is changing what they look for.
 *
 * Any thread, also before main, and in a crash handler after log_failing(). Here and not in core/, because platform/ speaks too. Not
 * part of the game library's interface. */
#pragma once

enum { LOG_ERROR, LOG_WARN, LOG_INFO, LOG_DEBUG, LOG_TRACE };
enum {
#define TAG(name, text, what) LOG_TAG_##name,
#include "log_tags.inc"
#undef TAG
    LOG_TAGS
};

#ifdef __cplusplus
extern "C" {
#endif
#define LOG_LIKE_PRINTF(at) __attribute__((format(printf, at, at + 1)))

extern signed char log_levels[LOG_TAGS];   /* the last level each tag writes */
void log_line(int tag, int level, const char *fmt, ...) LOG_LIKE_PRINTF(3);
void log_part(int tag, int level, const char *fmt, ...) LOG_LIKE_PRINTF(3);
void log_bare(int tag, int level, const char *fmt, ...) LOG_LIKE_PRINTF(3);
void log_more(const char *fmt, ...) LOG_LIKE_PRINTF(1);

void log_unsaid(void);    /* (a line not written: what goes on with it is not either) */
void log_start(void);     /* SSBU_LOG_LEVELS read: until then every tag writes LOG_INFO */
void log_failing(void);   /* a crash is being reported: no lock is waited for and no memory asked for from here on */

/* The last lines of the tags that `wanted` has a 1 for (NULL: of all), oldest first, each "12:34:56.789 [tag] ..." without its end. No
 * more than most of them; how many there were. `line` must not speak in the log itself. */
unsigned log_kept(const unsigned char wanted[LOG_TAGS], unsigned most, void (*line)(void *to, const char *text), void *to);
#ifdef __cplusplus
}
#endif

#ifdef LOG_ALONE   /* a part of the engine compiled by itself, without log.c (the tests): the words, and no more */
#include <stdarg.h>
#include <stdio.h>
static const char *const log_alone_tags[] = {
#define TAG(name, text, what) text,
#include "log_tags.inc"
#undef TAG
};
static inline void log_alone(int tag, int end, const char *fmt, ...) {
    char text[4096];   /* (one write: threads' lines stay whole) */
    int k = tag >= 0 ? snprintf(text, sizeof text, "[%s] ", log_alone_tags[tag]) : 0, n;
    va_list a;
    va_start(a, fmt);
    n = vsnprintf(text + k, sizeof text - 1 - (size_t)k, fmt, a);
    va_end(a);
    if (n < 0) n = 0;
    n = k + n > (int)sizeof text - 2 ? (int)sizeof text - 2 : k + n;
    if (end) text[n++] = '\n';
    fwrite(text, 1, (size_t)n, stderr);
}
#define log_line(tag, level, ...) log_alone(tag, 1, __VA_ARGS__)
#define log_part(tag, level, ...) log_alone(tag, 0, __VA_ARGS__)
#define log_bare(tag, level, ...) log_alone(-1, 0, __VA_ARGS__)
#define log_more(...) log_alone(-1, 0, __VA_ARGS__)
#define log_unsaid() ((void)0)
#define log_failing() ((void)0)
#define LOG_ON(tag, level) ((level) <= LOG_INFO)
#else
#define LOG_ON(tag, level) ((level) <= log_levels[LOG_TAG_##tag])   /* for what is only worked out to be said */
#endif
#define LOG_AT(tag, level, ...) (LOG_ON(tag, level) ? log_line(LOG_TAG_##tag, level, __VA_ARGS__) : log_unsaid())
#define LOG_E(tag, ...) LOG_AT(tag, LOG_ERROR, __VA_ARGS__)
#define LOG_W(tag, ...) LOG_AT(tag, LOG_WARN, __VA_ARGS__)
#define LOG_I(tag, ...) LOG_AT(tag, LOG_INFO, __VA_ARGS__)
#define LOG_D(tag, ...) LOG_AT(tag, LOG_DEBUG, __VA_ARGS__)
#define LOG_T(tag, ...) LOG_AT(tag, LOG_TRACE, __VA_ARGS__)
#define LOG_PART(tag, ...) log_part(LOG_TAG_##tag, LOG_INFO, __VA_ARGS__)
#define LOG_BARE(tag, ...) log_bare(LOG_TAG_##tag, LOG_INFO, __VA_ARGS__)
#define LOG_MORE(...) log_more(__VA_ARGS__)
