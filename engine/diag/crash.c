/* Crash reports (core/crash.h): what a fault of the game or the engine leaves behind, in the log and in reports\<kind>_<time>.txt, with a
 * minidump on Windows; the walks of a stack that they, the freeze report and the [status] lines read; and the last words of a program that
 * ends with no fault to take. Windows' handlers come first, then those of Linux and macOS. */
#define _CRT_SECURE_NO_WARNINGS
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

#include "include/engine/log.h"
#include "include/engine/setting.h"
#include "core/crash.h"
#include "core/exit.h"
#include "core/host.h"
#include "core/frame_hooks.h"
#ifdef _WIN32
#include <dbghelp.h>
#include <signal.h>
#else
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

void gfx_report_compiles(void (*line)(const char *text));

/* Told the faulting host module's file name (no folder) when the process crashes, before the report: gpu_vk.c's warm start
 * notes a crash inside the graphics driver's shader compiler (#430). Called from the report's thread; NULL: nobody. */
void (*rt_crash_module_hook)(const char *module);

/* This thread is reading another thread's stack (debug_profile.c): a fault there is expected and
 * handled where it happens, not a crash. */
__declspec(thread) int rt_probing;

/* ---- reports: to the log, and for a crash or a stop also to reports\<kind>_<time>.txt ------ */
#ifdef _WIN32
static HANDLE report_file = INVALID_HANDLE_VALUE;
#else
static int report_fd = -1;   /* (Linux: a plain descriptor, so that writing a crash report allocates nothing) */
#endif

/* (no heap: a crash may have happened inside the allocator) */
static void report_write(const char *text, size_t n) {
#ifdef _WIN32
    DWORD written;
    if (report_file != INVALID_HANDLE_VALUE) WriteFile(report_file, text, (DWORD)n, &written, NULL);
#else
    if (report_fd >= 0 && write(report_fd, text, n) < 0) report_fd = -1;
#endif
}
static void out(const char *fmt, ...) {
    char buf[1024];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if (n >= (int)sizeof buf) n = sizeof buf - 1;
    log_bare(LOG_TAG_crash, LOG_ERROR, "%s", buf);
    report_write(buf, (size_t)n);
}
static void out_line(const char *text) { out("%s", text); }

/* reports\<kind>_<date>_<time>.<ext>, in the current directory (the port root, where every
 * launcher starts the game) */
void rt_report_path(char *path, size_t n, const char *kind, const char *ext) {
    SYSTEMTIME st;
    GetLocalTime(&st);
    CreateDirectoryA("reports", NULL);
#ifdef _WIN32
    snprintf(path, n, "reports\\%s_%04u%02u%02u_%02u%02u%02u.%s", kind, st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond, ext);
#else
    snprintf(path, n, "reports/%s_%04u%02u%02u_%02u%02u%02u.%s", kind, st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond, ext);
#endif
}

static void report_open(const char *kind, char *path, size_t n) {
    rt_report_path(path, n, kind, "txt");
#ifdef _WIN32
    report_file = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, 0, NULL);
#else
    report_fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
#endif
}

const char *rt_build_commit(void);   /* hle_build_commit.c: the commit the build wrote into this program, or NULL */

static void report_kept(void *unused, const char *text) {
    (void)unused;
    report_write(text, strlen(text));
    report_write("\n", 1);
}
/* The log's last lines (the report's alone: play.log has them, until the next start writes over it). */
static void report_log(void) {
    static unsigned char wanted[LOG_TAGS];   /* (all but the report itself) */
    for (int i = 0; i < LOG_TAGS; i++) wanted[i] = i != LOG_TAG_crash;
    static const char head[] = "\nThe log's last lines before this:\n", none[] = "(none)\n";
    report_write(head, sizeof head - 1);
    if (!log_kept(wanted, 200, report_kept, NULL)) report_write(none, sizeof none - 1);
    report_write("\n", 1);
}

/* The report's last lines (the log's, the build's commit, where it is), and closed. */
static void report_close(const char *path) {
    const char *commit = rt_build_commit();
#ifdef _WIN32
    if (report_file == INVALID_HANDLE_VALUE) return;
    report_log();
    if (commit) out("build commit: %s\n", commit);
    out("report: %s\n", path);
    CloseHandle(report_file);
    report_file = INVALID_HANDLE_VALUE;
#else
    if (report_fd < 0) return;
    report_log();
    if (commit) out("build commit: %s\n", commit);
    out("report: %s\n", path);
    close(report_fd);
    report_fd = -1;
#endif
}

#ifdef _WIN32
/* ---- minidumps, written by a second process (this exe with --write-dump): a process dumping
 * itself can deadlock on a lock one of its suspended threads holds. The request goes through a
 * helper thread started with the process, so a faulting thread with no stack left needs none.
 * SSBU_MINIDUMP=0: none; =full: all memory (the guest's too: several GB). */
static struct { HANDLE request, done; char path[MAX_PATH]; DWORD tid; EXCEPTION_POINTERS *e; volatile LONG ok, busy; } dumper;

static DWORD WINAPI dump_helper(void *unused) {
    (void)unused;
    SetThreadDescription(GetCurrentThread(), L"minidump helper");
    for (;;) {
        WaitForSingleObject(dumper.request, INFINITE);
        wchar_t exe[MAX_PATH], cmd[2 * MAX_PATH + 160];
        GetModuleFileNameW(NULL, exe, MAX_PATH);
        _snwprintf(cmd, sizeof cmd / sizeof *cmd, L"\"%ls\" --write-dump %lu %lu %llx \"%hs\"", exe, GetCurrentProcessId(), dumper.tid,
                   (unsigned long long)(uintptr_t)dumper.e, dumper.path);
        STARTUPINFOW si = {sizeof si};
        PROCESS_INFORMATION pi;
        DWORD code = 1;
        if (CreateProcessW(exe, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) {
            if (WaitForSingleObject(pi.hProcess, 120000) == WAIT_OBJECT_0) GetExitCodeProcess(pi.hProcess, &code);
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
        }
        InterlockedExchange(&dumper.ok, code == 0);
        SetEvent(dumper.done);
    }
}

/* A minidump of this process at path (with thread tid's exception, if e); 1 when written. */
int rt_write_dump(const char *path, DWORD tid, EXCEPTION_POINTERS *e, DWORD wait_ms) {
    if (!dumper.request || InterlockedExchange(&dumper.busy, 1)) return 0;
    snprintf(dumper.path, sizeof dumper.path, "%s", path);
    dumper.tid = tid;
    dumper.e = e;
    ResetEvent(dumper.done);
    SetEvent(dumper.request);
    int ok = WaitForSingleObject(dumper.done, wait_ms) == WAIT_OBJECT_0 && dumper.ok;
    InterlockedExchange(&dumper.busy, 0);
    return ok;
}

static void dump_helper_start(void) {
    const char *m = setting(SSBU_MINIDUMP);
    if (m && !strcmp(m, "0")) return;
    dumper.request = CreateEventW(NULL, FALSE, FALSE, NULL);
    dumper.done = CreateEventW(NULL, TRUE, FALSE, NULL);
    CloseHandle(CreateThread(NULL, 0, dump_helper, NULL, 0, NULL));
}

/* The second process: ssbu --write-dump <pid> <thread id> <exception pointers, hex> <file> */
int write_dump_main(char **argv) {
    DWORD pid = strtoul(argv[2], NULL, 10), tid = strtoul(argv[3], NULL, 10);
    unsigned long long ptrs = strtoull(argv[4], NULL, 16);
    HANDLE proc = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_DUP_HANDLE, FALSE, pid);
    HMODULE dbghelp = LoadLibraryExW(L"dbghelp.dll", NULL, LOAD_LIBRARY_SEARCH_SYSTEM32);
    BOOL (WINAPI *write)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION, PMINIDUMP_USER_STREAM_INFORMATION,
                         PMINIDUMP_CALLBACK_INFORMATION) =
        dbghelp ? (BOOL (WINAPI *)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION, PMINIDUMP_USER_STREAM_INFORMATION,
                                   PMINIDUMP_CALLBACK_INFORMATION))(void *)GetProcAddress(dbghelp, "MiniDumpWriteDump") : NULL;
    if (!proc || !write) return 2;
    HANDLE f = CreateFileA(argv[5], GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    if (f == INVALID_HANDLE_VALUE) return 3;
    const char *m = setting(SSBU_MINIDUMP);
    MINIDUMP_TYPE type = m && !_stricmp(m, "full")
                             ? (MINIDUMP_TYPE)(MiniDumpWithFullMemory | MiniDumpWithHandleData | MiniDumpWithThreadInfo | MiniDumpWithUnloadedModules)
                             : (MINIDUMP_TYPE)(MiniDumpWithThreadInfo | MiniDumpWithUnloadedModules | MiniDumpWithIndirectlyReferencedMemory);
    MINIDUMP_EXCEPTION_INFORMATION mei = {tid, (PEXCEPTION_POINTERS)(uintptr_t)ptrs, TRUE};
    BOOL ok = write(proc, pid, f, type, ptrs ? &mei : NULL, NULL, NULL);
    CloseHandle(f);
    if (!ok) DeleteFileA(argv[5]);
    return ok ? 0 : 4;
}
#else
/* Linux: no minidumps. A crash or freeze report is text only; the system's core dump, where it
 * keeps them (ulimit -c, systemd-coredump), has the rest. */
