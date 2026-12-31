/* The events (engine/core/events.h, events.c) with made-up subscribers: nobody listening, the order they run in, what each one is given,
 * the same one twice, one added while its event is raised, ON_EVENT before main, and subscribing from several threads during raises.
 * Prints "<n> checks, 0 failed" and exits 0 when every check passes (tests/test_engine_events.py). */
#include <stdio.h>
#include "../../engine/core/events.c"

static int failures, checks;
#define CHECK(cond, ...) do { checks++; if (!(cond)) { failures++; printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static char trace[64];
static const void *given[8];
static void say(char c, const void *what) { size_t n = strlen(trace); given[n & 7] = what; if (n + 1 < sizeof trace) { trace[n] = c; trace[n + 1] = 0; } }
static void a(const void *what) { say('a', what); }
static void b(const void *what) { say('b', what); }
static void c(const void *what) { say('c', what); }
static void late(const void *what) { say('L', what); }
static Subscriber late_one = {50, late};
static void adds(const void *what) { say('+', what); event_subscribe(EV_ROOM, &late_one); }

/* Before main: two, the higher order first in the file. */
static int before_main[2], before_n;
static void second(const void *what) { (void)what; before_main[before_n++ & 1] = 2; }
ON_EVENT(EV_START, 20, second)
static void first(const void *what) { (void)what; before_main[before_n++ & 1] = 1; }
ON_EVENT(EV_START, 10, first)

/* Several threads. */
#define THREADS 4
#define EACH 200
static volatile LONG heard;
static void count(const void *what) { (void)what; InterlockedIncrement(&heard); }
static Subscriber many[THREADS][EACH];
static volatile LONG adding_now = THREADS;
static DWORD WINAPI adder(LPVOID arg) {
    Subscriber *mine = many[(size_t)arg];
    for (int i = 0; i < EACH; i++) { mine[i] = (Subscriber){i * 7 % 50, count}; event_subscribe(EV_PICTURE_SHOWN, &mine[i]); }
    InterlockedDecrement(&adding_now);
    return 0;
}

int main(void) {
    event_raise(EV_MODULES, NULL);
    CHECK(!trace[0], "nobody listens: nothing runs");

    static Subscriber sb = {20, b}, sa = {10, a}, sc = {20, c};
    event_subscribe(EV_MODULES, &sb); event_subscribe(EV_MODULES, &sa); event_subscribe(EV_MODULES, &sc);
    int what = 7;
    event_raise(EV_MODULES, &what);
    CHECK(!strcmp(trace, "abc"), "the lowest order first, then as they came (%s)", trace);
    CHECK(given[0] == &what && given[1] == &what && given[2] == &what, "each is given what was raised");
    trace[0] = 0; event_raise(EV_GAME_LOADED, &what);
    CHECK(!trace[0], "another event is not theirs");
    event_subscribe(EV_MODULES, &sa); event_subscribe(EV_MODULES, &sc);
    event_raise(EV_MODULES, NULL);
    CHECK(!strcmp(trace, "abc") && !given[0], "the same one twice counts once (%s)", trace);
    event_subscribe(EVENTS, &(Subscriber){1, a}); event_subscribe(EV_START, &(Subscriber){1, NULL}); event_subscribe(EV_START, NULL);

    static Subscriber plus = {30, adds};
    event_subscribe(EV_ROOM, &plus);
    trace[0] = 0; event_raise(EV_ROOM, NULL);
    CHECK(!strcmp(trace, "+L"), "one added behind the one that runs is met by the same raise (%s)", trace);
    trace[0] = 0; event_raise(EV_ROOM, NULL);
    CHECK(!strcmp(trace, "+L"), "and once by the next (%s)", trace);

    event_raise(EV_START, NULL);
    CHECK(before_n == 2 && before_main[0] == 1 && before_main[1] == 2, "ON_EVENT: there before main, in order whatever the file says first");

    HANDLE t[THREADS];
    for (size_t i = 0; i < THREADS; i++) t[i] = CreateThread(NULL, 0, adder, (LPVOID)i, 0, NULL);
    while (adding_now) event_raise(EV_PICTURE_SHOWN, NULL);
    for (int i = 0; i < THREADS; i++) { WaitForSingleObject(t[i], INFINITE); CloseHandle(t[i]); }
    InterlockedExchange(&heard, 0);
    event_raise(EV_PICTURE_SHOWN, NULL);
    CHECK(heard == THREADS * EACH, "%d subscribers from %d threads during raises: none is lost (%ld)", THREADS * EACH, THREADS, (long)heard);
    int sorted = 1;
    for (Subscriber *s = lists[EV_PICTURE_SHOWN]; s && s->next; s = s->next) sorted &= s->order <= s->next->order;
    CHECK(sorted, "and the list is in order");

    printf("%d checks, %d failed\n", checks, failures);
    return failures != 0;
}
