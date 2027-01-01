"""The Online results' tag shows mastery points (engine/game/mastery/hle_mastery_tag.c, net_mastery_tag.c): the numbers, built and
run from tools/dev/masterytagtest.c, and the wrap of the game's number function, read from the sources (only a build with
the game runs it)."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import cc  # noqa: E402

HAVE_CLANG = os.name == 'nt' and (os.path.exists(cc.CLANG) or shutil.which(cc.CLANG) is not None)


def src(name):
    return (ROOT / 'engine' / name).read_text(encoding='utf-8')


def body(text, head):
    """The text of the function that starts with head, to its closing brace at the start of a line."""
    start = text.index(head)
    return text[start:text.index('\n}\n', start) + 3]


@unittest.skipUnless(HAVE_CLANG, 'needs clang-cl')
class TagNumbers(unittest.TestCase):
    def test_cases(self):
        d = tempfile.mkdtemp()
        try:
            exe = os.path.join(d, 'masterytagtest.exe')
            r = subprocess.run([cc.CLANG, '/nologo', '-DLOG_ALONE', '/O1', *cc.LINK_FLAGS, *cc.CFLAGS, str(ROOT / 'tools' / 'dev' / 'masterytagtest.c'),
                                str(ROOT / 'engine' / 'game/mastery/net_mastery_tag.c'), str(ROOT / 'engine' / 'game/discord/net_discord_core.c'),
                                '/Fe' + exe, '/Fo' + d + os.sep, '/link', *cc.LINK_OPTIONS], capture_output=True, text=True, cwd=d)
            self.assertEqual(r.returncode, 0, 'masterytagtest.c did not build:\n' + r.stdout + r.stderr)
            r = subprocess.run([exe], capture_output=True, text=True, timeout=60, cwd=d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(' 0 failed', r.stdout)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TagWrap(unittest.TestCase):
    def test_wrap(self):
        # (the rating -> the number shown, with the signature of 13.0.5's function: recomp.py checks it)
        import recomp
        self.assertEqual(recomp.hle_wraps().get(0x71017d1480), (16, 'aa80ed7ff7dc1fb2'))

    def test_only_the_results_page(self):
        w = body(src('game/mastery/hle_mastery_tag.c'), 'HLE_WRAP(71017d1480) {')
        self.assertIn('(ret != TAG_BEFORE_RET && ret != TAG_AFTER_RET)', w, 'every other caller gets the game\'s own number')
        self.assertIn('!= TAG_CATEGORY_FIGHTER', w)
        self.assertIn('f_71017d1480_orig(c);', w)
        self.assertIn('if (mine) c->x[0] = shown;', w, 'the game\'s number is replaced only for this game\'s player')
        tag = src('game/mastery/hle_mastery_tag.c')
        self.assertIn('#define TAG_BEFORE_RET 0x7101d5add4ull', tag)
        self.assertIn('#define TAG_AFTER_RET  0x7101d5ae14ull', tag)

    def test_switch(self):
        on = body(src('game/mastery/hle_mastery_tag.c'), 'int mastery_tag_on(void) {')
        self.assertIn('setting_on(SSBU_MASTERY_TAG)', on)
        self.assertIn("on = setting_on(SSBU_MASTERY_TAG);", on, 'on by default, 0 the game\'s own numbers')

    def test_match_hooks(self):
        core = src('rollback/hle_rb_core.c')
        self.assertIn('event_raise(EV_MATCH_START, &start);', core)
        self.assertIn('event_raise(EV_MATCH_END, &m);', body(core, 'static void online_report_match(void) {'))
        self.assertIn('event_raise(EV_MATCH_END, &m);', src('game/hle_online_delay.c'))
        tag = src('game/mastery/hle_mastery_tag.c')
        self.assertIn('ON_EVENT(EV_MATCH_START, 20, mastery_tag_match_start)', tag)
        self.assertIn('ON_EVENT(EV_MATCH_END, 10, mastery_tag_match_end)', tag)


class SelectPanel(unittest.TestCase):
    """engine/game/mastery/hle_mastery_panel.c: the Online select's GSP panel (row 1 the mastery points, rows 2 and 3 ---)."""

    def test_wrap(self):
        import recomp
        self.assertEqual(recomp.hle_wraps().get(0x7101a1c070), (16, 'c545c1a9089ca736'))

    def test_rows(self):
        p = src('game/mastery/hle_mastery_panel.c')
        for a in ('0x7101a19c48ull', '0x7101a29264ull', '0x7101a292d8ull', '0x7101a29334ull'):
            self.assertIn(a, p)
        w = body(p, 'HLE_WRAP(7101a1c070) {')
        self.assertIn('if (!row || !vals || !panel_on()) { f_7101a1c070_orig(c); return; }', w, 'every other caller: the game\'s own')
        self.assertIn('else mine[0] = 0;', w, 'no points known, rows 2 and 3: ---')
        # (0.6.2, 8465940f) our copy goes to the guest's stack (macOS: no host pointer in x1); the game's values are never written
        self.assertIn('c->x[1] = copy;', w, 'the game\'s values are never written')
        self.assertNotIn('st32(vals', w)
        self.assertIn('st32(copy + 4ull * (u64)i, mine[i])', w)

    def test_switch(self):
        self.assertIn('setting_on(SSBU_MASTERY_PANEL)', src('game/mastery/hle_mastery_panel.c'))

    def test_results_after_kept(self):
        w = body(src('game/mastery/hle_mastery_tag.c'), 'HLE_WRAP(71017d1480) {')
        self.assertIn('else if (after && slot >= 0 && have_before[slot]) c->x[0] = last_before[slot];', w, 'a tag not ours never moves')

    def test_results_slot_not_x20(self):
        w = body(src('game/mastery/hle_mastery_tag.c'), 'HLE_WRAP(71017d1480) {')
        self.assertNotIn('c->x[20]', w.replace('so c->x[20]', ''), 'x19..x28 are not in the context at a call: a stale value (crash, 11/12)')
        self.assertIn('u64 row = c->x[8];', w)
        self.assertIn('c->x[10] == TAG_TABLE', w)

    def test_points_asked_at_a_game_netcode_end(self):
        o = body(src('game/mastery/hle_mastery_tag.c'), 'static void mastery_tag_match_end(const void *what) {')
        self.assertIn('if (!fetched && InterlockedCompareExchange(&tag_fetching, 1, 0) == 0) {', o, 'no rollback fight start: asked at the end')


if __name__ == '__main__':
    unittest.main()