int rt_write_dump(const char *path, DWORD tid, EXCEPTION_POINTERS *e, DWORD wait_ms) {
    (void)path; (void)tid; (void)e; (void)wait_ms;
    return 0;
}
#endif

/* (from_pc: frames[0] is the faulting context's pc; every other frame is a return address) */
static void print_frames(void **frames, int n, int from_pc) {
    char name[96];
    out("guest backtrace (innermost first):\n");
    for (int i = 0, shown = 0; i < n && shown < 28; i++) {
        u64 guest = rt_guest_of_frame((u64)frames[i], i == 0 && from_pc);
        if (!guest) {   /* runtime code: its offset in the executable (see the linker map) */
            static u64 image;
            if (!image) image = (u64)GetModuleHandleW(NULL);
            if (rt_trace || setting(SSBU_HOST_FRAMES)) out("  [host +%#llx]\n", (u64)frames[i] - image);
            continue;
        }
        out("  %s\n", rt_describe(guest, name, sizeof name));
        shown++;
    }
}

#include "diag/crash_blame.h"   /* (plugin_module: SSBU_CRASH_BLAME, below) */
u64 rt_module_named(const char *name, u64 *image_size, u64 *text_size);
static const char *loaded_copy(const char *plugin) {   /* (known_crash: the plugin, or a copy of it - plugin_, plugin__ ...) */
    static char name[80];
    for (int k = 0; k <= 4; k++) {
        snprintf(name, sizeof name, "%s%.*s", plugin, k, "____");
        if (rt_module_named(name, NULL, NULL)) return name;
    }
    return NULL;
}

/* After the crash report's first line: the plugin its innermost guest frames are in, when one of the first two is a
 * plugin's - " - in plugin X (X+0x...)" when the fault is in its code, " - in code called from plugin X (...)" when it
 * called the code that faulted (the game's or the runtime's). Field reports of 0.5.1-0.5.3 had a mod's plugin there
 * (its own code, or the game's called from it with what it passed) in about one crash in five; the launcher reads it
 * (OpenSmash.Core CrashBlame.cs) and suggests turning that mod off. Only the innermost two: a plugin deeper down is
 * on almost every stack of a modded game (Smashline runs the fighters' scripts) and says nothing.
 * Before those, a known crash (crash_blame.h known_crash, SSBU_CRASH_BLAME_KNOWN=0: not looked for): a null read in the
 * game's code seen only with one plugin loaded (the CSK Collection's, 0.5.4's most common crash) ends the line
 * " - with plugin X (a known crash with it loaded: main+0x...)". near_null: the fault is a read below 0x1000. */
static void crash_blame(void **frames, int n, int from_pc, int near_null) {
    const char *e = setting(SSBU_CRASH_BLAME);
    if (e && e[0] == '0') return;
    char name[96];
    const char *k = setting(SSBU_CRASH_BLAME_KNOWN);
    if (near_null && !(k && k[0] == '0')) {
        char described[KNOWN_DEPTH][96];
        const char *list[KNOWN_DEPTH];
        int nd = 0;
        for (int i = 0; i < n && nd < KNOWN_DEPTH; i++) {
            u64 guest = rt_guest_of_frame((u64)frames[i], i == 0 && from_pc);
            if (guest) list[nd] = rt_describe(guest, described[nd], sizeof described[nd]), nd++;
        }
        const char *module = NULL, *frame = NULL;
        if (known_crash(list, nd, 1, loaded_copy, &module, &frame)) {
            out(" - with plugin %s (a known crash with it loaded: %s)", module, frame);
            return;
        }
    }
    for (int i = 0, seen = 0; i < n && seen < 2; i++) {
        u64 guest = rt_guest_of_frame((u64)frames[i], i == 0 && from_pc);
        if (!guest) continue;
        const char *d = rt_describe(guest, name, sizeof name), *plus = strchr(d, '+');
        if (plus && plugin_module(d, (size_t)(plus - d))) {
            out(" - %s plugin %.*s (%s)", i == 0 && from_pc ? "in" : "in code called from", (int)(plus - d), d, d);
            {   /* (hle_skyline.c, SSBU_PLUGIN_VERSION_WARN: one of its function hooks was at a 13.0.4 address) */
                int skyline_plugin_built_for_1304(const char *name, size_t n);
                if (skyline_plugin_built_for_1304(d, (size_t)(plus - d))) out(", built for game 13.0.4");
            }
            return;
        }
        seen++;
    }
}

void rt_backtrace(void) {
    void *frames[62];
    print_frames(frames, CaptureStackBackTrace(1, 62, frames, NULL), 0);
}

#ifdef _WIN32
/* Unwind a host context, collecting return addresses. A stack word that cannot be read ends the walk, and the frames
 * found so far are the answer (as debug_profile.c's walk). It happens on a sound stack too: a thread stopped between a
 * function's last pops and its ret, where the compiler put a vzeroupper: Windows does not take that for a function's
 * end, undoes the whole frame a second time and reads past the stack's top (a 0.6.4-rc.4 report: the [status] lines,
 * in the middle of a fight). Guarded here, not by the caller: the walked thread is stopped meanwhile. */
