"""The settings folder (engine/core/hle_config.c, config_folder.h): config/ with its version.ini, made on the
first start from WindowSmash's files in the port's folder and an ssbu-recomp install's in its build
folder, once; what display.ini and the online_*.txt files say in settings.ini (engine/core/saved.c); and controllers.ini read in either port's schema (hle_pad.c), rewritten from
ssbu-recomp's in this port's terms. Through tools/dev/configtest.c, on made-up folders: a new
install, each old layout, both at once, a second start, a folder that cannot be written. Built
with the platform's compiler as tests/test_kernel_threads.py builds kerneltest.c; skipped where
there is none."""
from pathlib import Path
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools' / 'repo')]
import cc  # noqa: E402
import saved_settings  # noqa: E402
import settings  # noqa: E402

if os.name == 'nt':
    HAVE_CLANG = os.path.exists(cc.CLANG) or shutil.which(cc.CLANG) is not None
else:
    HAVE_CLANG = shutil.which('clang') is not None and platform.machine() in (('arm64',) if sys.platform == 'darwin' else ('x86_64', 'AMD64'))

SEP = os.sep
GUID = '0300000012340000abcd000000000000'   # (made up)

# ssbu-recomp's controllers.ini, made up, as its program writes it (CRLF)
SR_PADS = '\r\n'.join([
    '; controllers.ini: pads and keyboard (made up)',
    '[general]',
    'layout = auto',
    'deadzone = 0.15',
    'outer_zone = 0.95',
    'trigger_threshold = 0.4',
    'rumble = on',
    'rumble_strength = 0.5',
    'gamecube_style = pro',
    'ignore = 0300000000000000aaaa000000000000',
    'ignore = 0300000000000000bbbb000000000000',
    '',
    '[players]',
    'player1 = auto',
    f'player2 = {GUID}',
    'player3 = none',
    '',
    '[keyboard]',
    'player = 2',
    'A = Z',
    'LSTICK_LEFT = LEFT',
    '',
    f'[device {GUID}]',
    'name = Made-up pad',
    'layout = labels            ; positional | labels | auto',
    'deadzone = 0.2',
    'rumble = off',
    'rumble_strength = 0.8',
    'map.A = south, button7',
    'map.STICK_L = leftstick',
    'map.ZR = righttrigger+',
    'map.LSTICK_LEFT = dpleft',
    'axis.LX = leftx',
    'invert.LY = on',
    '',
    '[type playstation]',
    'rumble_strength = 0.6',
    'map.B = east',
    '',
    '[type joystick]',
    'deadzone = 0.3',
    '']).encode()

# what the game makes of it
SR_PADS_READ = f'''keyboard_player=2 background=1 rumble=1
player 2 = {GUID}
player 3 = none
[device default] layout=0 style=1 deadzone=15 rumble=50 trigger_threshold=40
[device {GUID}] layout=1 style=-1 deadzone=20 rumble=0 trigger_threshold=-1
  A = south
  LSTICK = leftstick
  ZR = righttrigger
[device ps3] layout=-1 style=-1 deadzone=-1 rumble=60 trigger_threshold=-1
  B = east
[device ps4] layout=-1 style=-1 deadzone=-1 rumble=60 trigger_threshold=-1
  B = east
[device ps5] layout=-1 style=-1 deadzone=-1 rumble=60 trigger_threshold=-1
  B = east
'''

SR_GRAPHICS = '\r\n'.join([
    '; graphics.ini (made up)',
    'renderer = vulkan',
    'window = borderless',
    'width = 1600',
    'height = 900',
    'vsync = auto',
    'gpu = 1',
    'resolution_scale = 0.75',
    'stats_overlay = off',
    'player_name = Made Up Name',
    'online_direct = off',
    'online_server = lobby.example:39500',
    '']).encode()

# WindowSmash's files, made up, in the port's folder
WS_FILES = {
    'display.ini': b'; display.ini (made up)\r\nwindow = fullscreen\r\nwidth = 1920\r\n',
    'controllers.ini': b'[general]\nkeyboard_player = 3\n\n[device default]\ndeadzone = 5\n',
    'launcher.ini': b'show_launcher = 0\r\n',
    'online_name.txt': b'Made-up Player\n',
    'online_direct.txt': b'off\n',
}
SERVER = b'# the lobby (made up)\nlobby.example:39421\n'


