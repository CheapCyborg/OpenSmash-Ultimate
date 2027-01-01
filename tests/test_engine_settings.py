"""Every switch and saved setting of the engine is in one table (engine/include/engine/settings.inc), nothing asks for one past it, and the
reference page is the table's (tools/repo/settings.py). With a compiler: what a flag and a number are when set, empty and not set, and what
the log says of a name that is written wrong."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "repo")]
import cc  # noqa: E402
import settings  # noqa: E402

CC = cc.CLANG if os.name == "nt" else shutil.which("clang") or shutil.which("cc")
MAIN = r'''
#include <stdio.h>
#include <windows_or_not.h>
#include "include/engine/setting.h"
int main(void) {
    const char *v = setting(SSBU_RENDERER);
    printf("%d %d %d %s %s\n", setting_on(SSBU_RB_KEEP_FIGHTER), setting_on(SSBU_RB_PROF), setting_number(SSBU_RB_PENDING_MAX), v ? v : "-",
           TEXT("windows"));
    settings_say_unknown();
    return 0;
}
'''


class Table(unittest.TestCase):
    def test_nothing_is_wrong(self):
        self.assertEqual(settings.check(), [])

    def test_a_read_past_the_table_is_seen(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = Path(tmp) / "engine"
            shutil.copytree(ROOT / "engine", engine, ignore=lambda _d, names: [n for n in names if n == "third_party"])
            table = engine / "include/engine/settings.inc"
            table.write_text(table.read_text(encoding="utf-8") + 'WORDS(SSBU_NOBODY_ASKS, DEV, "Nothing")\n', encoding="utf-8")
            (engine / "core/new.c").write_text('/* getenv("SSBU_IN_A_COMMENT") */\nint on(void) { return getenv("SSBU_PAST_IT") != 0; }\n', encoding="utf-8")
            wrong = "\n".join(settings.check(str(engine)))
        self.assertIn('engine/core/new.c:2: asks the environment for "SSBU_PAST_IT"', wrong)
        self.assertIn("nothing reads SSBU_NOBODY_ASKS", wrong)
        self.assertNotIn("IN_A_COMMENT", wrong)

    def test_a_merged_read_is_converted(self):
        found = {}
        self.assertEqual(settings.convert("    if (v < 0) { const char *e = getenv(\"SSBU_A\"); v = !(e && *e == '0'); }   /* why */", found),
                         "    if (v < 0) v = setting_on(SSBU_A);   /* why */")
        self.assertEqual(settings.convert("int f(void) { const char *e = getenv(\"SSBU_B\"); return e && *e == '1'; }", found), "int f(void) { return setting_on(SSBU_B); }")
        self.assertEqual(settings.convert('/* getenv("SSBU_C") */ x = atof(getenv("SSBU_C"));', found), '/* getenv("SSBU_C") */ x = atof(setting(SSBU_C));')
        self.assertEqual(found, {"SSBU_A": ("FLAG", "1"), "SSBU_B": ("FLAG", "0")})


@unittest.skipUnless(CC and (os.name != "nt" or os.path.exists(CC)), "no C compiler")
class Read(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.src, cls.exe = Path(cls.tmp.name) / "s.c", Path(cls.tmp.name) / "s.exe"
        # (Windows' own TEXT is still there after the header)
        cls.src.write_text(MAIN.replace("#include <windows_or_not.h>", "#include <windows.h>" if os.name == "nt" else "#define TEXT(s) s"), encoding="utf-8")
        r = cls.compiled(cls.src)
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def compiled(cls, src):
        names = str(ROOT / "engine/core/setting_names.c")
        return subprocess.run([CC, "/nologo", "-DLOG_ALONE", "/w", *cc.LINK_FLAGS, "/I", str(ROOT / "engine"), str(src), names, "/Fo" + cls.tmp.name + os.sep, "/Fe" + str(cls.exe),
                               "/link", *cc.LINK_OPTIONS] if os.name == "nt" else [CC, "-DLOG_ALONE", "-w", "-I", str(ROOT / "engine"), str(src), names, "-o", str(cls.exe)],
                              capture_output=True, text=True, errors="replace")

    def says(self, **env):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("SSBU_")}
        r = subprocess.run([str(self.exe)], env={**clean, **env}, capture_output=True, text=True, timeout=30)
        return r.stdout.strip(), r.stderr.strip()

    def test_not_set_is_the_tables_default(self):
        self.assertEqual(self.says(), ("1 0 8 - windows", ""))

    def test_set(self):
        self.assertEqual(self.says(SSBU_RB_KEEP_FIGHTER="0", SSBU_RB_PROF="1", SSBU_RB_PENDING_MAX="3", SSBU_RENDERER="vulkan")[0], "0 1 3 vulkan windows")
        self.assertEqual(self.says(SSBU_RB_KEEP_FIGHTER="", SSBU_RB_PROF="yes", SSBU_RB_PENDING_MAX="")[0], "1 0 8 - windows", "empty or no such word: as not set")

    def test_a_name_written_wrong_is_said(self):
        self.assertIn("SSBU_RENDERRER is no setting of the game: is SSBU_RENDERER meant?", self.says(SSBU_RENDERRER="vulkan")[1])
        said = self.says(SSBU_CLANG_FOR_TOOLS="C:/x")[1]
        self.assertIn("SSBU_CLANG_FOR_TOOLS is no setting of the game (", said)
        self.assertNotIn("C:/x", said)

    def test_a_name_without_a_row_does_not_compile(self):
        for line in ("setting(SSBU_NO_SUCH)", "setting_on(SSBU_RB_PENDING_MAX)", "setting_number(SSBU_RENDERER)"):
            src = Path(self.tmp.name) / "no.c"
            src.write_text(f'#include "include/engine/setting.h"\nint main(void) {{ return {line} != 0; }}\n', encoding="utf-8")
            r = subprocess.run([CC, *(["/nologo", "/c", "/w", "/I"] if os.name == "nt" else ["-c", "-w", "-I"]), str(ROOT / "engine"), str(src),
                                "/Fo" + str(src) + ".o" if os.name == "nt" else "-o" + str(src) + ".o"], capture_output=True, text=True, errors="replace")
            self.assertNotEqual(r.returncode, 0, line)


if __name__ == "__main__":
    unittest.main()