static int unwind(CONTEXT ctx, void **frames, int max) {
    volatile int n = 0;
    int was = rt_probing;
    rt_probing = 1;
    __try {
        while (n < max && ctx.Rip) {
            frames[n++] = (void *)ctx.Rip;
            DWORD64 image;
            PRUNTIME_FUNCTION fn = RtlLookupFunctionEntry(ctx.Rip, &image, NULL);
            if (!fn) {   /* a leaf function: no unwind data, the return address is on top of the stack */
                if (!ctx.Rsp || IsBadReadPtr((void *)ctx.Rsp, 8)) break;
                ctx.Rip = *(DWORD64 *)ctx.Rsp;
                ctx.Rsp += 8;
                continue;
            }
            void *handler_data;
            DWORD64 establisher;
            RtlVirtualUnwind(UNW_FLAG_NHANDLER, image, ctx.Rip, fn, &ctx, &handler_data, &establisher, NULL);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    rt_probing = was;
    return n;
}

/* SSBU_DEBUG_CAMERA_HUNT (ultrawide research): at frame ends, every 10 s, the heap and the
 * alias area are searched for perspective matrices of the game's 16:9 shape (the y scale 16/9 of
 * the x scale, no rotation terms, -1 or 1 in w), logged, and their pages made read-only for 2 s:
 * each game function that writes one is logged once with its callers, then the write goes on
 * (the page opened for one instruction, single-stepped, and closed again). Which code builds the
 * camera's projection, so its shape can be widened where the game makes it.
 * ponytail: page-protection tracer, one thread's write at a time; research only */
#define HUNT_MAX 16
static struct { u64 at; u8 *page; DWORD old; int armed; } hunt[HUNT_MAX];
static int nhunt;
static u64 hunt_until;
static volatile LONG hunt_logged;
static __declspec(thread) u8 *hunt_rearm;
static u64 hunt_seen[64];
static int nseen;

static volatile LONG64 hunt_wanted[HUNT_MAX];   /* (from the renderer's thread: gpu_d3d11.c cam_hunt_cb) */
static volatile LONG hunt_nwanted;
void camera_hunt_watch(u64 guest) {
    LONG k = InterlockedIncrement(&hunt_nwanted) - 1;
    if (k < HUNT_MAX) InterlockedExchange64(&hunt_wanted[k], (LONG64)guest);
}

/* (the game's thread, at frame ends: what to watch for 2 s - the renderer's camera matrices) */
static void hunt_scan(Cpu *c, const u64 args[8], void *ctx) {
    (void)c; (void)args; (void)ctx;
    static u64 last;
    if (rt_now_ns() - last < 3000000000ull) return;
    last = rt_now_ns();
    for (int i = 0; i < nhunt; i++)
        if (hunt[i].armed) { DWORD o; hunt[i].armed = 0; VirtualProtect(hunt[i].page, 4096, hunt[i].old, &o); }
    nhunt = 0;
    LONG n = InterlockedExchange(&hunt_nwanted, 0);
    if (n > HUNT_MAX) n = HUNT_MAX;
    for (LONG k = 0; k < n; k++) {
        u64 g = (u64)hunt_wanted[k];
        u8 *page = (u8 *)((uintptr_t)G2H(g) & ~(uintptr_t)4095);
        int dup = 0;
        for (int i = 0; i < nhunt; i++) dup |= hunt[i].page == page;
        if (!dup) { hunt[nhunt].at = g; hunt[nhunt].page = page; nhunt++; }
    }
    if (!nhunt) return;
    LOG_I(hunt, "watching %d pages for 2 s", nhunt);
    hunt_until = rt_now_ns() + 2000000000ull;
    for (int i = 0; i < nhunt; i++) hunt[i].armed = VirtualProtect(hunt[i].page, 4096, PAGE_READONLY, &hunt[i].old) != 0;
}

#else
void camera_hunt_watch(u64 guest) { (void)guest; }   /* (SSBU_DEBUG_CAMERA_HUNT: Windows only, a research tool) */
#endif

#ifdef _WIN32
static LONG CALLBACK hunt_fault(EXCEPTION_POINTERS *e) {
    DWORD code = e->ExceptionRecord->ExceptionCode;
    if (code == EXCEPTION_SINGLE_STEP && hunt_rearm) {
        DWORD o;
        for (int i = 0; i < nhunt; i++)
            if (hunt[i].page == hunt_rearm && hunt[i].armed && !VirtualProtect(hunt_rearm, 4096, PAGE_READONLY, &o)) hunt[i].armed = 0;
        hunt_rearm = NULL;
        return EXCEPTION_CONTINUE_EXECUTION;
    }
    if (code != EXCEPTION_ACCESS_VIOLATION || e->ExceptionRecord->ExceptionInformation[0] != 1) return EXCEPTION_CONTINUE_SEARCH;
    u8 *a = (u8 *)e->ExceptionRecord->ExceptionInformation[1];
    for (int i = 0; i < nhunt; i++) {
        if (!hunt[i].armed || a < hunt[i].page || a >= hunt[i].page + 4096) continue;
        DWORD o;
        VirtualProtect(hunt[i].page, 4096, hunt[i].old, &o);
        u8 *m = (u8 *)G2H(hunt[i].at);
        if (a >= m && a < m + 96 && hunt_logged < 400) {
            void *frames[16];
            int n = unwind(*e->ContextRecord, frames, 16);
            u64 key = 0;
            char line[1024];
            int l = snprintf(line, sizeof line, "[hunt] write to %#llx +%#x:", (unsigned long long)hunt[i].at, (unsigned)(a - m));
            for (int k = 0, shown = 0; k < n && shown < 8 && l < (int)sizeof line - 64; k++) {
                char d[64];
                u64 gfn = rt_guest_of_frame((u64)frames[k], k == 0);
                if (!gfn) continue;
                key = key * 1099511628211ull ^ gfn;
                l += snprintf(line + l, sizeof line - l, " %s", rt_describe(gfn, d, sizeof d));
                shown++;
            }
            int seen = 0;
            for (int s = 0; s < nseen; s++) seen |= hunt_seen[s] == key;
            if (!seen && nseen < 64) {
                hunt_seen[nseen++] = key;
                InterlockedIncrement(&hunt_logged);
                LOG_BARE(hunt, "%s\n", line);
            }
        }
        if (rt_now_ns() > hunt_until) { hunt[i].armed = 0; return EXCEPTION_CONTINUE_EXECUTION; }
        hunt_rearm = hunt[i].page;
        e->ContextRecord->EFlags |= 0x100;   /* (one instruction, then the page closes again) */
        return EXCEPTION_CONTINUE_EXECUTION;
    }
    return EXCEPTION_CONTINUE_SEARCH;
}

void rt_backtrace_thread(HANDLE thread, int max_frames) {
    void *frames[96];
    char name[96];
    CONTEXT ctx = {0};
    ctx.ContextFlags = CONTEXT_FULL;
    if (SuspendThread(thread) == (DWORD)-1) return;
    int n = GetThreadContext(thread, &ctx) ? unwind(ctx, frames, 96) : 0;
    ResumeThread(thread);
    static int host_frames = -1;
    if (host_frames < 0) host_frames = setting(SSBU_HOST_FRAMES) != NULL;
    u64 image = (u64)GetModuleHandleW(NULL);
    for (int i = 0, shown = 0; i < n && shown < max_frames; i++) {
        u64 guest = rt_guest_of_frame((u64)frames[i], i == 0);   /* (frames[0]: its context's pc) */
        if (!guest) {
            if (host_frames && (u64)frames[i] - image < 0x40000000ull) LOG_MORE("      [host +%#llx]\n", (u64)frames[i] - image);
            else if (host_frames) {
                HMODULE mod = NULL;
                char path[MAX_PATH] = "?";
                GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                                   (LPCSTR)frames[i], &mod);
                if (mod) GetModuleFileNameA(mod, path, sizeof path);
                const char *base = strrchr(path, '\\');
                LOG_MORE("      [%s +%#llx]\n", base ? base + 1 : path, (u64)frames[i] - (u64)mod);
            }
            continue;
        }
        LOG_MORE("      %s\n", rt_describe(guest, name, sizeof name));
        shown++;
    }
}

/* A host fault inside recompiled code is a guest fault: report where, and what it touched.
 * The report is written by a thread of its own, the faulting one only waits: its stack may be
 * what ran out - and after a stack overflow, too little of it is left for writing a report (on
 * the graphics driver's threads, whose stacks are 64 KB, there is no room to keep for one). */
static struct { HANDLE go; EXCEPTION_POINTERS *e; DWORD tid; Cpu *cpu; } fault;   /* cpu: the faulting thread's guest registers; NULL: not a thread of the game's */
extern __thread Cpu *rt_thread_cpu;   /* kernel.c */
Cpu *rt_fiber_cpu(void);              /* hle_fiber.c */
void (*rt_crash_state_hook)(char *b, size_t n, const void *kthread);   /* hle_rb_state.c, once there is a savestate: how the rollback stood */

int kernel_fault_report(void (*line)(const char *), u64 g);    /* (kernel.c) */
void kernel_thread_states(void (*line)(const char *text));     /* (kernel.c) */
int profile_dump_threads(void (*line)(const char *text));      /* (debug_profile.c) */

#define CRASH_OUT out
#include "diag/crash_address.h"   /* (crash_unknown_address: an address no loaded module holds, under "host pc") */
static int unknown_address_on(void) {   /* SSBU_CRASH_UNLOADED=0: not, as before */
    const char *v = setting(SSBU_CRASH_UNLOADED);
    return !(v && v[0] == '0');
}

static _Noreturn void crash_report(EXCEPTION_POINTERS *e, DWORD tid) {
    DWORD code = e->ExceptionRecord->ExceptionCode;
    char name[96], report[MAX_PATH];
    log_failing();
    report_open("crash", report, sizeof report);
    /* (the guest frames, now: the first line names a plugin among them, crash_blame. Taken under a guard - a stack
     * too broken to walk leaves them out, and the report goes on) */
    void *frames[62];
    volatile int nframes = 0;
    rt_probing = 1;
    __try {
        nframes = unwind(*e->ContextRecord, frames, 62);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        nframes = 0;
    }
    rt_probing = 0;
    out("\n*** host exception %#lx%s during %s", code, code == EXCEPTION_STACK_OVERFLOW ? " (stack overflow)" : "", rt_phase);
    if (code == EXCEPTION_ACCESS_VIOLATION)
        out(": %s address %s", e->ExceptionRecord->ExceptionInformation[0] == 8 ? "executing" : e->ExceptionRecord->ExceptionInformation[0] ? "writing" : "reading",
            rt_describe(e->ExceptionRecord->ExceptionInformation[1], name, sizeof name));
    crash_blame(frames, nframes, 1, code == EXCEPTION_ACCESS_VIOLATION && e->ExceptionRecord->ExceptionInformation[0] == 0 &&
                                        e->ExceptionRecord->ExceptionInformation[1] < 0x1000);
    out("\n");
    if (rt_romfs_warning[0]) out("%s\n", rt_romfs_warning);   /* (hle_fs.c: wrong game data can be the cause) */
    /* (an address in guest memory that is not mapped: what the kernel's map says, and its recent changes there - the
     * r9n_1 crash, an alias address read on the character select screen while not committed) */
    u64 fault_addr = code == EXCEPTION_ACCESS_VIOLATION ? (u64)e->ExceptionRecord->ExceptionInformation[1] : 0;
    if (fault_addr) {
        out("memory at the address:\n");
        if (!kernel_fault_report(out_line, H2G((void *)(uintptr_t)fault_addr))) out("  not a guest address\n");
    }
    /* where on the host: the faulting instruction's module and offset (symbolize with tools/dev/hostsym.py) */
    HMODULE mod = NULL;
    char modname[MAX_PATH] = "?";
    u64 pc = (u64)e->ExceptionRecord->ExceptionAddress;
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)pc, &mod))
        GetModuleFileNameA(mod, modname, sizeof modname);
    WCHAR *desc = NULL;   /* (which thread: unnamed ones are the system's or the driver's) */
    HANDLE thread = OpenThread(THREAD_QUERY_LIMITED_INFORMATION, FALSE, tid);
    if (thread && FAILED(GetThreadDescription(thread, &desc))) desc = NULL;
    out("host pc %#llx: %s +%#llx (thread %lu%s%ls)\n", pc, strrchr(modname, '\\') ? strrchr(modname, '\\') + 1 : modname,
        pc - (u64)mod, tid, desc && desc[0] ? ", " : "", desc && desc[0] ? desc : L"");
    if (rt_crash_module_hook) rt_crash_module_hook(strrchr(modname, '\\') ? strrchr(modname, '\\') + 1 : modname);
    if (desc) LocalFree(desc);
    if (thread) CloseHandle(thread);
    {   /* (r22_1: the registers, and the stack's words either side of the stack pointer: a return through a wrong stack pointer shows there) */
        const CONTEXT *x = e->ContextRecord;
        out("  rax %#llx rcx %#llx rdx %#llx rbx %#llx rsp %#llx rbp %#llx rsi %#llx rdi %#llx\n  r8 %#llx r9 %#llx r10 %#llx r11 %#llx r12 %#llx r13 %#llx r14 %#llx r15 %#llx\n",
            x->Rax, x->Rcx, x->Rdx, x->Rbx, x->Rsp, x->Rbp, x->Rsi, x->Rdi, x->R8, x->R9, x->R10, x->R11, x->R12, x->R13, x->R14, x->R15);
        MEMORY_BASIC_INFORMATION mi;
        u64 lo = x->Rsp - 0xC0, hi = x->Rsp + 0x80;
        int stack_ok = VirtualQuery((void *)(uintptr_t)lo, &mi, sizeof mi) && mi.State == MEM_COMMIT && !(mi.Protect & (PAGE_GUARD | PAGE_NOACCESS))
                       && (u64)(uintptr_t)mi.BaseAddress + mi.RegionSize >= hi;
        if (stack_ok)
            for (u64 a = lo; a < hi; a += 32)
                out("  stack %+5lld: %#llx %#llx %#llx %#llx\n", (long long)(a - x->Rsp), *(u64 *)(uintptr_t)a, *(u64 *)(uintptr_t)(a + 8), *(u64 *)(uintptr_t)(a + 16), *(u64 *)(uintptr_t)(a + 24));
        /* (v0.5.5) code or data in no loaded module - a return into a hook whose DLL was unloaded (a 0.5.4 report:
         * "? +0x7ff9..." and nothing more): what the memory there is, and the DLLs unloaded so far (crash_unknown_address) */
        u64 data = code == EXCEPTION_ACCESS_VIOLATION && fault_addr >= 0x10000 && fault_addr != pc && !crash_in_module(fault_addr)
                   && !(fault_addr >= RT_MEMBASE && fault_addr - RT_MEMBASE < ASPACE_SIZE) ? fault_addr : 0;
        if (unknown_address_on() && (!mod || data)) { rt_probing = 1; crash_unknown_address(mod ? 0 : pc, data, stack_ok ? lo : 0, hi); rt_probing = 0; }
    }
    {   /* and the host frames above it (guarded, as unwind: a stack that cannot be walked ends these lines, not the report) */
        CONTEXT ctx = *e->ContextRecord;
        rt_probing = 1;
        __try {
            for (int i = 0; i < 24; i++) {
                DWORD64 image;
                PRUNTIME_FUNCTION f = RtlLookupFunctionEntry(ctx.Rip, &image, NULL);
                if (!f) break;
                void *handler;
                DWORD64 establisher;
                RtlVirtualUnwind(UNW_FLAG_NHANDLER, image, ctx.Rip, f, &ctx, &handler, &establisher, NULL);
                if (!ctx.Rip) break;
                mod = NULL;
                strcpy(modname, "?");
                if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)ctx.Rip, &mod))
                    GetModuleFileNameA(mod, modname, sizeof modname);
                out("  host frame %s +%#llx\n", strrchr(modname, '\\') ? strrchr(modname, '\\') + 1 : modname, ctx.Rip - (u64)mod);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
        rt_probing = 0;
    }
    gfx_report_compiles(out_line);   /* (a fault in the driver's shader compiler names the program) */
    print_frames(frames, nframes, 1);   /* from the faulting frame (taken above) */
    if (rt_crash_state_hook) {
        char state[512] = "";
        rt_probing = 1;
        __try {
            rt_crash_state_hook(state, sizeof state, fault.cpu ? fault.cpu->thread : NULL);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            state[0] = 0;
        }
        rt_probing = 0;
        if (state[0]) out("%s\n", state);
    }
    if (fault_addr) {   /* (the other threads too: who else was at work on that memory) */
        out("\nGuest threads:\n");
        kernel_thread_states(out_line);
        out("\nEvery other thread's stack (innermost first):\n");
        profile_dump_threads(out_line);
    }
    char dump[MAX_PATH];
    snprintf(dump, sizeof dump, "%.*s.dmp", (int)strlen(report) - 4, report);
    int dumped = report_file != INVALID_HANDLE_VALUE && rt_write_dump(dump, tid, e, 100000);
    if (report_file != INVALID_HANDLE_VALUE) report_log();
    if (report_file != INVALID_HANDLE_VALUE) out("report: %s%s%s\n", report, dumped ? "; minidump: " : "", dumped ? dump : "");
    if (report_file != INVALID_HANDLE_VALUE) CloseHandle(report_file);
    ExitProcess(5);
}

