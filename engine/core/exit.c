/* The stages of the program's start, and its one end (core/exit.h). */
#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <stdio.h>

#include "core/exit.h"

static const RtStage *stages;
static volatile LONG started;   /* (how many of them) */
static volatile LONG ending;    /* (the thread that ends the program; 0: none) */
static int failed;

void rt_stages_start(const RtStage *list, int count) {
    stages = list;
    for (int i = 0; i < count; i++) {
        InterlockedExchange(&started, i + 1);   /* (first: a stage that ends the program half started is stopped too) */
        int code = list[i].start ? list[i].start() : 0;
        if (!code) continue;
        char why[96];
        snprintf(why, sizeof why, "the start failed (%s)", list[i].name);
        rt_exit(code, why);
    }
}

/* ---- the stop ----------------------------------------------------------------------------------------
 * The stops run on the thread that ends the program, as each way out did it before: it may hold locks they need. A second thread
 * looks at the time. When a stop takes longer than its stage says, that thread stops the others and ends the program. */
#define STAGES_MAX 32
static struct { HANDLE done; volatile LONG taken; } stops[STAGES_MAX];   /* (taken: 1 its stop came back in time, 2 it did not) */
static int end_code, end_process;

static _Noreturn void end_now(void) { ExitProcess((UINT)end_code); }

static void stop_from(int i);
static DWORD WINAPI stop_watch(void *at) {
    int i = (int)(INT_PTR)at;
    if (WaitForSingleObject(stops[i].done, stages[i].stop_ms) != WAIT_TIMEOUT || InterlockedCompareExchange(&stops[i].taken, 2, 0)) return 0;
    fprintf(stderr, "[exit] %s: not stopped after %.1f s, left as it is\n", stages[i].name, stages[i].stop_ms / 1000.0);
    stop_from(i - 1);
    end_now();
}
static void stop_from(int i) {
    for (; i >= 0; i--) {
        if (!stages[i].stop || (failed && !stages[i].after_failure)) continue;
        stops[i].done = CreateEventW(NULL, TRUE, FALSE, NULL);
        HANDLE watch = stops[i].done ? CreateThread(NULL, 0, stop_watch, (void *)(INT_PTR)i, 0, NULL) : NULL;
        if (watch) CloseHandle(watch);
        stages[i].stop();
        if (InterlockedCompareExchange(&stops[i].taken, 1, 0)) for (;;) Sleep(INFINITE);   /* (too late: the watch has gone on, and ends the program) */
        if (stops[i].done) SetEvent(stops[i].done);
    }
}

/* 1: this thread ends the program. Another one's call does not return; the same thread's again (after rt_stages_stop) is 0. */
static int first_to_end(void) {
    LONG me = (LONG)GetCurrentThreadId(), was = InterlockedCompareExchange(&ending, me, 0);
    if (was && was != me) for (;;) Sleep(INFINITE);
    return !was;
}
static _Noreturn void end(int code, const char *reason, int by_failure) {
    int first = first_to_end();
    fprintf(stderr, "[exit] code %d: %s\n", code, reason);
    end_code = code;
    if (first) {
        failed = by_failure;
        stop_from((int)started - 1);
    }
    end_now();
}
void rt_exit(int code, const char *reason) { end(code, reason, 0); }
void rt_exit_failed(int code, const char *reason) { end(code, reason, 1); }
void rt_stages_stop(const char *reason) {
    if (!first_to_end()) return;
    fprintf(stderr, "[exit] %s\n", reason);
    stop_from((int)started - 1);
}