def build(folder):
    srcs = ['tools/dev/configtest.c', 'engine/core/hle_config.c', 'engine/core/saved.c', 'engine/sdk/hle_settings.c']
    if os.name == 'nt':
        exe = os.path.join(folder, 'configtest.exe')
        cmd = [cc.CLANG, '/nologo', '-DLOG_ALONE', '/O1', *cc.LINK_FLAGS, *cc.CFLAGS, *srcs, '/Fe' + exe, '/Fo' + folder + os.sep,
               '/link', *cc.LINK_OPTIONS]
    else:
        exe = os.path.join(folder, 'configtest')
        layer = ['engine/platform/posix/win32.c']   # (the platform layer)
        if sys.platform == 'darwin':
            layer += ['engine/platform/macos/memory.c', 'engine/platform/macos/platform.c']
        else:
            layer += ['-lpthread']
        cmd = ['clang', '-DLOG_ALONE', '-O1', '-w', '-I', 'engine/platform/macos/include', '-I', 'engine/platform/posix/include', '-I', 'engine', *srcs, *layer,
               '-lm', '-o', exe]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise AssertionError('configtest.c did not build:\n' + r.stdout + r.stderr)
    return exe


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def tree(top):
    """{relative path: bytes} of every file under top."""
    return {p.relative_to(top).as_posix(): p.read_bytes() for p in sorted(top.rglob('*')) if p.is_file()}


@unittest.skipUnless(HAVE_CLANG, 'needs clang on x86-64 Linux or an Apple silicon Mac, or clang-cl on Windows')
class ConfigTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir = tempfile.mkdtemp(prefix='configtest ')
        cls.exe = build(cls.build_dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.build_dir, ignore_errors=True)

    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix='config folder ')
        self.addCleanup(t.cleanup)
        self.top = Path(t.name) / 'Win Smash'
        self.top.mkdir()

    def run_test(self, *args, ok=True, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith('SSBU_')} | extra
        r = subprocess.run([self.exe, *args], cwd=self.top, capture_output=True, text=True, env=env, timeout=60)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def paths(self):
        """The game's paths of the files, after its first call (which makes the folder)."""
        r = self.run_test('paths')
        got = dict(line.split(': ', 1) for line in r.stdout.splitlines())
        return got, r.stderr

    def dump(self, path):
        return self.run_test('dump', str(path)).stdout

    def saved(self, *change, **env):
        """{setting: value} of all that is set, as the game reads it."""
        return dict(line.split('=', 1) for line in self.run_test('saved', *change, **env).stdout.splitlines())

    def settings(self):
        return (self.top / 'config' / 'settings.ini').read_text(encoding='utf-8')

    def version(self):
        return (self.top / 'config' / 'version.ini').read_text()


