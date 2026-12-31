"""The engine and a game library, really built and put together, with no game files (tools/build/engine.py, game.py): the made-up
game of tools/mac/boottest. What a stale or foreign library does is checked by running the engine, not by reading it."""
import os
import shutil
import subprocess
import sys
import time
import unittest

NEEDS = ("cc",)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build import engine, game, identity, toolchain, workspace  # noqa: E402

OUT = workspace.path("test-engine")   # (kept between runs: the next one compiles only what changed)
OTHER = "0123456789abcdef"


def quiet(*_a):
    pass


class EngineBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.update(toolchain.environment())
        cls.done = engine.build("release", out=OUT, quiet=True, say=quiet, with_game=False)

    def files(self):
        return {os.path.join(d, n): os.stat(os.path.join(d, n)).st_mtime_ns
                for d, _s, names in os.walk(os.path.join(OUT, "obj")) for n in names if n.endswith((".o", ".obj"))}

    def test_a_build_with_nothing_changed_compiles_nothing(self):
        before = self.files()
        engine.build("release", out=OUT, quiet=True, say=quiet, with_game=False)
        self.assertEqual(before, self.files())
        self.assertGreater(len(before), 100)

    def test_a_header_compiles_its_users_and_nothing_else(self):
        header = os.path.join(engine.RUNTIME, "game/competitive/net_ranked.h")
        before, st = self.files(), os.stat(header)
        try:
            time.sleep(0.02)
            os.utime(header)
            engine.build("release", out=OUT, quiet=True, say=quiet, with_game=False)
        finally:
            os.utime(header, ns=(st.st_atime_ns, st.st_mtime_ns))
        after = self.files()
        again = {os.path.splitext(os.path.basename(f))[0] for f in after if after[f] != before[f]}
        users = set()
        for folder, _, names in os.walk(engine.RUNTIME):
            for name in names:
                if name.endswith(".c"):
                    with open(os.path.join(folder, name), encoding="utf-8") as f:
                        if '#include "game/competitive/net_ranked.h"' in f.read():
                            users.add(name[:-2])
        self.assertTrue(users)
        self.assertEqual(again, users)

    @unittest.skipIf(workspace.SYSTEM == "macos", "there the library is inside the signed app")
    def test_the_library_must_be_made_for_this_engine(self):
        library = game.made_up()
        beside, side = os.path.join(OUT, os.path.basename(library)), os.path.join(OUT, identity.FILE)

        def check(**env):
            r = subprocess.run([self.done["program"], "--game-library"], capture_output=True, text=True, errors="replace",
                               env={**os.environ, "SSBU_ERROR_DIALOG": "0", **env}, timeout=30)
            return r.returncode, r.stdout + r.stderr
        shutil.copyfile(library, beside)
        identity.record(beside, self.done["id"])
        code, said = check()
        self.assertEqual(code, 0, said)
        identity.record(beside, OTHER)
        code, said = check()
        self.assertEqual(code, 4, said)
        self.assertIn(f"its id {OTHER}, this runtime's {self.done['id']}", said)
        self.assertEqual(check(SSBU_GAME_ID_CHECK="0")[0], 0)
        os.remove(side)
        with open(library, "rb") as f:
            data = f.read()
        self.assertEqual(data.count(self.done["id"].encode()), 1)
        with open(beside, "wb") as f:   # (no side file: the library's own id is what is left)
            f.write(data.replace(self.done["id"].encode(), OTHER.encode()))
        code, said = check()
        self.assertEqual(code, 4, said)
        self.assertIn(OTHER, said)
        os.remove(beside)
        self.assertEqual(check()[0], 4)


if __name__ == "__main__":
    unittest.main()
