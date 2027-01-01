"""engine/rollback/hle_rb_state.c chunks_empty_drop: the copies of memory nothing is in any more go at a match's first save, the
others stay as they are and in order. The code itself, taken from the source and run on made-up chunks (no game files)."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import cc  # noqa: E402

STATE = (ROOT / 'engine/rollback/hle_rb_state.c').read_text(encoding='utf-8')

STUBS = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
#define CH_SHIFT 21
#define CH_PAGES 512
#define MEM_RELEASE 0x8000
#define LOG_I(tag, ...) (said++)
enum { K_ALIAS, K_WATCHED, K_COMPARE };
static int said, marks_off, released;
static u8 *gone[64];
static void VirtualFree(void *p, size_t n, int how) { if (!n && how == MEM_RELEASE) gone[released++] = p; free(p); }
static void undo_marks_off(void) { marks_off++; }
'''

CASES = r'''
#define CHECK(c) do { if (!(c)) { printf("line %d: %s\n", __LINE__, #c); return 1; } } while (0)
static Chunk *map_[4096];
static u32 ids_[64];
static Chunk *add(u32 id, int kind, int page) {
    Chunk *c = calloc(1, sizeof *c);
    c->kind = kind; c->copy = malloc(16);
    if (page >= 0) c->present[page >> 6] |= 1ull << (page & 63);
    map_[id] = c; ids_[nchunks++] = id;
    return c;
}
int main(void) {
    chunk_map = map_; chunk_ids = ids_;
    chunks_empty_drop();
    CHECK(!nchunks && !said);
    /* 20 matches: a stack of its own each, gone at the next one's first save; the heap's chunk and an empty one of the alias area stay */
    Chunk *heap = add(7, K_WATCHED, 511), *alias = add(9, K_ALIAS, -1), *other = add(11, K_COMPARE, 0);
    for (u32 m = 0; m < 20; m++) {
        u32 id = 100 + m * 37;
        Chunk *stack = add(id, K_WATCHED, 64);
        u8 *copy = stack->copy;
        chunks_empty_drop();
        CHECK(nchunks == 4 && map_[id] == stack && released == (int)m);   /* (in use: kept) */
        stack->present[1] = 0;
        chunks_empty_drop();
        CHECK(nchunks == 3 && !map_[id] && released == (int)m + 1 && gone[m] == copy);
        CHECK(ids_[0] == 7 && ids_[1] == 9 && ids_[2] == 11 && map_[7] == heap && map_[9] == alias && map_[11] == other);
    }
    CHECK(marks_off == 41 && said == 20);
    /* one in the middle: the order of the rest */
    add(20, K_WATCHED, -1); add(21, K_WATCHED, 3); add(22, K_COMPARE, -1); add(23, K_ALIAS, 5);
    chunks_empty_drop();
    CHECK(nchunks == 5 && ids_[3] == 21 && ids_[4] == 23 && !map_[20] && !map_[22]);
    puts("ok");
    return 0;
}
'''


def part(start, end):
    a = STATE.index(start)
    return STATE[a:STATE.index(end, a) + len(end)]


@unittest.skipUnless(os.path.exists(cc.CLANG) or os.name != 'nt', 'needs clang-cl')
class EmptyChunks(unittest.TestCase):
    def test_given_back(self):
        code = STUBS + part('typedef struct Chunk {', '\n') + 'static Chunk **chunk_map; static u32 *chunk_ids, nchunks;\n' + \
            part('static void chunks_empty_drop(void) {', '\n}\n') + CASES
        with tempfile.TemporaryDirectory(prefix='empty chunks ') as tmp:
            src, exe = os.path.join(tmp, 't.c'), os.path.join(tmp, 't.exe')
            pathlib.Path(src).write_text(code, encoding='utf-8')
            build = [cc.CLANG, '/nologo', '/O1', '/W0', src, '/Fe' + exe, '/Fo' + tmp + os.sep] if os.name == 'nt' else ['clang', '-O1', '-w', src, '-o', exe]
            made = subprocess.run(build, capture_output=True, text=True)
            self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
            self.assertEqual((r.returncode, r.stdout.strip()), (0, 'ok'), r.stdout + r.stderr)

    def test_at_a_first_save_only(self):
        save = part('static int memory_save(int *lost) {', '\n}\n')
        at = save.index('chunks_empty_drop();')
        self.assertLess(save.index('settle_all(1);'), at, 'the layout read first')
        self.assertLess(at, save.index('} else {'), 'not at the saves of a fight: its states name the chunks')
        self.assertEqual(STATE.count('chunks_empty_drop();'), 1)


if __name__ == '__main__':
    unittest.main()