class FolderTests(ConfigTestCase):
    def config(self, name):
        return 'config' + SEP + name

    def test_new_install(self):
        got, _ = self.paths()
        self.assertEqual(got, {'settings': self.config('settings.ini'), 'controllers': self.config('controllers.ini'), 'launcher': self.config('launcher.ini')})
        self.assertEqual(sorted(tree(self.top)), ['config/settings.ini', 'config/version.ini'])
        self.assertEqual(self.saved(), {})
        self.assertNotIn('=', self.settings())   # (only what the player set)
        text = self.version()
        self.assertIn('\nversion = 1\n', text.replace('\r\n', '\n'))
        self.assertTrue(text.replace('\r\n', '\n').rstrip().endswith('[migrated]'), text)   # (nothing copied)

    def test_defaults_written_in_the_folder(self):
        r = self.run_test('load')
        self.assertIn('path: ' + self.config('controllers.ini'), r.stdout)
        self.assertIn('keyboard_player=1 background=1 rumble=1', r.stdout)
        text = (self.top / 'config' / 'controllers.ini').read_text()
        self.assertTrue(text.startswith('; controllers.ini: how pads become players.'), text[:80])
        self.assertFalse((self.top / 'controllers.ini').exists())

    def test_windowsmash_layout(self):
        for name, data in WS_FILES.items():
            write(self.top / name, data)
        write(self.top / 'online_server.txt', SERVER)
        before = tree(self.top)
        got, err = self.paths()
        after = tree(self.top)
        for name in before:   # (the old files stay as they were)
            self.assertEqual(after[name], before[name], name)
        for name in ('controllers.ini', 'launcher.ini'):
            self.assertEqual(after['config/' + name], WS_FILES[name], name)
        for name in ('display.ini', 'online_name.txt', 'online_direct.txt'):   # (in settings.ini now, and put away)
            self.assertEqual(after['config/old/' + name], WS_FILES[name], name)
            self.assertNotIn('config/' + name, after)
        self.assertEqual(self.saved(), {'display.window': 'fullscreen', 'display.width': '1920', 'online.name': 'Made-up Player', 'online.direct': 'off',
                                        'online.server': 'lobby.example:39421'})
        self.assertNotIn('server', self.settings())   # (the port's own file, read where it is)
        self.assertIn('settings.ini: 4 settings carried over', err)
        self.assertIn('windowsmash = display.ini, controllers.ini, launcher.ini, online_name.txt, online_direct.txt', self.version())
        self.assertIn('[config] copied display.ini, controllers.ini', err)
        self.assertIn('keyboard_player=3', self.run_test('load').stdout)

    def test_second_start(self):
        for name, data in WS_FILES.items():
            write(self.top / name, data)
        write(self.top / 'online_server.txt', SERVER)
        self.paths()
        first = tree(self.top)
        write(self.top / 'display.ini', b'window = windowed\n')   # (the old file edited: not copied again)
        got, err = self.paths()
        after = tree(self.top)
        self.assertEqual(after['config/settings.ini'], first['config/settings.ini'])
        self.assertEqual(after['config/version.ini'], first['config/version.ini'])
        self.assertNotIn('[config]', err)
        self.assertEqual(self.saved('online.server', 'off')['online.server'], 'off')   # (one of its own: that one from now on)
        self.assertEqual((self.top / 'online_server.txt').read_bytes(), SERVER)

    def test_everything_an_install_had_is_carried_over(self):
        """Each saved setting of the table, from the file and key it had, with a value of its own."""
        rows = [p for kind, p in settings.table() if kind == 'SAVED']
        files, want = {}, {}
        for n, (section, key, file, old, *_rest) in enumerate(rows):
            want[f'{section}.{key}'] = f'value {n}'
            files.setdefault(file, []).append(f'{old} = value {n}   ; said here' if old else f'# a comment\nvalue {n}')
        for file, lines in files.items():
            head = '[opensmash]\n' if file == 'launcher.ini' else ''
            write(self.top / 'config' / file, (head + '\n'.join(lines) + '\n').encode())
        write(self.top / 'config' / 'version.ini', b'version = 1\n')
        self.paths()
        self.assertEqual(self.saved(), want)
        self.assertEqual(sorted(p.name for p in (self.top / 'config').iterdir()), ['launcher.ini', 'old', 'settings.ini', 'version.ini'])
        before = self.settings()
        self.paths()
        self.assertEqual(self.settings(), before)

    def test_settings_the_launcher_wrote_first_stand(self):
        write(self.top / 'config' / 'settings.ini', b'[display]\nwindow = borderless\n')
        for name, data in WS_FILES.items():
            write(self.top / name, data)
        self.paths()
        got = self.saved()
        self.assertEqual((got['display.window'], got['display.width'], got['online.name']), ('borderless', '1920', 'Made-up Player'))

    def test_old_files_as_the_game_read_them(self):
        """A key that is there twice: the last. The v0.3.0 alphas' renderer = d3d11 under the menu's own choice (#429). Not used any more: left out."""
        write(self.top / 'display.ini', b'width = 800\nwidth = 900\nrenderer = d3d11\nrenderer_menu = vulkan\nrunahead = 2\n')
        self.assertEqual(self.saved(), {'display.width': '900', 'display.renderer': 'vulkan'})
        self.assertNotIn('runahead', self.settings())
        for text, want in (('renderer = d3d11\n', 'd3d11'), ('renderer_menu = direct3d11\nrenderer = D3D11\n', 'direct3d11'), ('renderer = auto\nrenderer_menu = direct3d11\n', 'auto'),
                           ('renderer = vulkan\nrenderer_menu = direct3d11\n', 'vulkan')):
            shutil.rmtree(self.top)
            write(self.top / 'display.ini', text.encode())
            self.assertEqual(self.saved().get('display.renderer', 'auto'), want, text)

    def test_a_change_keeps_the_rest(self):
        self.paths()
        text = '; mine\n[display]\n; why\nwindow = windowed\nfuture = 1\n\n[online]\nname = A # B ; C\n'
        write(self.top / 'config' / 'settings.ini', text.encode())
        self.assertEqual(self.saved()['online.name'], 'A # B ; C')
        self.saved('display.window', 'fullscreen')
        self.saved('audio.volume', '40')
        self.assertEqual(self.settings(), text.replace('windowed', 'fullscreen') + '\n[audio]\nvolume = 40\n')
        self.saved('audio.volume', '-')
        self.assertNotIn('volume', self.settings())

    def test_a_tests_own_display_file(self):
        write(self.top / 'mine.ini', b'window = borderless   ; here\n')
        self.assertEqual(self.saved(SSBU_DISPLAY='mine.ini'), {'display.window': 'borderless'})
        self.assertEqual(self.saved(), {})

    def test_old_files_are_read_while_settings_cannot_be_written(self):
        for name, data in WS_FILES.items():
            write(self.top / name, data)
        self.paths()
        (self.top / 'config' / 'settings.ini').unlink()
        (self.top / 'config' / 'settings.ini').mkdir()   # (what no program can replace with a file)
        for name in ('display.ini', 'online_name.txt'):
            write(self.top / 'config' / name, WS_FILES[name])
        got = self.saved()
        self.assertEqual((got['display.window'], got['online.name']), ('fullscreen', 'Made-up Player'))
        self.assertTrue((self.top / 'config' / 'display.ini').exists(), 'put away only when settings.ini has it')

    def sr_install(self, folder='build'):
        write(self.top / folder / 'config' / 'controllers.ini', SR_PADS)
        write(self.top / folder / 'config' / 'graphics.ini', SR_GRAPHICS)
        write(self.top / folder / 'config' / 'dlc.txt', b'made up\n')
        (self.top / folder / 'work').mkdir(parents=True, exist_ok=True)

    def test_ssbu_recomp_layout(self):
        self.sr_install()
        before = tree(self.top)
        got, err = self.paths()
        after = tree(self.top)
        for name in before:
            self.assertEqual(after[name], before[name], name)
        self.assertEqual(after['config/ssbu-recomp/controllers.ini'], SR_PADS)
        self.assertEqual(after['config/ssbu-recomp/graphics.ini'], SR_GRAPHICS)
        self.assertNotIn('config/ssbu-recomp/dlc.txt', after)   # (not a setting: the DLC the installer found)
        self.assertIn(f'ssbu-recomp = build{SEP}config: controllers.ini, graphics.ini', self.version())
        # controllers.ini in this port's terms, read as ssbu-recomp's was
        self.assertEqual(self.dump(self.top / 'config' / 'controllers.ini'), SR_PADS_READ)
        pads = after['config/controllers.ini'].decode()
        self.assertTrue(pads.startswith('; controllers.ini: how pads become players.'), pads[:80])
        for kept in ('outer_zone = 95', 'ignore = 0300000000000000aaaa000000000000', 'ignore = 0300000000000000bbbb000000000000',
                     'A = Z', 'name = Made-up pad', '; map.A = south, button7', 'map.LSTICK_LEFT = dpleft', 'axis.LX = leftx',
                     '[type joystick]'):
            self.assertIn(kept, pads)
        self.assertNotIn('\nmap.A =', pads)   # (carried over: A = south)
        # graphics.ini's keys, the name and direct connections in settings.ini
        self.assertEqual(self.saved(), {'display.window': 'borderless', 'display.width': '1600', 'display.height': '900', 'display.pacing': 'display',
                                        'display.render_scale': '0.75', 'display.overlay': '0', 'online.name': 'Made Up Name', 'online.direct': 'off'})
        # (not gpu, a number in ssbu-recomp's list of devices; not its lobby, which talks another protocol)
        # and once only
        self.paths()
        self.assertEqual(tree(self.top), after)

    def test_ssbu_recomp_elsewhere(self):
        """Its build folder where its build_location.txt says, or in the staged tree's ssbu-recomp/."""
        other = self.top.parent / 'Big Disk' / 'SSBU build'
        write(other / 'config' / 'graphics.ini', SR_GRAPHICS)
        write(self.top / 'build_location.txt', f'"{other}"\r\n'.encode())
        self.paths()
        self.assertIn(f'ssbu-recomp = {other}{SEP}config: graphics.ini', self.version())
        self.assertEqual(self.saved()['display.width'], '1600')
        self.assertFalse((self.top / 'config' / 'controllers.ini').exists())   # (none there: written with the defaults later)

        shutil.rmtree(self.top / 'config')
        (self.top / 'build_location.txt').unlink()
        self.sr_install('ssbu-recomp/build')
        self.paths()
        self.assertIn(f'ssbu-recomp = ssbu-recomp{SEP}build{SEP}config: controllers.ini, graphics.ini', self.version())
        self.assertEqual(self.dump(self.top / 'config' / 'controllers.ini'), SR_PADS_READ)

    def test_both_layouts(self):
        """WindowSmash's files are the base; ssbu-recomp's fill in what it has not."""
        self.sr_install()
        for name in ('display.ini', 'controllers.ini'):
            write(self.top / name, WS_FILES[name])
        got, err = self.paths()
        after = tree(self.top)
        self.assertEqual(self.saved(), {'display.window': 'fullscreen', 'display.width': '1920', 'online.name': 'Made Up Name',   # (WindowSmash had none)
                                        'online.direct': 'off'})
        self.assertEqual(after['config/controllers.ini'], WS_FILES['controllers.ini'])
        self.assertEqual(after['config/ssbu-recomp/controllers.ini'], SR_PADS)   # (kept)
        self.assertIn('is the one in use; ssbu-recomp', err)
        version = self.version()
        self.assertIn('windowsmash = display.ini, controllers.ini\n', version.replace('\r\n', '\n'))
        self.assertIn('ssbu-recomp = build', version)

    def test_newer_folder(self):
        write(self.top / 'config' / 'version.ini', b'version = 2\n')
        write(self.top / 'display.ini', WS_FILES['display.ini'])
        got, err = self.paths()
        self.assertEqual(got['settings'], self.config('settings.ini'))
        self.assertIn('newer than this program', err)
        self.assertFalse((self.top / 'config' / 'display.ini').exists())

    def test_folder_that_cannot_be_made(self):
        write(self.top / 'display.ini', WS_FILES['display.ini'])
        write(self.top / 'config', b'a file where the folder would go\n')
        got, err = self.paths()
        self.assertEqual(got['settings'], 'settings.ini')   # (the old layout, this start)
        self.assertEqual(self.saved('audio.volume', '30')['display.window'], 'fullscreen')
        self.assertIn('the settings files stay where they were', err)
        (self.top / 'config').unlink()   # (the next start can: what was set meanwhile comes along)
        self.assertEqual(self.saved(), {'display.window': 'fullscreen', 'display.width': '1920', 'audio.volume': '30'})

    def test_half_done_is_taken_back(self):
        """A start that cannot finish removes what it copied, so the next one copies the files as they are then."""
        for name, data in WS_FILES.items():
            write(self.top / name, data)
        self.sr_install()
        write(self.top / 'config' / 'ssbu-recomp', b'a file where its folder would go\n')
        got, err = self.paths()
        self.assertEqual(got['controllers'], 'controllers.ini')
        self.assertEqual(sorted(p for p in tree(self.top) if p.startswith('config/')), ['config/ssbu-recomp'])
        (self.top / 'config' / 'ssbu-recomp').unlink()
        got, _ = self.paths()
        self.assertEqual(got['controllers'], self.config('controllers.ini'))
        self.assertEqual((self.top / 'config' / 'controllers.ini').read_bytes(), WS_FILES['controllers.ini'])

    @unittest.skipIf(os.name == 'nt' or (hasattr(os, 'geteuid') and os.geteuid() == 0),
                     'a read-only folder: POSIX permissions, as another user than root')
    def test_read_only_folder(self):
        for name, data in WS_FILES.items():
            write(self.top / name, data)
        before = tree(self.top)
        self.top.chmod(0o555)
        self.addCleanup(self.top.chmod, 0o755)
        got, err = self.paths()
        self.assertEqual(got['settings'], 'settings.ini')
        self.assertEqual(tree(self.top), before)
        self.top.chmod(0o755)
        (self.top / 'config').mkdir()   # (a folder of its own that cannot be written)
        (self.top / 'config').chmod(0o555)
        self.addCleanup((self.top / 'config').chmod, 0o755)
        got, err = self.paths()
        self.assertEqual(got['settings'], 'settings.ini')
        self.assertEqual(list((self.top / 'config').iterdir()), [])