static DWORD WINAPI crash_reporter(void *unused) {
    (void)unused;
    SetThreadDescription(GetCurrentThread(), L"crash reporter");
    WaitForSingleObject(fault.go, INFINITE);
    crash_report(fault.e, fault.tid);
}

static void crash_reporter_start(void) {
    fault.go = CreateEventW(NULL, FALSE, FALSE, NULL);
    HANDLE t = fault.go ? CreateThread(NULL, 0, crash_reporter, NULL, 0, NULL) : NULL;
    if (t) CloseHandle(t);
    else fault.go = NULL;
}

static LONG WINAPI on_fault(EXCEPTION_POINTERS *e) {
    DWORD code = e->ExceptionRecord->ExceptionCode;
#if defined(SSBU_STORE_MARKS) && defined(_WIN32)
    if (rt_marks_fault(e) == EXCEPTION_CONTINUE_EXECUTION) return EXCEPTION_CONTINUE_EXECUTION;   /* (asked before rt_marks_fault itself) */
#endif
    if (rt_probing) return EXCEPTION_CONTINUE_SEARCH;
    if (code != EXCEPTION_ACCESS_VIOLATION && code != EXCEPTION_ILLEGAL_INSTRUCTION && code != EXCEPTION_STACK_OVERFLOW &&
        code != EXCEPTION_INT_DIVIDE_BY_ZERO && code != EXCEPTION_IN_PAGE_ERROR)
        return EXCEPTION_CONTINUE_SEARCH;
    static volatile LONG faulting;
    if (InterlockedExchange(&faulting, 1)) {   /* another thread is reporting its fault: let it finish */
        Sleep(90000);
        TerminateProcess(GetCurrentProcess(), 6);
    }
    fault.e = e;
    fault.tid = GetCurrentThreadId();
    fault.cpu = rt_thread_cpu;   /* (only the game's threads have it: a driver's own fiber is not asked) */
    if (fault.cpu) { Cpu *f = rt_fiber_cpu(); if (f) fault.cpu = f; }
    if (fault.go && SetEvent(fault.go)) for (;;) Sleep(INFINITE);   /* (the reporter ends the process) */
    crash_report(e, fault.tid);
}

