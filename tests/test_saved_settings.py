"""tools/saved_settings.py: the settings the scripts read and change, as the game and the launcher do (engine/core/saved.c,
OpenSmash.Core/SavedSettings.cs; tests/test_config_folder.py has those two)."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools' / 'repo')]
import saved_settings as saved   # noqa: E402
import settings   # noqa: E402


class SavedSettingsTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)

    def write(self, file, text):
        (self.root / file).parent.mkdir(exist_ok=True)
        (self.root / file).write_bytes(text.encode())

    def test_names_are_the_tables(self):
        self.assertEqual({f'{p[0]}.{p[1]}': (p[2], p[3], p[6]) for kind, p in settings.table() if kind == 'SAVED'}, saved.ROWS)

    def test_older_install(self):
        self.write('online_server.txt', '# the lobby\nauto\n')
        self.assertEqual((saved.get(self.root, 'online.server'), saved.own(self.root, 'online.server')), ('auto', None))
        self.write('display.ini', 'renderer = d3d11\nrenderer_menu = vulkan\ngpu = 1\ngpu = GeForce   ; mine\n')
        self.assertEqual((saved.get(self.root, 'display.renderer'), saved.get(self.root, 'display.gpu')), ('vulkan', 'GeForce'))
        self.write('config/online_name.txt', '# me\nAna # 1\n')
        self.write('config/launcher.ini', '[opensmash]\nserver = x\n')
        self.assertFalse((self.root / 'config' / 'settings.ini').exists())   # (reading writes nothing)
        saved.put(self.root, 'online.server', 'off')   # (the first change carries all of it over)
        self.assertEqual([saved.own(self.root, n) for n in ('online.name', 'online.server', 'display.renderer', 'display.gpu', 'display.width')],
                         ['Ana # 1', 'off', 'vulkan', 'GeForce', None])
        self.assertEqual(sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob('*') if p.is_file()),
                         ['config/launcher.ini', 'config/old/online_name.txt', 'config/settings.ini', 'display.ini', 'online_server.txt'])
        saved.put(self.root, 'online.server', None)
        self.assertEqual((saved.get(self.root, 'online.server'), saved.value(self.root, 'display.width')), ('auto', '1280'))
        self.assertEqual((self.root / 'online_server.txt').read_text(), '# the lobby\nauto\n')

    def test_settings_ini(self):
        for end in ('\n', '\r\n'):
            self.write('config/display.ini', 'gpu = 1\n')
            self.write('config/settings.ini', end.join(['\ufeff; mine', '[Online]', ' Name = Ana ; # 1 ', 'name = second', '; server = no', '', '[audio]', 'volume = 3', '']))
            self.assertEqual((saved.get(self.root, 'online.name'), saved.get(self.root, 'display.gpu'), saved.get(self.root, 'online.server')), ('Ana ; # 1', None, None))
            saved.put(self.root, 'online.name', 'Bob')
            saved.put(self.root, 'online.server', 'off')
            saved.put(self.root, 'display.gpu', 'GeForce')
            text = (self.root / 'config' / 'settings.ini').read_bytes().decode()
            self.assertEqual(text.split(end), ['; mine', '[Online]', ' Name = Bob', 'name = second', '; server = no', 'server = off', '', '[audio]', 'volume = 3', '', '[display]', 'gpu = GeForce', ''])
            saved.put(self.root, 'online.server', '')
            self.assertIsNone(saved.get(self.root, 'online.server'))


if __name__ == '__main__':
    unittest.main()
