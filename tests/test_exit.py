"""engine/core/exit.c: the stages start in order, rt_exit stops them in reverse and ends the program with its code, whatever a stop does."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tests'))
import cc  # noqa: E402
from test_rb_net import HAVE_CLANG  # noqa: E402

SOURCE = r"""#include <windows.h>
#include <stdio.h>
#include <string.h>
#include "core/exit.h"
static const char *what;
static int is(const char *s) { return !strcmp(what, s); }
static void say(const char *s) { printf("%s\n", s); fflush(stdout); }
static DWORD WINAPI another(LPVOID p) { (void)p; rt_exit(9, "another thread"); return 0; }
static int start_a(void) { say("start a"); return 0; }
static int start_b(void) {
    say("start b");
    if (is("inside")) rt_exit(2, "a stage's own");
    return is("no start") ? 4 : 0;
}
static int start_c(void) { say("start c"); return 0; }
static void stop_a(void) { say("stop a"); }
static void stop_b(void) {
    say("stop b");
    if (is("hangs")) for (;;) Sleep(1000);
    if (is("slow")) Sleep(1200);
    if (is("two threads")) { CloseHandle(CreateThread(NULL, 0, another, NULL, 0, NULL)); Sleep(300); }
    if (is("again")) rt_exit(3, "from a stop");
}
static void stop_c(void) { say("stop c"); }
static const RtStage S[] = {{"a", start_a, stop_a, 2000, 1}, {"b", start_b, stop_b, 600}, {"none", 0}, {"c", start_c, stop_c, 2000}};
int main(int argc, char **argv) {
    what = argc > 1 ? argv[1] : "";
    rt_stages_start(S, 4);
    if (is("failure")) rt_exit_failed(3, "it failed");
    if (is("exec")) { rt_stages_stop("another in its place"); say("exec"); rt_exit(7, "no other"); }
    rt_exit(is("code") ? 5 : 0, "done");
}
"""


@unittest.skipUnless(HAVE_CLANG, 'needs clang')
class Exit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        src, cls.exe = os.path.join(cls.tmp.name, 'exittest.c'), os.path.join(cls.tmp.name, 'exittest.exe')
        Path(src).write_text(SOURCE)
        files = [src, str(ROOT / 'engine/core/exit.c')]
        if os.name == 'nt':
            cmd = [cc.CLANG, '/nologo', '-DLOG_ALONE', *cc.LINK_FLAGS, '/I', str(ROOT / 'engine'), *files, '/Fe' + cls.exe, '/Fo' + cls.tmp.name + os.sep, '/link', *cc.LINK_OPTIONS]
        else:
            posix, mac = ROOT / 'engine/platform/posix', ROOT / 'engine/platform/macos'
            layer = [posix / 'win32.c', *((mac / 'memory.c', mac / 'platform.c') if sys.platform == 'darwin' else ())]
            cmd = ['clang', '-DLOG_ALONE', '-O1', '-w', '-D_GNU_SOURCE', '-I' if sys.platform == 'darwin' else '-idirafter', str(mac / 'include'), '-I', str(posix / 'include'),
                   '-I', str(ROOT / 'engine'), *files, *map(str, layer), '-lpthread', '-lm', '-o', cls.exe]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stdout + r.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_it(self, what, code, *said, log):
        r = subprocess.run([self.exe, what], capture_output=True, text=True, timeout=20)
        self.assertEqual((r.returncode, r.stdout.split('\n')[:-1]), (code, list(said)), r.stderr)
        self.assertIn(log, r.stderr)

    START, STOP = ('start a', 'start b', 'start c'), ('stop c', 'stop b', 'stop a')

    def test_in_order_and_back(self):
        self.run_it('', 0, *self.START, *self.STOP, log='[exit] code 0: done')
        self.run_it('code', 5, *self.START, *self.STOP, log='[exit] code 5: done')

    def test_a_start_that_fails_stops_what_had_started(self):
        self.run_it('no start', 4, 'start a', 'start b', 'stop b', 'stop a', log='[exit] code 4: the start failed (b)')
        self.run_it('inside', 2, 'start a', 'start b', 'stop b', 'stop a', log="[exit] code 2: a stage's own")

    def test_a_stop_that_hangs_is_left(self):
        self.run_it('hangs', 0, *self.START, *self.STOP, log='[exit] b: not stopped after 0.6 s')
        self.run_it('slow', 0, *self.START, *self.STOP, log='[exit] b: not stopped after 0.6 s')

    def test_the_first_to_end_it_counts(self):
        self.run_it('two threads', 0, *self.START, *self.STOP, log='[exit] code 0: done')

    def test_an_end_from_a_stop_does_not_go_round(self):
        self.run_it('again', 3, *self.START, 'stop c', 'stop b', log='[exit] code 3: from a stop')

    def test_after_a_failure_only_what_is_safe_then(self):
        self.run_it('failure', 3, *self.START, 'stop a', log='[exit] code 3: it failed')

    def test_another_program_in_its_place(self):
        self.run_it('exec', 7, *self.START, *self.STOP, 'exec', log='[exit] code 7: no other')


if __name__ == '__main__':
    unittest.main()