/* (v0.5.5) The last chance, without Windows Error Reporting: what on_fault does not take, one line in play.log before
 * the process ends - the code, its name, where (module +offset) and which thread - written with WriteFile from a
 * stack buffer (no heap: it may be what broke, no C runtime lock: a thread may hold it). Then the search goes on, and
 * the process ends with that code: the launcher, finding no report file, sends one made from the exit code and the end
 * of play.log (OpenSmash.Core ExitCodeReport.cs).
 *   covered, by on_fault (a report file): access violations, illegal instructions, stack overflows (while the
 *     reporter's own thread can still run), integer division by zero, in-page errors;
 *   covered here (a line in play.log): heap corruption (0xC0000374, raised as an exception by the heap), the
 *     assertion and fail-fast exceptions (0xC0000420, 0xC0000602), a callback's fatal exception (0xC000041D), seen
 *     first by a vectored handler; and any other exception nothing handles (a C++ exception out of a driver, a
 *     breakpoint): the unhandled-exception filter, unless a library put its own in front later;
 *   NOT catchable in the process: __fastfail (0xC0000409: /GS's stack buffer checks, Control Flow Guard, the C
 *     runtime's invalid-parameter and abort() paths, drivers' own checks) ends it in the kernel with no handler
 *     run; TerminateProcess from outside (Task Manager, taskkill, an anti-virus, a driver's watchdog), the
 *     system's out-of-memory end, a power loss. Only the launcher's exit-code report sees those.
 * OPENSMASH_EXIT_REPORT=0: none of this. */
static int exit_report_on(void) {
    const char *v = setting(OPENSMASH_EXIT_REPORT);
    return !(v && (!strcmp(v, "0") || !_stricmp(v, "off")));
}
static void last_chance_line(EXCEPTION_POINTERS *e, const char *how) {
    static volatile LONG once;
    if (InterlockedExchange(&once, 1)) return;
    DWORD code = e->ExceptionRecord->ExceptionCode;
    const char *name = code == 0xC0000374 ? "heap corruption" : code == 0xC0000409 ? "stack buffer overrun" : code == 0xC0000420 ? "assertion failure"
                       : code == 0xC0000602 ? "fail-fast exception" : code == 0xC000041D ? "fatal exception in a callback" : code == 0xE06D7363 ? "C++ exception"
                       : code == 0x80000003 ? "breakpoint" : code == EXCEPTION_ACCESS_VIOLATION ? "access violation" : "exception";
    u64 pc = (u64)e->ExceptionRecord->ExceptionAddress;
    HMODULE mod = NULL;
    char modname[MAX_PATH] = "?", line[640];
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)pc, &mod))
        GetModuleFileNameA(mod, modname, sizeof modname);
    const char *base = strrchr(modname, '\\') ? strrchr(modname, '\\') + 1 : modname;
    int n = snprintf(line, sizeof line, "\n*** last chance (%s): exception %#lx (%s) at %s +%#llx, thread %lu, during %s; no crash report "
                     "(the launcher sends one from the exit code)\n", how, code, name, base, pc - (u64)mod, GetCurrentThreadId(), rt_phase);
    DWORD wrote;
    if (n > 0) WriteFile(GetStdHandle(STD_ERROR_HANDLE), line, (DWORD)(n < (int)sizeof line ? n : (int)sizeof line - 1), &wrote, NULL);
}
/* (0.6.4) Two of the fail-fasts do pass through this program's C runtime first: abort(), and a C function given an argument it
 * refuses. Each says who called it - module +offset, up to 10 callers, and the thread - with WriteFile from the stack, as above, and
 * the process then ends as it did: abort() goes on to its own fail-fast (7) when the handler returns; for the other the C runtime's own
 * default is __fastfail(FAST_FAIL_INVALID_ARG), called here (a handler that returned would let the program run on). Nothing runs
 * until one of them happens. Not seen: /GS, and the libraries with a C runtime of their own (Discord's, SDL3, the drivers): Windows'
 * event names those, which the launcher reads (OpenSmash.Core FaultEvent.cs). */
