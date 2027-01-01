/* The log (include/engine/log.h): one way out, and the last lines kept in memory. */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

#include "include/engine/log.h"
#include "include/engine/setting.h"

static const char *const TAGS[] = {
#define TAG(name, text, what) text,
#include "include/engine/log_tags.inc"
#undef TAG
};
signed char log_levels[LOG_TAGS] = {
#define TAG(name, text, what) LOG_INFO,
#include "include/engine/log_tags.inc"
#undef TAG
};

/* What this thread's last line was: the tag of a LOG_MORE, and whether it is written at all. */
static _Thread_local struct { short tag, muted; } last = {LOG_TAG_boot, 0};
static volatile LONG failing;

void log_failing(void) { failing = 1; }
void log_unsaid(void) { last.muted = 1; }

/* ---- the last lines, kept ---------------------------------------------------------------------------
 * A ring of what was written, piece by piece: 4 MB is some hours of a game (592 KB in half an hour of one). A piece never lies across the ring's
 * end; `bytes` 0 there says that the next one is at its beginning. */
#define RING (4u << 20)
typedef struct { unsigned bytes, ms; short tag; unsigned char begins, pad; unsigned text; } Piece;   /* then the text, and a 0 */
static _Alignas(8) char ring[RING];
static unsigned ring_first, ring_next, ring_count;
static SRWLOCK ring_lock = SRWLOCK_INIT;

static unsigned ring_after(unsigned at) {
    at += ((const Piece *)(ring + at))->bytes;
    return at + sizeof(Piece) > RING || !((const Piece *)(ring + at))->bytes ? 0 : at;
}
static void ring_drop(void) {
    if (!--ring_count) { ring_first = ring_next = 0; return; }
    ring_first = ring_after(ring_first);
}
static void keep(int tag, int begins, const char *text, size_t n) {
    if (n > RING / 8) n = RING / 8;
    unsigned need = (unsigned)(sizeof(Piece) + n + 1 + 7) & ~7u;
    SYSTEMTIME t;
    GetLocalTime(&t);
    if (failing) { if (!TryAcquireSRWLockExclusive(&ring_lock)) return; }   /* (the thread that failed may hold it) */
    else AcquireSRWLockExclusive(&ring_lock);
    if (ring_next + need > RING) {
        while (ring_count && ring_first >= ring_next) ring_drop();
        if (ring_next + sizeof(Piece) <= RING) ((Piece *)(ring + ring_next))->bytes = 0;
        if (ring_count) ring_next = 0;
    }
    while (ring_count && ring_first >= ring_next && ring_first < ring_next + need) ring_drop();
    Piece *p = (Piece *)(ring + ring_next);
    *p = (Piece){need, ((t.wHour * 60u + t.wMinute) * 60u + t.wSecond) * 1000u + t.wMilliseconds, (short)tag, (unsigned char)begins, 0, (unsigned)n};
    memcpy(p + 1, text, n);
    ((char *)(p + 1))[n] = 0;
    ring_next += need;
    ring_count++;
    ReleaseSRWLockExclusive(&ring_lock);
}

unsigned log_kept(const unsigned char wanted[LOG_TAGS], unsigned most, void (*line)(void *to, const char *text), void *to) {
    static char whole[4096];   /* (under the lock) */
    unsigned lines = 0;
    if (failing) { if (!TryAcquireSRWLockExclusive(&ring_lock)) return 0; }
    else AcquireSRWLockExclusive(&ring_lock);
    for (int pass = 0; pass < 2; pass++) {   /* (counted, then the last of them given) */
        unsigned at = ring_first, seen = 0;
        size_t n = 0;
        for (unsigned i = 0; i < ring_count; i++, at = i < ring_count ? ring_after(at) : 0) {
            const Piece *p = (const Piece *)(ring + at);
            if (wanted && !wanted[p->tag]) continue;
            const char *s = (const char *)(p + 1), *end = s + p->text;
            if (p->begins && n) { if (pass && seen + most >= lines) line(to, whole); seen++; n = 0; }   /* (one that never got its end) */
            while (s < end) {
                const char *e = memchr(s, '\n', (size_t)(end - s));
                size_t k = (size_t)((e ? e : end) - s);
                if (!n) n = (size_t)snprintf(whole, sizeof whole, "%02u:%02u:%02u.%03u ", p->ms / 3600000, p->ms / 60000 % 60, p->ms / 1000 % 60, p->ms % 1000);
                if (k > sizeof whole - 1 - n) k = sizeof whole - 1 - n;
                memcpy(whole + n, s, k);
                whole[n += k] = 0;
                if (!e) break;
                if (pass && seen + most >= lines) line(to, whole);
                seen++;
                n = 0;
                s = e + 1;
            }
        }
        if (n) { if (pass && seen + most >= lines) line(to, whole); seen++; }
        lines = seen;
    }
    ReleaseSRWLockExclusive(&ring_lock);
    return lines < most ? lines : most;
}

