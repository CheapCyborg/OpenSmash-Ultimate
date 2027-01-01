/* Between the start and the loader (core/host.c) and the crash reports (diag/crash.c): what each asks of the other. */
#pragma once
#include "core/host.h"

/* ---- diag/crash.c ---- */
int start_crash_reports(void);                         /* the stage "crash reports": the handlers are in place when it returns */
#ifdef _WIN32
int write_dump_main(char **argv);                      /* ssbu --write-dump: the second process, which writes the minidump */
#endif

/* ---- core/host.c ---- */
extern const char *rt_phase;                           /* what the start is at, for a report's first line */
u64 rt_guest_of(u64 pc);                               /* the guest function that holds a host code address, or 0 */
u64 rt_guest_of_frame(u64 frame, int is_pc);           /* the same of a backtrace's frame */
#if defined(SSBU_STORE_MARKS) && defined(_WIN32)
LONG WINAPI rt_marks_fault(EXCEPTION_POINTERS *e);     /* the store marks' table gets its memory at the first touch: no crash */
#endif