static void end_line(const char *what) {
    static volatile LONG once;
    if (InterlockedExchange(&once, 1)) return;
    void *pc[10];
    char line[1600];
    int count = RtlCaptureStackBackTrace(2, 10, pc, NULL), n = snprintf(line, sizeof line, "\n*** %s, thread %lu, during %s; called from", what, GetCurrentThreadId(), rt_phase);
    for (int i = 0; i < count && n > 0 && n < (int)sizeof line - 120; i++) {
        MEMORY_BASIC_INFORMATION m = {0};
        char name[MAX_PATH] = "?";
        VirtualQuery(pc[i], &m, sizeof m);
        if (m.Type == MEM_IMAGE) K32GetMappedFileNameA(GetCurrentProcess(), pc[i], name, sizeof name);   /* (not GetModuleFileName: it waits for the loader's lock) */
        const char *base = strrchr(name, '\\') ? strrchr(name, '\\') + 1 : name;
        n += snprintf(line + n, sizeof line - n, "%s %.60s +%#llx", i ? "," : "", base, (u64)pc[i] - (u64)m.AllocationBase);
    }
    if (n > 0 && n < (int)sizeof line - 1) line[n++] = '\n';
    DWORD wrote;
    if (n > 0) WriteFile(GetStdHandle(STD_ERROR_HANDLE), line, (DWORD)(n < (int)sizeof line ? n : (int)sizeof line - 1), &wrote, NULL);
}
static void on_abort(int sig) { (void)sig; end_line("abort()"); }
static void on_invalid_parameter(const wchar_t *e, const wchar_t *f, const wchar_t *file, unsigned line, uintptr_t r) {
    (void)e; (void)f; (void)file; (void)line; (void)r;   /* (a release C runtime gives none of them) */
    end_line("invalid parameter to a C function");
    __fastfail(5 /* FAST_FAIL_INVALID_ARG */);
}
/* (0.6.4) What Windows holds this process to, which a player's own settings can add to (Exploit protection), and the Windows it is: one
 * line at the start. Control Flow Guard forced on ended the game at a fight's first rollback (hle_rb_state.c limits_scratch) with
 * nothing in the log that told such a PC from another. */
