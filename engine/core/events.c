/* The events' lists (events.h). A list only grows, and a subscriber is whole before it is linked in, so raising takes no lock: a raise
 * already on its way may or may not meet one that is added meanwhile, and meets every other. */
#include "core/events.h"
#include "core/host.h"

static Subscriber *lists[EVENTS];
static SRWLOCK adding = SRWLOCK_INIT;

void event_subscribe(Event event, Subscriber *s) {
    if ((unsigned)event >= EVENTS || !s || !s->fn) return;
    AcquireSRWLockExclusive(&adding);
    Subscriber **at = NULL;
    int there = 0;
    for (Subscriber **p = &lists[event];; p = &(*p)->next) {
        if (*p == s) there = 1;
        if (!at && (!*p || (*p)->order > s->order)) at = p;   /* (after those of its order) */
        if (!*p) break;
    }
    if (!there) {
        s->next = *at;
        __atomic_store_n(at, s, __ATOMIC_RELEASE);
    }
    ReleaseSRWLockExclusive(&adding);
}

void event_raise(Event event, const void *what) {
    for (Subscriber *s = __atomic_load_n(&lists[event], __ATOMIC_ACQUIRE); s; s = __atomic_load_n(&s->next, __ATOMIC_ACQUIRE)) s->fn(what);
}