@unittest.skipUnless(shutil.which('dotnet'), 'needs the .NET SDK')
class AppAndGameTests(ConfigTestCase):
    """The launcher (OpenSmash.Core/SavedSettings.cs, through tests/core's program), the scripts (tools/saved_settings.py) and the
    game on one folder: any of them may carry the old files over, and each reads what another wrote."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        out = os.path.join(cls.build_dir, 'app')
        r = subprocess.run(['dotnet', 'build', 'tests/core/OpenSmash.Core.Tests.csproj', '-v', 'q', '--nologo', '-o', out], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            raise AssertionError('tests/core did not build:\n' + r.stdout + r.stderr)
        cls.app = os.path.join(out, 'OpenSmash.Core.Tests.dll')

    def app_saved(self, *change):
        env = {k: v for k, v in os.environ.items() if not k.startswith('SSBU_')}
        r = subprocess.run(['dotnet', self.app, 'saved', str(self.top), *change], cwd=self.top, capture_output=True, text=True, encoding='utf-8', env=env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return dict(line.split('=', 1) for line in r.stdout.splitlines())

    INSTALLS = {
        'in config': {'config/version.ini': 'version = 1\n', 'online_server.txt': '# the lobby\nauto\n', 'config/online_name.txt': '# name\nBob #1 ; two\n',
                      'config/display.ini': '; mine\nwindow = borderless   ; here\nwidth = 800\nwidth = 900\nui_language = de\nrenderer = d3d11\nrenderer_menu = vulkan\nrunahead = 2\nvolume = 60\nhide_cursor = 1\naspect = 16:9\n',
                      'config/online_rooms_relay.txt': 'on\n', 'config/online_server.txt': 'my.host:39420 abc\n', 'config/online_direct.txt': 'off\n', 'config/server_region.txt': 'sa\n', 'config/online_delay.txt': '3\n',
                      'config/launcher.ini': '[opensmash]\nhot_reload_mod_assets = 1\ncode = x\n', 'config/controllers.ini': '[general]\nrumble = 0\n'},
        'before config': {'display.ini': 'window = fullscreen\noverlay = 2\n', 'online_server.txt': 'lan\n', 'online_name.txt': 'Ana\n'},
        'new': {'online_server.txt': '# the lobby\nauto\n'},
        'old files beside config': {'config/version.ini': 'version = 1\n', 'online_direct.txt': 'off\n', 'online_server.txt': 'lan\n', 'display.ini': 'window = fullscreen\n'},
    }

    def test_either_first(self):
        for name, files in self.INSTALLS.items():
            got = {}
            for first in ('app', 'game', 'script'):
                shutil.rmtree(self.top)
                for file, text in files.items():
                    write(self.top / file, text.encode())
                if first == 'game':
                    self.paths()   # (its start: carried over)
                    self.saved('audio.volume', '40')
                else:
                    if first == 'app':
                        self.app_saved('audio.volume', '40')
                    else:
                        saved_settings.put(str(self.top), 'audio.volume', '40')
                    self.paths()
                said = self.saved()
                self.assertEqual({n: v for n in saved_settings.ROWS if (v := saved_settings.get(str(self.top), n))}, said, name)
                self.assertEqual(self.app_saved(), said, f'{name}: read by both, {first} first')
                self.assertEqual(said['audio.volume'], '40')
                self.assertEqual('display.window' in said, name in ('in config', 'before config'))
                got[first] = {f: data.replace(b'\r\n', b'\n') for f, data in tree(self.top).items()}
            self.assertEqual(got['app'], got['game'], name)
            self.assertEqual(got['script'], got['game'], name)
            self.assertEqual([n in said for n in ('display.hide_cursor', 'display.aspect', 'online.rooms_relay')], [False, False, name == 'in config'])   # (the game wrote display.ini full of defaults: those are no choice)

    def test_one_writes_the_other_reads(self):
        self.saved('online.name', 'Ana # 2')
        self.assertEqual(self.app_saved()['online.name'], 'Ana # 2')
        self.app_saved('online.name', 'Bob ; 3')
        self.app_saved('display.window', 'borderless')
        self.saved('display.width', '900')
        self.assertEqual(self.saved(), {'online.name': 'Bob ; 3', 'display.window': 'borderless', 'display.width': '900'})
        self.assertEqual(self.app_saved(), self.saved())
        self.app_saved('online.name', '-')
        self.assertNotIn('online.name', self.saved())


class ControllersTests(ConfigTestCase):
    def test_this_ports_schema(self):
        write(self.top / 'c.ini', b'[general]\nkeyboard_player = 0\nbackground = 0\nrumble = 0\n[players]\n4 = DualSense\n'
                                  b'[device default]\nlayout = labels\ndeadzone = 10\ntrigger_threshold = 30\nZR = rightshoulder, misc1\n'
                                  b'[device ps5]\nrumble = 70\nstyle = pro\n')
        self.assertEqual(self.dump(self.top / 'c.ini'), 'keyboard_player=0 background=0 rumble=0\nplayer 4 = DualSense\n'
                         '[device default] layout=1 style=-1 deadzone=10 rumble=-1 trigger_threshold=30\n  ZR = rightshoulder, misc1\n'
                         '[device ps5] layout=-1 style=1 deadzone=-1 rumble=70 trigger_threshold=-1\n')

    def test_ssbu_recomps_schema(self):
        write(self.top / 'c.ini', SR_PADS)
        r = self.run_test('dump', str(self.top / 'c.ini'))
        self.assertEqual(r.stdout, SR_PADS_READ)
        self.assertNotIn('unknown', r.stderr)   # (what has nothing to stand for here is passed over quietly)
        write(self.top / 'd.ini', b'[general]\nrumble = off\n[keyboard]\nplayer = none\n[type switch]\nlayout = label\n')
        self.assertEqual(self.dump(self.top / 'd.ini'), 'keyboard_player=0 background=1 rumble=0\n'
                         '[device default] layout=-1 style=-1 deadzone=-1 rumble=-1 trigger_threshold=-1\n'
                         + ''.join(f'[device {t}] layout=1 style=-1 deadzone=-1 rumble=-1 trigger_threshold=-1\n'
                                   for t in ('switchpro', 'joyconleft', 'joyconright', 'joyconpair')))

    def test_both_schemas_this_ports_keys_win(self):
        write(self.top / 'c.ini', f'[device {GUID}]\ndeadzone = 12\nrumble = 40\nB = west\n[keyboard]\nplayer = 4\n'
                                  f'[general]\nkeyboard_player = 2\n[device {GUID}]\ndeadzone = 0.3\nrumble_strength = 0.9\nmap.B = east\n'
                                  f'map.X = north\n'.encode())
        self.assertEqual(self.dump(self.top / 'c.ini'), 'keyboard_player=2 background=1 rumble=1\n'
                         '[device default] layout=-1 style=-1 deadzone=-1 rumble=-1 trigger_threshold=-1\n'
                         f'[device {GUID}] layout=-1 style=-1 deadzone=12 rumble=40 trigger_threshold=-1\n  B = west\n  X = north\n')

    def test_conversion_round_trip(self):
        """Rewritten, the file reads as it did; the settings menu's changes then go in as in any of this port's files."""
        write(self.top / 'sr.ini', SR_PADS)
        self.run_test('convert', str(self.top / 'sr.ini'), str(self.top / 'c.ini'))
        self.assertFalse((self.top / 'c.ini.new').exists())
        self.assertEqual(self.dump(self.top / 'c.ini'), SR_PADS_READ)
        self.assertEqual(self.dump(self.top / 'sr.ini'), SR_PADS_READ)   # (its own file untouched)
        self.assertEqual((self.top / 'sr.ini').read_bytes(), SR_PADS)
        c = str(self.top / 'c.ini')
        self.run_test('set', c, f'device {GUID}', 'deadzone', '25')   # (as the menu: the pad's dead zone, its player, the keyboard)
        self.run_test('set', c, 'players', '2', '-')
        self.run_test('set', c, 'general', 'keyboard_player', '1')
        self.run_test('set', c, f'device {GUID}', 'A', '-')            # (the pad's buttons back to the defaults)
        got = self.dump(self.top / 'c.ini')
        self.assertIn(f'[device {GUID}] layout=1 style=-1 deadzone=25 rumble=0 trigger_threshold=-1\n  LSTICK', got)
        self.assertNotIn('  A = ', got)   # (nothing of ssbu-recomp's brings it back)
        self.assertNotIn('player 2 =', got)
        self.assertTrue(got.startswith('keyboard_player=1 '), got)
        text = (self.top / 'c.ini').read_text()
        for kept in ('outer_zone = 95', 'A = Z', 'axis.LX = leftx', '; map.A = south, button7'):   # (kept through the changes)
            self.assertIn(kept, text)
        self.run_test('convert', str(self.top / 'c.ini'), str(self.top / 'again.ini'))   # (this port's file: as it reads)
        self.assertEqual(self.dump(self.top / 'again.ini'), got)

    def test_keyboard_keys(self):
        """[keyboard]: this file's keys, the default file's (today's keys: nothing differs), and ssbu-recomp's
        [keyboard] carried over by the conversion (STICK_L as LSTICK; its movement kept as written)."""
        write(self.top / 'c.ini', b'[keyboard]\nA = Space, J\nLSTICK_LEFT = A\nLSTICK_RIGHT = d\nL = none\nUP = Num8\n')
        self.assertEqual(self.dump(self.top / 'c.ini'), 'keyboard_player=1 background=1 rumble=1\nkey A = Space, J\nkey L = none\n'
                         'key UP = Num8\nkey LSTICK_LEFT = A\nkey LSTICK_RIGHT = D\n'
                         '[device default] layout=-1 style=-1 deadzone=-1 rumble=-1 trigger_threshold=-1\n')
        r = self.run_test('load')   # (the default file written: its [keyboard] is today's keys)
        self.assertNotIn('key ', r.stdout)
        self.assertIn('[keyboard]\n', (self.top / 'config' / 'controllers.ini').read_text())
        self.assertIn('\nA = Z\n', (self.top / 'config' / 'controllers.ini').read_text())
        sr = '\r\n'.join(['[keyboard]', 'player = 3', 'A = Z', 'B = X', 'L = Q', 'R = E', 'ZL = A', 'ZR = S', 'STICK_L = none',
                          'STICK_R = T', 'LEFT = J', 'UP = I', 'LSTICK_LEFT = LEFT', 'RSTICK_LEFT = none', 'movement = ssf2', '']).encode()
        write(self.top / 'sr.ini', sr)
        want = ('keyboard_player=3 background=1 rumble=1\nmovement = ssf2\nkey RSTICK = T\nkey L = Q\nkey R = E\nkey ZL = A\nkey ZR = S\n'
                'key LEFT = J\nkey UP = I\nkey RSTICK_LEFT = none\n'
                '[device default] layout=-1 style=-1 deadzone=-1 rumble=-1 trigger_threshold=-1\n')
        r = self.run_test('dump', str(self.top / 'sr.ini'))
        self.assertEqual(r.stdout, want)
        self.assertNotIn('unknown', r.stderr)
        self.run_test('convert', str(self.top / 'sr.ini'), str(self.top / 'c2.ini'))
        keys_part = want.split('[device default]')[0]   # (the written file has the defaults' [device default] too)
        self.assertEqual(self.dump(self.top / 'c2.ini').split('[device default]')[0], keys_part)
        text = (self.top / 'c2.ini').read_text()
        self.assertIn('\nL = Q\n', text)          # (in place of the default's line, in [keyboard])
        self.assertNotIn('\nL = A\n', text)
        self.assertIn('movement = ssf2', text)    # (nothing here for it yet: kept as written)
        self.run_test('set', str(self.top / 'c2.ini'), 'keyboard', 'L', '-')   # (the menu's Delete: the default again)
        self.assertNotIn('key L =', self.dump(self.top / 'c2.ini'))
        self.run_test('set', str(self.top / 'c2.ini'), 'keyboard', 'A', 'Space')   # (the menu's new key)
        self.assertIn('key A = Space\n', self.dump(self.top / 'c2.ini'))

    def test_first_start(self):
        """pad_start itself, not only the parser: what the file does not say is unset (-1) from the first start on, the right
        stick's own outer zone too, and reading the file again (the settings menu) changes nothing."""
        unset = 'deadzone_r=-1 outer_r=-1 invert=-1 stick_taunts=-1 dpad_moves=-1\nread again: the same\n'
        self.top.joinpath('config').mkdir()
        file = self.top / 'config' / 'controllers.ini'
        for text, left in ((b'[general]\nrumble = 1\n', 'deadzone=-1 outer=-1 '), (b'[device default]\ndeadzone = 5\nouter_zone = 90\n', 'deadzone=5 outer=90 ')):
            with self.subTest(text=text):
                write(file, text)
                self.assertEqual(self.run_test('start', SSBU_VK_WARM_ONLY='1').stdout, left + unset)
        write(file, b'[device default]\nouter_zone_right = 80\n')
        self.assertIn('deadzone_r=-1 outer_r=80 ', self.run_test('start', SSBU_VK_WARM_ONLY='1').stdout)

    def test_leverless_keys(self):
        """[leverless]: the keys of movement = leverless, apart from [keyboard]'s, whichever is in use."""
        write(self.top / 'c.ini', b'[keyboard]\nmovement = leverless\nA = J\n[leverless]\nMODX = Space\nR = LBracket\nZR = Semicolon\nWALK = Z\n')
        r = self.run_test('dump', str(self.top / 'c.ini'))
        self.assertEqual(r.stdout.split('[device default]')[0],
                         'keyboard_player=1 background=1 rumble=1\nmovement = leverless\nkey A = J\nleverless R = LBracket\nleverless MODX = Space\n')
        self.assertIn("unknown setting 'WALK'", r.stderr)
        r = self.run_test('load')   # (the default file: nothing differs there either)
        self.assertNotIn('leverless', r.stdout)
        self.assertIn('\n[leverless]\n', (self.top / 'config' / 'controllers.ini').read_text())
        self.assertIn('\nmovement = full\n', (self.top / 'config' / 'controllers.ini').read_text())

    def test_movement_default(self):
        """Full is what a new file has, and a file with no movement line; leverless only where the line asks for it, here and
        through the conversion of ssbu-recomp's file."""
        cases = ((b'[keyboard]\nplayer = 2\nA = Z\n', 'full'), (b'[keyboard]\nSTICK_L = T\n', 'full'),
                 (b'[keyboard]\nplayer = 2\n', 'full'), (b'[general]\nkeyboard_player = 2\n', 'full'),
                 (b'[keyboard]\nA = Z\nmovement = leverless\n', 'leverless'), (b'[keyboard]\nmovement = full\n', 'full'))
        for i, (text, movement) in enumerate(cases):
            with self.subTest(text=text):
                write(self.top / 'm.ini', text)
                self.run_test('convert', str(self.top / 'm.ini'), str(self.top / f'to{i}.ini'))
                self.assertIn(f'\nmovement = {movement}\n', (self.top / f'to{i}.ini').read_text())
                for name in ('m.ini', f'to{i}.ini'):
                    self.assertEqual('movement = leverless\n' in self.dump(self.top / name), movement == 'leverless', name)

    def test_unknown_keys_kept_on_rewrite(self):
        write(self.top / 'c.ini', b'[general]\r\nkeyboard_player = 1\r\nmade_up = 7   ; a key of a later version\r\n'
                                  b'[device default]\r\nfuture = x\r\n')
        r = self.run_test('dump', str(self.top / 'c.ini'))
        self.assertIn("unknown setting 'made_up'", r.stderr)
        self.run_test('set', str(self.top / 'c.ini'), 'general', 'keyboard_player', '2')
        self.assertEqual((self.top / 'c.ini').read_bytes(), b'[general]\r\nkeyboard_player = 2\r\nmade_up = 7   ; a key of a later version\r\n'
                                                            b'[device default]\r\nfuture = x\r\n')


if __name__ == '__main__':
    unittest.main()