static void protections_line(void) {
    static const struct { int policy; const char *name; } P[] = {{ProcessControlFlowGuardPolicy, "control flow guard"}, {ProcessUserShadowStackPolicy, "shadow stack"},
        {ProcessStrictHandleCheckPolicy, "strict handles"}, {ProcessDynamicCodePolicy, "dynamic code"}};
    LONG (WINAPI *version)(OSVERSIONINFOW *) = (LONG (WINAPI *)(OSVERSIONINFOW *))(void *)GetProcAddress(GetModuleHandleA("ntdll.dll"), "RtlGetVersion");
    OSVERSIONINFOW v = {sizeof v};
    DWORD rev = 0, size = sizeof rev;
    if (version) version(&v);
    HMODULE adv = LoadLibraryA("advapi32.dll");   /* (not among the libraries linked) */
    LSTATUS (WINAPI *value)(HKEY, LPCSTR, LPCSTR, DWORD, DWORD *, void *, DWORD *) = adv ? (LSTATUS (WINAPI *)(HKEY, LPCSTR, LPCSTR, DWORD, DWORD *, void *, DWORD *))(void *)GetProcAddress(adv, "RegGetValueA") : NULL;
    if (value) value(HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", "UBR", RRF_RT_REG_DWORD, NULL, &rev, &size);
    LOG_PART(host, "Windows build %lu, revision %lu; protections:", v.dwBuildNumber, rev);
    for (int i = 0; i < 4; i++) {
        DWORD f = 0;
        if (GetProcessMitigationPolicy(GetCurrentProcess(), P[i].policy, &f, sizeof f)) LOG_MORE("%s %s %#lx", i ? "," : "", P[i].name, f);
        else LOG_MORE("%s %s ?", i ? "," : "", P[i].name);
    }
    LOG_MORE("\n");
}
static LONG WINAPI last_chance_first(EXCEPTION_POINTERS *e) {   /* (a vectored handler, the last one: codes that always end the process) */
    DWORD code = e->ExceptionRecord->ExceptionCode;
    if (!rt_probing && (code == 0xC0000374 || code == 0xC0000409 || code == 0xC0000420 || code == 0xC0000602 || code == 0xC000041D))
        last_chance_line(e, "first");
    return EXCEPTION_CONTINUE_SEARCH;
}
static LONG WINAPI last_chance_unhandled(EXCEPTION_POINTERS *e) {   /* (nothing handled it: the process ends with its code) */
    last_chance_line(e, "unhandled");
    return EXCEPTION_CONTINUE_SEARCH;
}
#else
/* ---- Linux and macOS: faults come through signals; other threads' stacks through a signal
 * (Linux) or by stopping the thread (macOS) ------------------------------------------------ */
#include <dlfcn.h>
#include <execinfo.h>
#include <signal.h>
#ifndef __APPLE__
#include <semaphore.h>
#include <sys/syscall.h>
#include <ucontext.h>
#endif

int rt_ww_fault(void *address);        /* (linux/win32.c; macos/memory.c) a write the protecting write watch takes */
#ifdef __linux__
int rt_veh_fault(void *address, u64 pc, u64 sp);   /* (linux/win32.c) a write a registered exception handler takes */
#endif
void rt_thread_signal_stack(void);

static void host_frame(const char *indent, void *pc) {   /* "[module +offset]" */
    Dl_info di;
    if (dladdr(pc, &di) && di.dli_fname) {
        const char *base = strrchr(di.dli_fname, '/');
        out("%s[%s +%#llx]%s%s\n", indent, base ? base + 1 : di.dli_fname, (u64)pc - (u64)di.dli_fbase,
            di.dli_sname ? " " : "", di.dli_sname ? di.dli_sname : "");
    } else out("%s[%#llx]\n", indent, (u64)pc);
}

#ifdef __APPLE__
/* A frame walk's second frame is the link register when the innermost function had not saved it:
 * not a frame of its own when it points back into that same (recompiled) function. (Allocates
 * and locks nothing: also for a stopped thread. lr is a return address, looked up as its call: as
 * it is, a caller that ended in its call to the innermost function, placed right after it, would
 * be taken for that function and dropped.) */
static int walk_frames(u64 pc, u64 lr, u64 fp, void **frames, int max) {
    int n = rt_frame_walk(pc, lr, fp, frames, max);
    if (n > 1 && (u64)frames[1] == lr && rt_guest_of(pc) && rt_guest_of_frame(lr, 0) == rt_guest_of(pc)) {
        memmove(frames + 1, frames + 2, sizeof *frames * (size_t)(n - 2));
        n--;
    }
    return n;
}

/* Another thread's frames: it is stopped, its registers read and its frame pointers followed,
 * then it goes on (rt_frame_walk: no signal, nothing taken that it might hold). */
void rt_backtrace_thread(HANDLE thread, int max_frames) {
    RtTid tid = rt_thread_tid(thread);
    if (!tid) return;
    void *frames[96];
    int n, self = tid == pthread_mach_thread_np(pthread_self());   /* (another thread's walk starts at its pc; this one's are all return addresses) */
    u64 pc = 0, lr = 0;
    if (self) n = CaptureStackBackTrace(0, 96, frames, NULL);
    else if ((n = rt_thread_frames(tid, frames, 96, &pc, &lr)) > 1 && (u64)frames[1] == lr && rt_guest_of(pc) && rt_guest_of_frame(lr, 0) == rt_guest_of(pc)) {
        memmove(frames + 1, frames + 2, sizeof *frames * (size_t)(n - 2));   /* (as walk_frames) */
        n--;
    }
    static int host_frames = -1;
    if (host_frames < 0) host_frames = setting(SSBU_HOST_FRAMES) != NULL;
    char name[96];
    for (int i = 0, shown = 0; i < n && shown < max_frames; i++) {
        u64 guest = rt_guest_of_frame((u64)frames[i], i == 0 && !self);
        if (!guest) { if (host_frames) host_frame("      ", frames[i]); continue; }
        LOG_MORE("      %s\n", rt_describe(guest, name, sizeof name));
        shown++;
    }
}
#else
/* Another thread's frames: it is interrupted and records its own stack. */
#define SIG_BACKTRACE (SIGRTMIN + 2)
static void *bt_frames[96];
static volatile int bt_count;
static sem_t bt_done;

static void on_backtrace_signal(int sig, siginfo_t *si, void *uc) {
    (void)sig; (void)si; (void)uc;
    int saved = errno;
    bt_count = backtrace(bt_frames, 96);
    sem_post(&bt_done);
    errno = saved;
}

void rt_backtrace_thread(HANDLE thread, int max_frames) {
    static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    pid_t tid = rt_thread_tid(thread);
    if (!tid) return;
    pthread_mutex_lock(&lock);
    while (sem_trywait(&bt_done) == 0) {}   /* (an answer that came after its wait gave up) */
    bt_count = 0;
    struct timespec until;
    clock_gettime(CLOCK_REALTIME, &until);
    until.tv_nsec += 250000000L;
    if (until.tv_nsec >= 1000000000L) { until.tv_sec++; until.tv_nsec -= 1000000000L; }
    if (syscall(SYS_tgkill, getpid(), tid, SIG_BACKTRACE) == 0 && sem_timedwait(&bt_done, &until) == 0) {
        static int host_frames = -1;
        if (host_frames < 0) host_frames = setting(SSBU_HOST_FRAMES) != NULL;
        char name[96];
        for (int i = 2, shown = 0; i < bt_count && shown < max_frames; i++) {   /* (past the handler and the signal frame) */
            u64 guest = rt_guest_of_frame((u64)bt_frames[i], i == 2);   /* (bt_frames[2]: where the signal stopped it) */
            if (!guest) { if (host_frames) host_frame("      ", bt_frames[i]); continue; }
            LOG_MORE("      %s\n", rt_describe(guest, name, sizeof name));
            shown++;
        }
    }
    pthread_mutex_unlock(&lock);
}
#endif

#ifdef __linux__
#include "platform/posix/include/read_guard.h"
#include "diag/crash_torn.h"
#define GUEST_OUT out
#include "diag/crash_guest.h"
extern __thread Cpu *rt_thread_cpu;   /* kernel.c */
Cpu *rt_fiber_cpu(void);              /* hle_fiber.c */
void (*rt_crash_state_hook)(char *b, size_t n, const void *kthread);   /* hle_rb_state.c, once there is a savestate: how the rollback stood */
_Thread_local RtReadGuard rt_read_guard;
#endif
/* A host fault inside recompiled code is a guest fault: report where, and what it touched.
 * (Writes to pages the protecting write watch guards are not faults: they are noted and go on.)
 * macOS: a protection fault is SIGBUS, and whether it was a write is the exception syndrome's
 * (ESR: a data abort, with WnR); the address it touched is the host's, the guest's RT_MEMBASE
 * below it. Nothing here touches a thread-local: Mach-O's first use of one on a thread
 * allocates. */
static void on_fault(int sig, siginfo_t *si, void *ucv) {
    ucontext_t *uc = ucv;
#ifdef __APPLE__
    u64 esr = uc->uc_mcontext->__es.__esr, addr = uc->uc_mcontext->__es.__far, pc = uc->uc_mcontext->__ss.__pc;
    int writing = ((esr >> 26) == 0x24 || (esr >> 26) == 0x25) && (esr >> 6 & 1);
    if ((sig == SIGSEGV || sig == SIGBUS) && writing && rt_ww_fault((void *)(uintptr_t)addr)) return;
    static volatile RtTid reporter;
    RtTid me = pthread_mach_thread_np(pthread_self()), none = 0;
    (void)si;
#else
    int writing = (uc->uc_mcontext.gregs[REG_ERR] & 2) != 0;
    if ((sig == SIGSEGV || sig == SIGBUS) && !writing) rt_read_guard_fault((uintptr_t)si->si_addr);   /* (a guarded read: does not return) */
    if (sig == SIGSEGV && writing && rt_ww_fault(si->si_addr)) return;
    if (sig == SIGSEGV && writing && rt_veh_fault(si->si_addr, (u64)uc->uc_mcontext.gregs[REG_RIP], (u64)uc->uc_mcontext.gregs[REG_RSP])) return;   /* (the rollback's state map: a read-only page of its own, writable now) */
    u64 addr = (u64)si->si_addr, pc = (u64)uc->uc_mcontext.gregs[REG_RIP];
    static volatile pid_t reporter;
    pid_t me = gettid(), none = 0;
    static TornFault first;
    static volatile int torn;
    if (reporter == me && !torn) { torn = 1; torn_report(2, report_fd, &first, (int)me, pc, sig, addr, rt_build_commit()); }
#endif
    if (reporter == me) _exit(6);   /* (a fault while reporting one) */
    if (!__atomic_compare_exchange_n(&reporter, &none, me, 0, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST)) for (;;) pause();   /* (one report at a time) */
#ifndef __APPLE__
    first = (TornFault){pc, addr, (u64)uc->uc_mcontext.gregs[REG_RSP], (u64)uc->uc_mcontext.gregs[REG_RBP], sig};
#endif
    char name[96], report[MAX_PATH];
    log_failing();
    report_open("crash", report, sizeof report);
    /* a fault right at the stack pointer: the thread's stack ran out (this runs on its signal stack;
     * on macOS a stack's guard page faults as a protection fault, SIGBUS) */
#ifdef __APPLE__
    u64 sp = uc->uc_mcontext->__ss.__sp;
    int overflow = (sig == SIGSEGV || sig == SIGBUS) && addr + 65536 > sp && addr < sp + 65536;
#else
    u64 sp = (u64)uc->uc_mcontext.gregs[REG_RSP];
    int overflow = sig == SIGSEGV && addr + 65536 > sp && addr < sp + 65536;
#endif
    void *frames[64];
#ifdef __APPLE__   /* (from the faulting context: a leaf function's caller is in the link register) */
    int n = walk_frames(pc, uc->uc_mcontext->__ss.__lr, uc->uc_mcontext->__ss.__fp, frames, 64), from = 0, from_pc = 1;
#else
    int n = backtrace(frames, 64), from = 0, from_pc = 0;
    for (int i = 0; i < n; i++) if ((u64)frames[i] == pc) { from = i; from_pc = 1; break; }   /* (the faulting frame onwards) */
#endif
    out("\n*** host exception (signal %d: %s%s) during %s", sig, sig == SIGSEGV ? "access violation" : sig == SIGBUS ? "bus error" :
        sig == SIGILL ? "illegal instruction" : sig == SIGFPE ? "arithmetic" : sig == SIGTRAP ? "trap" : sig == SIGABRT ? "abort" : "?",
        overflow ? ", stack overflow" : "", rt_phase);
#ifdef __APPLE__
    if (sig == SIGSEGV || sig == SIGBUS) {
        if (addr - RT_MEMBASE < ASPACE_BASE + ASPACE_SIZE) out(": %s address %s", writing ? "writing" : "reading", rt_describe(H2G(addr), name, sizeof name));
        else out(": %s host address %#llx (outside the guest's)", writing ? "writing" : "reading", addr);
    }
#else
    if (sig == SIGSEGV || sig == SIGBUS) out(": %s address %s", writing ? "writing" : "reading", rt_describe(addr, name, sizeof name));
#endif
#ifdef __APPLE__   /* (a guest's null pointer is the guest space's base here) */
    u64 low = addr - RT_MEMBASE < ASPACE_BASE + ASPACE_SIZE ? H2G(addr) : addr;
#else
    u64 low = addr;
#endif
    crash_blame(frames + from, n - from, from_pc, (sig == SIGSEGV || sig == SIGBUS) && !writing && low < 0x1000);
    out("\n");
    if (rt_romfs_warning[0]) out("%s\n", rt_romfs_warning);   /* (hle_fs.c: wrong game data can be the cause) */
    out("host pc %#llx (thread %d %s):\n", pc, (int)me, rt_thread_description(me));
    host_frame("  ", (void *)pc);
    for (int i = from + 1; i < n && i < from + 24; i++) host_frame("  host frame ", frames[i]);
    gfx_report_compiles(out_line);   /* (a fault in the shader compiler names the program) */
    print_frames(frames + from, n - from, from_pc);
#ifdef __linux__
    {   /* (last: should this fault too, what is above is written, and crash_torn.h says the rest) */
        static const int R[16] = {REG_RAX, REG_RBX, REG_RCX, REG_RDX, REG_RSI, REG_RDI, REG_RBP, REG_RSP, REG_R8, REG_R9, REG_R10, REG_R11, REG_R12, REG_R13, REG_R14, REG_R15};
        unsigned long long host[16], x[31];
        Cpu *c = rt_fiber_cpu();
        if (!c) c = rt_thread_cpu;
        for (int i = 0; i < 16; i++) host[i] = (unsigned long long)uc->uc_mcontext.gregs[R[i]];
        if (c) for (int i = 0; i < 31; i++) x[i] = c->x[i];
        if (c && rt_crash_state_hook) { char b[512]; rt_crash_state_hook(b, sizeof b, c->thread); out("%s\n", b); }
        guest_report(host, c ? x : NULL, c ? c->sp : 0);
    }
#endif
    report_close(report);
    _exit(5);
}

static void install_signals(void) {
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_sigaction = on_fault;
    sa.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGSEGV, &sa, NULL);
    sigaction(SIGBUS, &sa, NULL);
    sigaction(SIGILL, &sa, NULL);
    sigaction(SIGFPE, &sa, NULL);
#ifdef __APPLE__   /* (arm64's traps - brk: __builtin_trap, the C++ library's checks - and abort: Metal's validation, a C++ terminate) */
    sigaction(SIGTRAP, &sa, NULL);
    sigaction(SIGABRT, &sa, NULL);
#else
    memset(&sa, 0, sizeof sa);
    sa.sa_sigaction = on_backtrace_signal;
    sa.sa_flags = SA_SIGINFO | SA_RESTART | SA_ONSTACK;
    sigemptyset(&sa.sa_mask);
    sigaction(SIG_BACKTRACE, &sa, NULL);
#endif
    signal(SIGPIPE, SIG_IGN);
#ifndef __APPLE__
    sem_init(&bt_done, 0, 0);
#endif
    rt_thread_signal_stack();
    void *warm[4];
    backtrace(warm, 4);   /* (its first call loads the unwinder: not inside a signal handler) */
}
#endif

