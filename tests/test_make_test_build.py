"""The test build's zip (tools/release/make_test_build.py): what is in it beside the sources, and that it is closed."""
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('make_test_build', ROOT / 'tools' / 'release' / 'make_test_build.py')
maker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(maker)


class TestBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(tempfile.mkdtemp(prefix='opensmash-test-build-'))
        exe = cls.folder / 'program.exe'
        exe.write_bytes(b'MZ made up')
        cls.zip = maker.build('test-9', 'HEAD', exe, cls.folder)
        with zipfile.ZipFile(cls.zip) as z:
            cls.names = z.namelist()
            top = 'OpenSmash-Next-test-9/'
            cls.texts = {n: z.read(top + n).decode('utf-8') for n in ('tools/test_build.txt', 'online_server.txt', 'START HERE.txt', 'tools/source_version.txt')}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def test_one_folder_and_no_file_twice(self):
        self.assertEqual({n.split('/')[0] for n in self.names}, {'OpenSmash-Next-test-9'})
        self.assertEqual(len(self.names), len(set(self.names)))
        self.assertIn('OpenSmash-Next-test-9/OpenSmash.exe', self.names)
        self.assertIn('OpenSmash-Next-test-9/tools/install_opensmash.ps1', self.names)

    def test_it_is_a_closed_test_build(self):
        self.assertTrue(self.texts['tools/test_build.txt'].startswith('test-9'))
        lines = [x for x in self.texts['online_server.txt'].split('\n') if x.strip() and not x.startswith('#')]
        self.assertEqual([x.strip() for x in lines], ['off'])

    def test_it_says_its_commit(self):
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        self.assertTrue(self.texts['tools/source_version.txt'].startswith(commit))
        self.assertIn(commit, self.texts['START HERE.txt'])

    def test_the_sources_have_no_marker(self):
        self.assertFalse((ROOT / 'tools' / 'test_build.txt').exists())

    @unittest.skipUnless(os.name == 'nt', 'the Windows installer')
    def test_the_installer_does_not_update_it(self):
        text = (ROOT / 'tools' / 'install_opensmash.ps1').read_text(encoding='utf-8-sig')
        step = re.search(r'(?ms)^function Step-Update \{.*?^\}', text).group(0)
        root = self.folder / 'install'
        (root / 'tools').mkdir(parents=True)
        script = self.folder / 'step.ps1'
        script.write_text(f"$Root = '{root}'; $NoUpdate = $false\n"
                          "function Write-Step { }\nfunction Write-Info { param($t) Write-Output $t }\n"
                          "function Get-LocalCommit { throw 'ASKED' }\n" + step + "\nStep-Update\n", encoding='utf-8-sig')

        def run():
            r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script)], capture_output=True, text=True)
            return r.stdout + r.stderr
        self.assertIn('ASKED', run())
        (root / 'tools' / 'test_build.txt').write_text('test\n')
        said = run()
        self.assertIn('a test build', said)
        self.assertNotIn('ASKED', said)


if __name__ == '__main__':
    unittest.main()