/* ---- a line ------------------------------------------------------------------------------------------ */
enum { WITH_TAG = 1, WITH_END = 2, GOES_ON = 4 };
static void say(int how, const char *fmt, va_list a) {
    char here[1024], *text = here;
    size_t k = 0;
    if (how & WITH_TAG) k = (size_t)snprintf(here, sizeof here, "[%s] ", TAGS[last.tag]);
    va_list again;
    va_copy(again, a);
    int n = vsnprintf(here + k, sizeof here - k, fmt, a);
    if (n < 0) n = 0;
    size_t len = k + (size_t)n;
    if (len + 2 > sizeof here) {   /* (longer than most: a guest thread's stack is no place for it) */
        char *more = failing ? NULL : malloc(len + 2);
        if (more) {
            memcpy(more, here, k);
            vsnprintf(more + k, len + 1 - k, fmt, again);
            text = more;
        } else len = sizeof here - 2;
    }
    va_end(again);
    if (how & WITH_END) text[len++] = '\n';
    text[len] = 0;
    fwrite(text, 1, len, stderr);   /* (unbuffered, one write: a line is in the file when this returns, and no other is inside it) */
    keep(last.tag, !(how & GOES_ON), text, len);
    if (text != here) free(text);
}
static int begins(int tag, int level) {
    last.tag = (short)tag;
    return !(last.muted = level > log_levels[tag]);
}

void log_line(int tag, int level, const char *fmt, ...) {
    va_list a;
    va_start(a, fmt);
    if (begins(tag, level)) say(WITH_TAG | WITH_END, fmt, a);
    va_end(a);
}
void log_part(int tag, int level, const char *fmt, ...) {
    va_list a;
    va_start(a, fmt);
    if (begins(tag, level)) say(WITH_TAG, fmt, a);
    va_end(a);
}
void log_bare(int tag, int level, const char *fmt, ...) {
    va_list a;
    va_start(a, fmt);
    if (begins(tag, level)) say(0, fmt, a);
    va_end(a);
}
void log_more(const char *fmt, ...) {
    va_list a;
    va_start(a, fmt);
    if (!last.muted) say(GOES_ON, fmt, a);
    va_end(a);
}

/* ---- SSBU_LOG_LEVELS: "warn", "rb=debug", "warn, rb=trace, net=info" -------------------------------------- */
static int level_named(const char *s, size_t n) {
    static const char *const names[] = {"error", "warn", "info", "debug", "trace"};
    for (int i = 0; i < 5; i++) if (strlen(names[i]) == n && !strncmp(names[i], s, n)) return i;
    return -1;
}
void log_start(void) {
    const char *s = setting(SSBU_LOG_LEVELS);
    while (s && *s) {
        s += strspn(s, ", ");
        size_t n = strcspn(s, ","), t = strcspn(s, "=,");
        if (!n) continue;
        size_t v = n > t ? t + 1 : 0, vn = n - v;
        while (vn && s[v + vn - 1] == ' ') vn--;
        int level = level_named(s + v, vn), found = 0;
        for (int i = 0; level >= 0 && i < LOG_TAGS; i++)
            if (!v || (strlen(TAGS[i]) == t && !strncmp(TAGS[i], s, t))) { log_levels[i] = (signed char)level; found = 1; }
        if (!found) LOG_W(settings, "SSBU_LOG_LEVELS: \"%.*s\" is no level, or no tag and its level (error, warn, info, debug, trace; rb=debug)", (int)n, s);
        s += n;
    }
}
