"""The GPU's page table (engine/sdk/hle_nv.c): what is mapped is found, what was unmapped is not, and a session of many matches, whose
addresses only go up, does not take more memory for it than one."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import cc  # noqa: E402

STUBS = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
static int leaves, drains, renderer_told;
static void *count_calloc(size_t n, size_t size) { leaves++; return calloc(n, size); }
#define calloc count_calloc
u64 gpu_stat_drains;
static int gpu_threaded(void) { return 1; }
static void gpu_queue_drain(void) { drains++; }
static void gfx_gpu_unmapped(u64 va, u64 size) { renderer_told++; }
static void as_check(const char *where) {}
static void as_kept(void) {}
'''

CASES = r'''
#define MB (1ull << 20)
#define CHECK(c) do { if (!(c)) { printf("line %d: %s\n", __LINE__, #c); return 1; } } while (0)
static int mapped(u64 va, u64 size, u64 guest) { for (u64 o = 0; o < size; o += 4096) if (gpu_va_to_guest(va + o + 5) != (guest ? guest + o + 5 : 0)) return 0; return 1; }
int main(void) {
    /* two neighbours that share a leaf: one goes, the other stays */
    u64 a = alloc_va(6 * MB, 0), b = alloc_va(1 * MB, 0), g = 0x6000000000ull;
    map_range(a, 6 * MB, g);
    map_range(b, 1 * MB, g + 64 * MB);
    CHECK(leaves == 2 && mapped(a, 6 * MB, g) && mapped(b, 1 * MB, g + 64 * MB) && !gpu_va_to_guest(b + 1 * MB));
    unmap_range(a);
    CHECK(mapped(a, 6 * MB, 0) && mapped(b, 1 * MB, g + 64 * MB) && drains == 1 && renderer_told == 1);
    CHECK(leaf_nspare == 1);   /* (the first 4 MB's; the second's is b's too) */
    map_range(b, 1 * MB, g + 128 * MB);   /* other memory at the same place */
    CHECK(mapped(b, 1 * MB, g + 128 * MB));
    unmap_range(b);
    unmap_range(b);   /* (twice: the second finds nothing) */
    CHECK(mapped(b, 1 * MB, 0) && leaf_nspare == 2 && leaves == 2);
    /* part of a mapping taken over by another: each page counted once */
    map_range(a, 4 * MB, g);
    map_range(a + 1 * MB, 1 * MB, g + 32 * MB);
    CHECK(mapped(a, 1 * MB, g) && mapped(a + 1 * MB, 1 * MB, g + 32 * MB) && mapped(a + 2 * MB, 2 * MB, g + 2 * MB));
    unmap_range(a + 1 * MB);
    CHECK(mapped(a, 1 * MB, g) && mapped(a + 1 * MB, 1 * MB, 0) && mapped(a + 2 * MB, 2 * MB, g + 2 * MB));
    unmap_range(a);
    CHECK(mapped(a, 4 * MB, 0) && leaf_nspare == 2);
    /* matches: 400 MB each, two of them mapped at a time, at addresses never used before */
    static u64 va[2][100];
    int after_two = 0;
    for (int m = 0; m < 60; m++) {
        for (int i = 0; i < 100; i++) {
            if (va[m & 1][i]) { u64 old = va[m & 1][i]; unmap_range(old); CHECK(!gpu_va_to_guest(old) && !gpu_va_to_guest(old + 4 * MB - 1)); }
            va[m & 1][i] = alloc_va(4 * MB, 0);
            map_range(va[m & 1][i], 4 * MB, g + (u64)(m & 1) * 1024 * MB + (u64)i * 4 * MB);
        }
        if (m == 1) after_two = leaves;
        for (int k = 0; k < 2 && m; k++) for (int i = 0; i < 100; i++) CHECK(mapped(va[k][i], 4 * MB, g + (u64)k * 1024 * MB + (u64)i * 4 * MB));
    }
    printf("leaves made: %d after two matches, %d after sixty\n", after_two, leaves);
    CHECK(after_two >= 200 && leaves <= after_two + 2);
    puts("passed");
    return 0;
}
'''


def source():
    text = (ROOT / 'engine/sdk/hle_nv.c').read_text(encoding='utf-8')

    def part(start, end):
        at = text.index(start)
        return text[at:text.index(end, at)]
    return (STUBS + part('#define PAGE_BITS', '/* ---- (0.5.4) SSBU_NV_GUARD') + part('u64 gpu_va_to_guest(u64 va)', 'u64 gpu_stat_drains;')
            + part('static u64 *leaf_take(void)', 'static void warn_once(') + CASES)


@unittest.skipUnless(os.path.exists(cc.CLANG) or os.name != 'nt', 'needs clang-cl')
class GpuAddressSpaceTests(unittest.TestCase):
    def test_mapped_unmapped_and_no_growth(self):
        with tempfile.TemporaryDirectory() as folder:
            path, exe = os.path.join(folder, 'as.c'), os.path.join(folder, 'as.exe')
            pathlib.Path(path).write_text(source(), encoding='utf-8')
            build = [cc.CLANG, '/nologo', '/O1', '/W0', path, '/Fe' + exe, '/Fo' + folder + os.sep] if os.name == 'nt' else ['clang', '-O1', '-w', path, '-o', exe]
            made = subprocess.run(build, capture_output=True, text=True)
            self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
            self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
            self.assertIn('passed', ran.stdout)


if __name__ == '__main__':
    unittest.main()
