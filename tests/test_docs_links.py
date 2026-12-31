"""Every relative link of the project's documents leads to a file that is there."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\((<[^>]+>|[^)\s#]+)(?:#[^)\s]*)?\)")
OTHERS = ("third_party/", "ssbu-recomp/")   # (not written here)


class Links(unittest.TestCase):
    def test_no_dead_link(self):
        listed = subprocess.run(["git", "ls-files", "-z", "*.md"], cwd=ROOT, capture_output=True)
        if listed.returncode:
            self.skipTest("not a git checkout")
        dead = []
        for name in listed.stdout.decode("utf-8").split("\0"):
            file = ROOT / name
            if not name or name.startswith(OTHERS) or not file.is_file():
                continue
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                for target in LINK.findall(line):
                    target = target.strip("<>").replace("%20", " ")
                    if not re.match(r"[a-z]+:", target) and not (file.parent / target).exists():
                        dead.append(f"{name}:{number}: {target}")
        self.assertEqual(dead, [])


if __name__ == "__main__":
    unittest.main()
