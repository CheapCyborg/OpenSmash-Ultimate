"""The engine speaks through its log alone (engine/include/engine/log.h, tools/repo/log.py). With a compiler: a line is what it was with
fprintf, a level takes lines out with what goes on with them, and the lines kept for a report are the last ones of the log."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "repo")]
import cc  # noqa: E402
import log  # noqa: E402

CC = cc.CLANG if os.name == "nt" else shutil.which("clang") or shutil.which("cc")
MAIN = r'''
#include "core/log.c"
static void put(void *to, const char *text) { fprintf(to, "%s\n", text); }
static DWORD WINAPI many(LPVOID who) {
    for (int i = 0; i < 4000; i++) LOG_I(rb, "thread %d line %d %.*s", (int)(INT_PTR)who, i, i % 700, "");
    return 0;
}
int main(int argc, char **argv) {
    log_start();
    const char *what = argv[1];
    if (!strcmp(what, "words")) {
        LOG_I(rb, "%d frames", 7);
        LOG_PART(rb_io, "%u files:", 2u);
        LOG_MORE(" a"); LOG_MORE(" b\n");
        LOG_BARE(display, "display: as it was\n");
        LOG_D(rb, "a detail"); LOG_MORE("   of it\n");
        LOG_W(config, "cannot write %s", "x");
    } else if (!strcmp(what, "long")) {
        static char big[9000];
        memset(big, 'x', sizeof big - 1);
        LOG_I(net, "%s.", big);
        LOG_I(net, "after");
    } else if (!strcmp(what, "ring")) {   /* (more than the memory holds, in lines of every length) */
        static char big[3000];
        memset(big, 'y', sizeof big - 1);
        for (int i = 0; i < 30000; i++) {
            if (i % 7 == 3) { LOG_PART(net, "%d ", i); LOG_MORE("%.*s", i * 31 % 900, big); LOG_MORE("\n"); }
            else LOG_I(rb, "%d %.*s", i, i * 37 % (i % 100 ? 300 : 3000), big);
        }
        static const unsigned char rb[LOG_TAGS] = {[LOG_TAG_rb] = 1};
        printf("%u\n", log_kept(argc > 2 ? rb : NULL, 500, put, stdout));
    } else if (!strcmp(what, "threads")) {
        HANDLE t[4];
        for (int i = 0; i < 4; i++) t[i] = CreateThread(NULL, 0, many, (void *)(INT_PTR)i, 0, NULL);
        for (int i = 0; i < 4; i++) WaitForSingleObject(t[i], INFINITE);
    } else if (!strcmp(what, "crash")) {   /* (the thread that crashed was in the middle of a line) */
        LOG_I(boot, "before");
        AcquireSRWLockExclusive(&ring_lock);
        log_failing();
        LOG_E(boot, "said all the same");
        printf("%u\n", log_kept(NULL, 10, put, stdout));
    }
    return 0;
}
'''


class TheEngine(unittest.TestCase):
    def test_nothing_prints_past_the_log(self):
        self.assertEqual(log.check(), [])


class TheRule(unittest.TestCase):
    def test_what_is_a_print_of_its_own(self):
        for text in ('fprintf(stderr, "x");', 'printf("x");', "fputs(t, stderr);", "fflush(stdout);", "FILE *f = stderr;", 'puts("x");', 'perror("x");'):
            self.assertEqual(log.raw(f"void f(void) {{\n{text}\n}}\n"), [2], text)
        for text in ('/* printf("x") */', 'LOG_I(rb, "printf(stderr)");', "fprintf(f, text);", "snprintf(b, n, f);", "c->printf(x);", "fputs(t, f);"):
            self.assertEqual(log.raw(text), [], text)

    def test_a_merged_print_is_converted(self):
        def made(text):
            return log.converted(text, {"rb": "rb", "gpu times": "gpu_times"}, [])
        self.assertEqual(made('if (a) fprintf(stderr, "[rb] %d of %d\\n", a, f(b, c)); fflush(stderr);\n'), 'if (a) LOG_I(rb, "%d of %d", a, f(b, c));\n')
        self.assertEqual(made('printf("[gpu times] cannot read %s\\n", p);'), 'LOG_W(gpu_times, "cannot read %s", p);')
        self.assertEqual(made('fprintf(stderr, "[rb] so far:"); fprintf(stderr, " %d", n); fputc(\'\\n\', stderr);'),
                         'LOG_PART(rb, "so far:"); LOG_MORE(" %d", n); LOG_MORE("\\n");')
        self.assertEqual(made('    fprintf(stderr, "[rb] a "\n                    "b\\n",\n            x);'), '    LOG_I(rb, "a "\n              "b",\n          x);')
        self.assertEqual(made('/* printf("[rb] x\\n") */ fprintf(f, "[rb] x\\n");'), '/* printf("[rb] x\\n") */ fprintf(f, "[rb] x\\n");')


@unittest.skipUnless(os.name == "nt" and os.path.exists(cc.CLANG), "Windows' build of it")
class TheShaderTool(unittest.TestCase):
    def test_it_builds_without_the_log(self):
        """tools/shaderaot.c, which every install builds, has engine sources in it and no log.c."""
        import shader_aot
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "shaderaot.exe")
            shader_aot.build_tool(exe)   # (it ends the program with the linker's words when it cannot)
            self.assertTrue(os.path.isfile(exe))


@unittest.skipUnless(CC and (os.name != "nt" or os.path.exists(CC)), "no C compiler")
class Lines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        src, cls.exe = Path(tmp.name) / "l.c", Path(tmp.name) / "l.exe"
        src.write_text(MAIN, encoding="utf-8")
        posix = ["-I", str(ROOT / "engine/platform/posix/include"), str(ROOT / "engine/platform/posix/win32.c"), "-lpthread", "-ldl", "-lm"]
        r = subprocess.run([CC, "/nologo", "/w", *cc.LINK_FLAGS, "/I", str(ROOT / "engine"), str(src), "/Fo" + tmp.name + os.sep, "/Fe" + str(cls.exe),
                            "/link", *cc.LINK_OPTIONS] if os.name == "nt" else [CC, "-w", "-D_GNU_SOURCE", "-I", str(ROOT / "engine"), str(src), *posix, "-o", str(cls.exe)],
                           capture_output=True, text=True, errors="replace")
        if r.returncode and os.name != "nt":
            raise unittest.SkipTest("the Win32 layer does not link alone here")
        assert r.returncode == 0, r.stdout + r.stderr

    def says(self, *args, **env):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("SSBU_")}
        r = subprocess.run([str(self.exe), *args], env={**clean, **env}, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0)
        return r.stdout.splitlines(), r.stderr.splitlines()

    def test_the_words(self):
        self.assertEqual(self.says("words")[1], ["[rb] 7 frames", "[rb-io] 2 files: a b", "display: as it was", "[config] cannot write x"])

    def test_the_levels(self):
        self.assertEqual(self.says("words", SSBU_LOG_LEVELS="rb=debug")[1],
                         ["[rb] 7 frames", "[rb-io] 2 files: a b", "display: as it was", "[rb] a detail", "   of it", "[config] cannot write x"])
        self.assertEqual(self.says("words", SSBU_LOG_LEVELS="warn, rb-io=info")[1], ["[rb-io] 2 files: a b", "[config] cannot write x"])
        said = self.says("words", SSBU_LOG_LEVELS="loud,nobody=info")[1]
        self.assertIn('"loud" is no level', said[0])
        self.assertIn('"nobody=info"', said[1])

    def test_a_long_line(self):
        self.assertEqual([len(x) for x in self.says("long")[1]], [len("[net] ") + 8999 + 1, len("[net] after")])

    def test_what_is_kept_is_the_last_of_the_log(self):
        for only in ((), ("rb",)):
            out, err = self.says("ring", *only)
            want = [x for x in err if not only or x.startswith("[rb]")][-500:]
            self.assertEqual(out[-1], "500")
            self.assertTrue(all(re.match(r"\d\d:\d\d:\d\d\.\d{3} \[", x) for x in out[:-1]))
            self.assertEqual([x[13:] for x in out[:-1]], [x[:4095 - 13] for x in want])

    def test_lines_of_threads_stay_whole(self):
        err = self.says("threads")[1]
        self.assertEqual(len(err), 16000)
        for who in range(4):
            self.assertEqual([int(x.split()[4]) for x in err if x.startswith(f"[rb] thread {who} ")], list(range(4000)))

    def test_a_crash_inside_the_log_still_speaks(self):
        out, err = self.says("crash")
        self.assertEqual((out, err), (["0"], ["[boot] before", "[boot] said all the same"]))

    def test_a_tag_without_a_row_does_not_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            for line, good in (('LOG_I(rb, "x")', True), ('LOG_I(no_such_tag, "x")', False)):
                src = Path(tmp) / "no.c"
                src.write_text(f'#include "include/engine/log.h"\nvoid f(void) {{ {line}; }}\n', encoding="utf-8")
                r = subprocess.run([CC, *(["/nologo", "/c", "/w", "/I"] if os.name == "nt" else ["-c", "-w", "-I"]), str(ROOT / "engine"), str(src),
                                    "/Fo" + str(src) + ".o" if os.name == "nt" else "-o" + str(src) + ".o"], capture_output=True, text=True, errors="replace")
                self.assertEqual(r.returncode == 0, good, line)


if __name__ == "__main__":
    unittest.main()
