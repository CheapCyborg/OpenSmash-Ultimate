/* The stages of the program's start, and its one end.
 *
 * The program starts through the stages of one list (core/host.c STAGES), in its order. rt_exit ends it: the stages that were started
 * are stopped in reverse, and the process ends with the code. The guest's threads run on meanwhile - nothing can stop them - so a
 * stop only saves, says and gives back what outlives the process; the system takes the rest.
 *
 * tools/repo/exits.py checks that nothing else ends the program; tools/repo/exits.txt has the exceptions. */
#pragma once

/* What the exit codes say. The launchers read them (OpenSmash.Core/ExitCodeReport.cs), and tools/skyline.py, tools/shader_aot.py. The
 * shader pass (SSBU_VK_WARM_ONLY) has its own 3 and 4: gfx/vk/gpu_vk.c. */
enum {
    RT_EXIT_OK = 0,
    RT_EXIT_PROBE_FAILED = 1,   /* the plugins' check found one that does not load */
    RT_EXIT_USAGE = 2,          /* the command line, or a test switch, cannot be read */
    RT_EXIT_STOPPED = 3,        /* it stopped itself and said why, in the log and in reports/stopped_*.txt (rt_fatal) */
    RT_EXIT_NO_START = 4,       /* the game library is missing or another version's; a competitive match that cannot be agreed on */
    RT_EXIT_CRASHED = 5,        /* the crash handler's, and a processor that is too old */
    RT_EXIT_CRASHED_TWICE = 6,  /* a crash while one was reported */
};

typedef struct RtStage {
    const char *name;
    int (*start)(void);     /* 0, or the code the program ends with */
    void (*stop)(void);     /* or 0 */
    unsigned stop_ms;       /* how long the stop is waited for; then it is left, and the next one's turn comes */
    int after_failure;      /* stopped also when the program ends by a failure (rt_exit_failed): it takes no lock of the game's or the picture's */
} RtStage;

void rt_stages_start(const RtStage *stages, int count);   /* returns when all have started */

/* Ends the program: the stages stopped, `reason` in the log ("[exit] ..."), the process's exit code. Any thread may call it; the first
 * call counts and the others never return. */
_Noreturn void rt_exit(int code, const char *reason);
/* The same after a failure: whatever failed may hold any lock, so only the stages marked after_failure are stopped. */
_Noreturn void rt_exit_failed(int code, const char *reason);
/* The stages stopped, but the process goes on: for a caller that puts another program in its place (exec), and calls rt_exit if that fails. */
void rt_stages_stop(const char *reason);
