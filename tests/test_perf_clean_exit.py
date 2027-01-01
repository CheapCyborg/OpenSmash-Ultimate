"""engine/diag/debug_perf_session.c: the session's summary (reports/perf_session.json) says clean_exit true when the game
ends by the player's or its own choice (perf_session_clean_exit, a stage's stop), false from the 30 s writes; OPENSMASH_CLEAN_EXIT=0 writes nothing there, as before."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))

if os.name == 'nt':
    import cc  # noqa: E402
    HAVE = os.path.exists(cc.CLANG)
else:
    HAVE = False

SOURCE = r'''#include <windows.h>
void perf_frame_shown(void);
void perf_session_write(int clean);
void perf_session_clean_exit(void);
void h264_ahead_closed(void) {}   /* (gpu_h264.c) */
int main(int argc, char **argv) {
    for (int i = 0; i < 5; i++) { perf_frame_shown(); Sleep(2); }
    perf_session_write(0);   /* (a 30 s write: false) */
    if (argc > 1) perf_session_clean_exit();   /* (the Quit) */
    return 0;
}
'''


@unittest.skipUnless(HAVE, 'Windows with clang-cl only')
class PerfCleanExit(unittest.TestCase):
    def test_clean_exit(self):
        with tempfile.TemporaryDirectory(prefix='perfclean ') as tmp:
            src, exe = os.path.join(tmp, 'perfclean.c'), os.path.join(tmp, 'perfclean.exe')
            Path(src).write_text(SOURCE)
            r = subprocess.run([cc.CLANG, '/nologo', '-DLOG_ALONE', '-D_CRT_SECURE_NO_WARNINGS', *cc.LINK_FLAGS, '/I', str(ROOT / 'engine'), src,
                                str(ROOT / 'engine' / 'diag/debug_perf_session.c'), '/Fe' + exe, '/Fo' + tmp + os.sep, '/link',
                                *cc.LINK_OPTIONS], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            summary = os.path.join(tmp, 'reports', 'perf_session.json')

            def run(*args, **env):
                if os.path.exists(summary):
                    os.remove(summary)
                e = {k: v for k, v in os.environ.items() if k not in ('OPENSMASH_CLEAN_EXIT', 'SSBU_PERF_SESSION')}
                e.update(env)
                r = subprocess.run([exe, *args], cwd=tmp, env=e, capture_output=True, text=True, timeout=30)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                with open(summary, encoding='utf-8') as f:
                    return json.load(f)

            self.assertIs(run()['clean_exit'], False, 'a session that ends without a clean end: false')
            self.assertIs(run('quit')['clean_exit'], True, "the Quit's clean end: true")
            self.assertIs(run('quit', OPENSMASH_CLEAN_EXIT='0')['clean_exit'], False, 'OPENSMASH_CLEAN_EXIT=0: as before')
            self.assertEqual(run('quit')['frames'], 5)


class WaysOut(unittest.TestCase):
    """Every way out is rt_exit's (tests/test_engine_exits.py), whose stages write the summary and save the shaders: a way out that left one
    of them out was a crash in the numbers, or shaders made twice."""
    def test_the_stages_that_stop(self):
        host = (ROOT / 'engine' / 'core/host.c').read_text(encoding='utf-8')
        stages = host[host.index('static const RtStage STAGES[] = {'):]
        stages = stages[:stages.index('};')]
        stops = re.findall(r'^    \{"([^"]+)",\s*\w+,\s*(\w+),\s*(\d+),\s*([01])\}', stages, re.M)
        self.assertEqual([(name, stop) for name, stop, _ms, _failed in reversed(stops)],
                         [('session', 'perf_session_clean_exit'), ('picture', 'stop_picture'), ('rollback link', 'rbl_upnp_close'), ('lobby', 'net_closing'),
                          ('kernel', 'stop_kernel'), ('log', 'stop_log')])
        self.assertEqual({name for name, _stop, _ms, failed in stops if failed == '1'}, {'log', 'lobby', 'rollback link'},
                         "after a failure nothing that needs the game's locks, and no word that Vulkan did well")

    def test_a_closed_window_ends_the_loop(self):   # (Linux, macOS: main then calls rt_exit)
        for file, event in (('platform/macos/window.m', 'case SDL_EVENT_QUIT:'), ('platform/linux/window.c', 'case SDL_QUIT:')):
            s = (ROOT / 'engine' / file).read_text(encoding='utf-8')
            self.assertRegex(s[s.index(event):][:200], r'window closed"\);\n\s+return;')


if __name__ == '__main__':
    unittest.main()