_Noreturn void rt_fatal(const char *fmt, ...) {
    va_list ap;
    char text[768], report[MAX_PATH];
    va_start(ap, fmt);
    vsnprintf(text, sizeof text, fmt, ap);
    va_end(ap);
    report_open("stopped", report, sizeof report);
    out("\n*** stopped during %s: %s\n", rt_phase, text);
    if (rt_romfs_warning[0]) out("%s\n", rt_romfs_warning);
    rt_backtrace();
    report_close(report);
    rt_exit_failed(RT_EXIT_STOPPED, "it stopped itself, as said above");
}

/* SSBU_CRASH_TEST=<seconds>[,<guest address, hex>]: a deliberate fault then (to try the crash report and minidump):
 * a write to address 0, or a read of that guest address (an unmapped one: the report's memory section).
 * Linux, "stack" for the address: a fault with its frame pointer ruined, which the report itself falls over (crash_torn.h). */
static DWORD WINAPI crash_test(void *seconds) {
    Sleep((DWORD)(uintptr_t)seconds * 1000);
    const char *e = setting(SSBU_CRASH_TEST), *comma = e ? strchr(e, ',') : NULL;
#ifdef __linux__
    if (comma && !strcmp(comma + 1, "stack")) { LOG_I(test, "SSBU_CRASH_TEST: a fault with a ruined stack"); torn_test(); }
#endif
    if (comma) {
        u64 g = strtoull(comma + 1, NULL, 16);
        LOG_I(test, "SSBU_CRASH_TEST: reading guest address %#llx", g);
        (void)*(volatile u32 *)G2H(g);
    }
    LOG_I(test, "SSBU_CRASH_TEST: writing to address 0");
    *(volatile int *)0 = 0;
    return 0;
}

#ifdef _WIN32
static int exit_report;   /* (exit_report_on, once) */
#endif
int start_crash_reports(void) {
#ifdef _WIN32
    crash_reporter_start();
    AddVectoredExceptionHandler(1, on_fault);
    protections_line();
    exit_report = exit_report_on();
    if (exit_report) {
        AddVectoredExceptionHandler(0, last_chance_first); SetUnhandledExceptionFilter(last_chance_unhandled);
        signal(SIGABRT, on_abort); _set_invalid_parameter_handler(on_invalid_parameter);
    }
    if (setting(SSBU_DEBUG_CAMERA_HUNT)) { AddVectoredExceptionHandler(1, hunt_fault); frame_hook_add(FRAME_HOOK_END, 300, NULL, hunt_scan, NULL); }
    dump_helper_start();
#else
    install_signals();
    LOG_I(mem, "write watch: %s", rt_ww_mode());
#endif
    if (setting(SSBU_CRASH_TEST)) CloseHandle(CreateThread(NULL, 0, crash_test, (void *)(uintptr_t)atoi(setting(SSBU_CRASH_TEST)), 0, NULL));
    return 0;
}
