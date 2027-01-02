"""The build system (tools/build, `dev`): what it promises, checked without a compiler or game files where it can be."""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import types
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import saved_settings  # noqa: E402
from build import app, bench, engine, game, identity, live, ninja, play, testing, toolchain, workspace  # noqa: E402


class Case(unittest.TestCase):
    def folder(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        return t.name


class Workspace(Case):
    def test_everything_is_under_one_folder(self):
        for p in (workspace.game("dump"), workspace.engine("dev"), workspace.run("dev"), workspace.toolchain("x")):
            self.assertTrue(p.startswith(workspace.WORK + os.sep), p)

    def test_a_profile_cannot_leave_it(self):
        for bad in ("..", "a/b", "a\\b", "", "C:"):
            with self.assertRaises(ValueError):
                workspace.run(bad)

    def test_an_unchanged_file_is_not_written(self):
        f = os.path.join(self.folder(), "a", "b.txt")
        self.assertTrue(workspace.write_if_changed(f, "x\n"))
        self.assertFalse(workspace.write_if_changed(f, "x\n"))
        self.assertTrue(workspace.write_if_changed(f, "y\n"))
        self.assertEqual(os.listdir(os.path.dirname(f)), ["b.txt"])


class Toolchain(Case):
    def part(self, **more):
        entry = {"version": "1", "for": "a test", "groups": ["engine"], "licence": "none",
                 "windows": {"url": "https://example.invalid/a.zip", "sha256": "0" * 64, "probe": "bin/tool", **more}}
        return toolchain.Part("tool", entry, "windows")

    def test_every_pin_is_whole(self):
        for system in workspace.SYSTEMS:
            for p in toolchain.parts(system):
                self.assertRegex(p.url, "^https://")
                self.assertRegex(p.digest, "^[0-9a-f]{%d}$" % (64 if p.algorithm == "sha256" else 128), p.name)
                self.assertTrue(p.licence and p.why and p.probe, p.name)

    def test_a_path_out_of_the_folder_is_refused(self):
        p = self.part()
        for bad in ("../x", "a/../../x", "/etc/x", "C:/x", "a\\..\\..\\x"):
            with self.assertRaises(toolchain.Failed, msg=bad):
                toolchain.wanted(p, bad)

    def test_only_what_is_kept_is_unpacked(self):
        folder = self.folder()
        archive = os.path.join(folder, "a.zip")
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("top/bin/tool", "1")
            z.writestr("top/doc/manual", "2")
            z.writestr("else/bin/tool", "3")
        toolchain.unpack(self.part(strip="top/", keep=["bin/.+"]), archive, os.path.join(folder, "out"))
        self.assertEqual([f for _d, _s, f in os.walk(os.path.join(folder, "out"))], [[], ["tool"]])

    def test_a_tar_keeps_its_folders(self):
        folder = self.folder()
        archive = os.path.join(folder, "a.tar.gz")
        with tarfile.open(archive, "w:gz") as t:
            info = tarfile.TarInfo("top/bin/tool")
            info.size = 1
            t.addfile(info, io.BytesIO(b"1"))
        toolchain.unpack(self.part(strip="top/"), archive, os.path.join(folder, "out"))
        self.assertTrue(os.path.isfile(os.path.join(folder, "out", "bin", "tool")))

    def zst(self, folder, size=1):
        """top/bin/tool in a .tar.zst, made by the project's Python as its reader is."""
        plain, archive = os.path.join(folder, "a.tar"), os.path.join(folder, "a.tar.zst")
        with tarfile.open(plain, "w") as t:
            info = tarfile.TarInfo("top/bin/tool")
            info.size = size
            t.addfile(info, io.BytesIO(os.urandom(size)))
        code = ("import sys\ndata = open(sys.argv[1], 'rb').read()\ntry:\n    from compression.zstd import compress\nexcept ImportError:\n"
                "    from zstandard import compress\nopen(sys.argv[2], 'wb').write(compress(data))")
        subprocess.run([toolchain.python(), "-c", code, plain, archive], check=True)
        return archive

    @unittest.skipUnless(toolchain.python_there(), "the project's own Python: dev setup")
    def test_the_projects_python_reads_what_the_starting_one_cannot(self):
        """Python 3.12 without the zstandard package stopped a new PC's `dev setup` at the compiler's archive."""
        folder = self.folder()
        with mock.patch("msvc_deps.zstd_reader", side_effect=ImportError("No module named 'zstandard'")):
            toolchain.unpack(self.part(strip="top/"), self.zst(folder), os.path.join(folder, "out"))
        self.assertTrue(os.path.isfile(os.path.join(folder, "out", "bin", "tool")))

    @unittest.skipUnless(toolchain.python_there(), "the project's own Python: dev setup")
    def test_an_archive_cut_short_is_said(self):
        folder = self.folder()
        archive = self.zst(folder, 1 << 20)
        with open(archive, "r+b") as f:
            f.truncate(1 << 19)
        with self.assertRaises(toolchain.Failed):
            toolchain.unpack(self.part(strip="top/"), archive, os.path.join(folder, "out"))

    def test_the_python_packages_come_before_the_tools(self):
        """One of them opens the compiler's archive."""
        order = []
        with mock.patch.object(toolchain, "python_there", lambda: False), mock.patch.object(toolchain, "make_python", lambda _say: order.append("python")), \
                mock.patch.object(toolchain, "fetch", lambda p, _say: order.append(p.name) or True), mock.patch.object(toolchain, "visual_studio", lambda: True):
            toolchain.setup(["engine"], say=lambda _m: None)
        self.assertEqual(order[0], "python")
        self.assertIn("ninja" if workspace.SYSTEM == "macos" else "llvm", order)   # (a Mac has Apple's compiler)

    def test_another_file_than_the_pinned_one_is_not_kept(self):
        folder = self.folder()

        class Reply(io.BytesIO):
            headers = {}
        with mock.patch.object(workspace, "WORK", folder), mock.patch("urllib.request.urlopen", lambda *_a, **_k: Reply(b"not it")):
            with self.assertRaises(toolchain.Failed):
                toolchain.download(self.part(), lambda _m: None)
        self.assertEqual(os.listdir(os.path.join(folder, "downloads")), [])

    def test_the_callers_variable_wins(self):
        with mock.patch.dict(os.environ, {"OSN_GAME_DIR": "mine"}):
            self.assertNotIn("OSN_GAME_DIR", toolchain.environment())


class Identity(Case):
    def setUp(self):
        identity.of.cache_clear()
        self.addCleanup(identity.of.cache_clear)

    def test_it_is_the_instruction_sets_own_and_steady(self):
        a = identity.of("avx2")
        self.assertRegex(a, "^[0-9a-f]{16}$")
        identity.of.cache_clear()
        self.assertEqual(a, identity.of("avx2"))
        self.assertNotEqual(a, identity.of("x86-64-v2"))

    def test_a_new_native_function_changes_it(self):
        import recomp
        a = identity.of("avx2")
        identity.of.cache_clear()
        with mock.patch.object(recomp, "hle_names", lambda: {"one_more"}):
            self.assertNotEqual(a, identity.of("avx2"))

    def test_a_header_of_the_interface_changes_it_and_its_line_ends_do_not(self):
        import objcache
        folder = self.folder()
        header = os.path.join(folder, "recomp.h")

        def with_text(data):
            with open(header, "wb") as f:
                f.write(data)
            identity.of.cache_clear()
            with mock.patch.object(objcache, "header_files", lambda *_a: [header]):
                return identity.of("avx2")
        self.assertEqual(with_text(b"a\nb\n"), with_text(b"a\r\nb\r\n"))
        self.assertNotEqual(with_text(b"a\n"), with_text(b"b\n"))

    def test_words_about_the_code_are_not_the_code(self):
        a = identity.code("lift.py", b'"""About."""\nx = "# no comment"  # one\n\n\ndef f():\n    """Doc.\n    More."""\n    return 1\n')
        self.assertEqual(a, 'x = "# no comment"\ndef f():\n    return 1')
        self.assertEqual(a, identity.code("lift.py", a.replace("\n", "\r\n").encode()))
        self.assertEqual(identity.code("recomp.py", b"def link():\n    pass\nx = 1\n"), "x = 1")   # (modcache.DRIVER_ONLY)

    def test_both_sides_say_it(self):
        import game_dll
        self.assertIn('rt_game_id[] = "0123456789abcdef"', game_dll.funcs_text(engine.RUNTIME, "0123456789abcdef"))
        self.assertIn('&hooks, "0123456789abcdef", 94};', game_dll.tables_text(engine.RUNTIME, "0123456789abcdef", 0x5e))

    def test_the_side_file(self):
        folder = self.folder()
        self.assertIsNone(identity.recorded(folder))
        identity.record(os.path.join(folder, "ssbu_game.dll"), "abc")
        self.assertEqual(identity.recorded(folder), "abc")


class NinjaFile(Case):
    def test_a_path_with_a_space_and_a_drive(self):
        self.assertEqual(ninja.path("C:\\a b\\$c"), "C$:\\a$ b\\$$c")

    def test_the_file(self):
        out = self.folder()
        f = ninja.File(out, True)
        f.compile("a.c", "obj/a.obj", ["cc", "/c", "a.c"], "a.c")
        f.link("p.exe", ["obj/a.obj"], ["cc", "@p.exe.rsp"], ["x.lib"])
        f.write()
        with open(os.path.join(out, "build.ninja"), encoding="utf-8") as r:
            text = r.read()
        self.assertIn("deps = msvc", text)
        self.assertIn("  cmd = cc /showIncludes /c a.c\n", text)
        self.assertIn("build p.exe: link obj/a.obj | x.lib\n", text)
        with open(os.path.join(out, "compile_commands.json"), encoding="utf-8") as r:
            self.assertEqual(json.load(r)[0]["arguments"], ["cc", "/c", "a.c"])


class Game(Case):
    def test_only_the_games_own_modules_are_brought(self):
        folder, work = self.folder(), self.folder()
        for name in ("exefs/main", "exefs/subsdk0", "exefs/sdk", "nro/lua2cpp_mario.nro", "nro/a_mod.nro", "modules/romfs.cfg", "modules/main.reloc.bin"):
            workspace.write_if_changed(os.path.join(folder, *name.split("/")), "x")
        workspace.write_if_changed(os.path.join(folder, "nro", "bases.txt"), "lua2cpp_mario 1 2 A\na_mod 3 4 B\n")
        workspace.write_if_changed(os.path.join(folder, "skyline", "plugins.json"), json.dumps({"p": {"module": "a_mod"}}))
        with mock.patch.object(workspace, "WORK", work):
            game.bring(folder, lambda _m: None)
        found = sorted(os.path.relpath(os.path.join(d, n), os.path.join(work, "game", "dump")).replace(os.sep, "/")
                       for d, _s, names in os.walk(work) for n in names)
        self.assertEqual(found, ["exefs/main", "exefs/sdk", "exefs/subsdk0", "modules/romfs.cfg", "nro/bases.txt", "nro/lua2cpp_mario.nro"])
        with open(os.path.join(work, "game", "dump", "nro", "bases.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "lua2cpp_mario 1 2 A\n")

    def test_another_folder_is_refused(self):
        with self.assertRaises(game.Failed):
            game.bring(self.folder(), lambda _m: None)


class Play(Case):
    def test_a_run_has_its_own_data_and_no_discord(self):
        env = play.environment("dev", hidden=True)
        self.assertEqual(env["SSBU_DATA_ROOT"], workspace.run("dev"))
        self.assertEqual((env["SSBU_DISCORD"], env["SSBU_BETA_DATA"], env["SSBU_HEADLESS"]), ("0", "0", "1"))

    def test_a_server_that_is_not_this_pc_is_refused(self):
        with mock.patch.dict(os.environ, {"SSBU_LOBBY_SERVER": "play.example.org:7777"}):
            with self.assertRaises(play.Failed):
                play.environment("dev")
        for here in ("127.0.0.1", "127.0.0.1:7777", "http://localhost:80/x", "[::1]:7", ""):
            self.assertTrue(play.local(here), here)
        for there in ("127.0.0.1.example.org", "example.org", "10.0.0.2:1", "https://example.org/127.0.0.1"):
            self.assertFalse(play.local(there), there)


class App(Case):
    """`dev app`: a test install that reaches neither the official servers nor a player's install."""
    def test_nothing_goes_out(self):
        with mock.patch.dict(os.environ, {"SSBU_NET_RELAY": "play.example.org:1", "OPENSMASH_UPDATE": "force", "OSN_GAME_DIR": "x", "SSBU_CLANG": "c"}):
            env = app.environment(app.install())
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "OPENSMASH_SUPABASE_URL", "SSBU_OFFICIAL_LOBBY"):
            self.assertTrue(play.local(env[name]), name)
        self.assertEqual((env["OPENSMASH_UPDATE"], env["OPENSMASH_SETUP_REPORTS"], env["OPENSMASH_BETA_DATA"], env["SSBU_DISCORD"]), ("off", "0", "0", "0"))
        self.assertEqual(env["SSBU_CLANG"], "c")
        self.assertNotIn("SSBU_NET_RELAY", env)
        self.assertNotIn("OSN_GAME_DIR", env)

    def test_all_it_writes_is_in_the_workspace(self):
        env = app.environment(app.install())
        for p in (app.install(), env["OPENSMASH_SETTINGS_DIR"], env["OPENSMASH_ARENA_INSTALL_PATH_FILE"]):
            self.assertTrue(p.startswith(workspace.WORK + os.sep), p)

    def test_its_lobby_is_off(self):
        """A new test install, one from before settings.ini, and one whose setting was taken out: offline, in what the game reads."""
        root = self.folder()
        for start in ({}, {"config/version.ini": "version = 1\n", "config/online_server.txt": "off\n"}, {"config/version.ini": "version = 1\n", "config/settings.ini": "[audio]\nvolume = 3\n"},
                      {"config/version.ini": "version = 1\n", "online_server.txt": "auto\n"}):
            shutil.rmtree(root, ignore_errors=True)
            for file, text in start.items():
                os.makedirs(os.path.dirname(os.path.join(root, file)), exist_ok=True)
                with open(os.path.join(root, file), "w") as f:
                    f.write(text)
            app.settings(root)
            self.assertEqual(saved_settings.get(root, "online.server"), "off", start)


class StartedAgain(Case):
    """A game that starts itself again ends with 0 as a process of another number: a run must wait for that one, and end it."""

    @unittest.skipUnless(os.name == "nt", "elsewhere it keeps its process")
    def test_the_second_one_is_followed_and_ended(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            log = os.path.join(folder, "log.txt")
            code = ("import subprocess, sys; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
                    "print('[settings] started again as process', p.pid)")
            with open(log, "wb") as out:
                run = play.Game(subprocess.Popen([getattr(sys, "_base_executable", sys.executable), "-c", code], stdout=out), log)
            with self.assertRaises(subprocess.TimeoutExpired):
                run.wait(3)
            self.assertIsInstance(run.process, play.Process)
            play.stop(run)
            self.assertIsNotNone(run.poll())


class Live(Case):
    def test_a_log_is_followed_over_runs(self):
        file, said = os.path.join(self.folder(), "log.txt"), []

        def write(text, how="ab"):
            with open(file, how) as f:
                f.write(text)
        view = live.Log(file)
        view.show(said.append)   # (no file yet)
        write(b"[boot] one\r\n[vulkan] made in play: program x\nha")
        view.show(said.append)
        self.assertEqual((said, view.hidden), (["[boot] one"], 1))
        write(b"lf\n")
        view.show(said.append)
        write(b"[boot] two\nend", "wb")   # (a new run)
        view.show(said.append, last=True)
        self.assertEqual(said, ["[boot] one", "half", "[boot] two", "end"])

    def test_nothing_is_drawn_into_a_file(self):
        with mock.patch.object(live, "on", lambda: False), mock.patch("builtins.print") as printed:
            live.status("x", 0)
            live.clear()
            self.assertEqual(live.painted("*** stopped"), "*** stopped")
        printed.assert_not_called()

    def test_a_test_alone_is_heard_as_it_runs(self):
        heard = []
        r = testing.one(("t", [sys.executable, "-c", "print('a'); print('b'); raise SystemExit(1)"], ()), 10, heard.append)
        self.assertEqual((heard, r["result"]), (["a", "b"], "fail"))


class Watched(Case):
    """`dev run` and `dev log --pid`: the exit code and the last words of the game, a made-up one here."""
    def watched(self, code, everything=False, seconds=None):
        cli, said = engine.load("osn_cli", os.path.join(ROOT, "tools", "dev", "cli.py"), []), []
        log = os.path.join(self.folder(), "log.txt")
        with open(log, "wb") as out:
            process = subprocess.Popen([sys.executable, "-u", "-c", code], stdout=out)
        with mock.patch.object(cli, "say", said.append):
            return cli.watched(play.Game(process, log), live.Log(log, everything), seconds), said

    def test_the_exit_code_and_a_last_line_without_its_end(self):
        code, said = self.watched("print('[boot] one'); print('[vulkan] program cost: x'); print('[exit] code 4: why', end=''); raise SystemExit(4)")
        self.assertEqual((code, said[:2], said[-1]), (4, ["[boot] one", "[exit] code 4: why"], "ended, exit 4"))
        self.assertIn("1 lines about single shaders not shown", said[2])

    def test_all_hides_nothing(self):
        self.assertEqual(self.watched("print('[vulkan] program cost: x')", True), (0, ["[vulkan] program cost: x", "ended, exit 0"]))

    def test_one_that_is_stopped_has_its_last_line_shown_too(self):
        code, said = self.watched("import time; print('one'); print('half', end=''); time.sleep(60)", seconds=2)
        self.assertEqual((code, said), (0, ["one", "half", "stopped after 2 s"]))


class Bench(Case):
    def one(self, median, spread=0.0):
        return {"median": median, "spread": spread}

    def test_a_change_inside_the_noise_is_no_change(self):
        self.assertEqual(bench.verdict("first_frame_s", self.one(5.0, 0.9), self.one(6.5))[0], "same")
        self.assertEqual(bench.verdict("first_frame_s", self.one(5.0), self.one(5.4))[0], "same")

    def test_a_real_one_is(self):
        self.assertEqual(bench.verdict("first_frame_s", self.one(5.0), self.one(6.5))[0], "worse")
        self.assertEqual(bench.verdict("first_frame_s", self.one(6.5), self.one(5.0))[0], "better")
        self.assertEqual(bench.verdict("stutters", self.one(0), self.one(3))[0], "same")
        self.assertEqual(bench.verdict("stutters", self.one(0), self.one(9))[0], "worse")


class Runner(Case):
    def test_only_a_test_that_needs_a_compiler_gets_the_workspaces(self):
        say = [sys.executable, "-c", "import os; raise SystemExit('OSN_A_TEST' in os.environ)"]
        with mock.patch.object(toolchain, "ADDED", {"OSN_A_TEST"}), mock.patch.dict(os.environ, OSN_A_TEST="1"), \
                mock.patch.object(toolchain, "compiler_there", lambda: True):
            self.assertEqual(testing.one(("t", say, ()), 10)["result"], "pass")
            self.assertEqual(testing.one(("t", say, ("cc",)), 10)["result"], "fail")

    def test_the_projects_python_is_kept_whichever_python_asks(self):
        with mock.patch.object(toolchain.sys, "version", "9.9.9 (another one)"):
            other = toolchain.packages()
        self.assertEqual(other, toolchain.packages())

    def test_needs_are_read_without_running_the_file(self):
        f = os.path.join(self.folder(), "test_x.py")
        workspace.write_if_changed(f, 'NEEDS = ("game", "windows")\nraise SystemExit(3)\n')
        self.assertEqual(testing.needs_of(f), ("game", "windows"))

    def test_another_systems_test_is_skipped_with_its_reason(self):
        other = next(s for s in workspace.SYSTEMS if s != workspace.SYSTEM)
        r = testing.one(("t", [sys.executable, "-c", "raise SystemExit(1)"], (other,)), 10)
        self.assertEqual((r["result"], r["why"]), ("skip", f"it is for {other}"))

    def test_a_failure_is_one_and_a_hang_is_stopped(self):
        self.assertEqual(testing.one(("t", [sys.executable, "-c", "raise SystemExit(1)"], ()), 10)["result"], "fail")
        r = testing.one(("t", [sys.executable, "-c", "import time; time.sleep(30)"], ()), 1)
        self.assertEqual(r["result"], "fail")
        self.assertIn("stopped after 1 s", r["output"])

    def test_one_that_closed_its_output_is_stopped_too(self):
        t0 = time.monotonic()
        r = testing.one(("t", [sys.executable, "-c", "import os, time; print('said', flush=True); os.close(1); os.close(2); time.sleep(30)"], ()), 2)
        self.assertLess(time.monotonic() - t0, 20)
        self.assertEqual((r["result"], r["output"].split()), ("fail", ["said", "stopped", "after", "2", "s"]))


class Reports(Case):
    """Every run of `dev test` keeps what each file did, so that a run nobody watched can still be asked."""
    def run_them(self, work, codes=(0, 1), **more):
        made = [(f"tests/test_{i}.py", [sys.executable, "-c", f"print('said {i}'); raise SystemExit({c})"], ()) for i, c in enumerate(codes)]
        said = []
        with mock.patch.object(workspace, "path", lambda *p: os.path.join(work, *p)), mock.patch.object(testing, "find", lambda paths: made):
            code = testing.run(say=said.append, **more)
        return code, "\n".join(said)

    def last(self, work):
        said = []
        with mock.patch.object(workspace, "path", lambda *p: os.path.join(work, *p)), \
             mock.patch.object(testing, "find", side_effect=AssertionError("nothing is to run")):
            code = testing.last(said.append)
        return code, "\n".join(said)

    def test_a_run_keeps_its_report_and_says_where(self):
        work = self.folder()
        code, said = self.run_them(work)
        kept = os.listdir(os.path.join(work, "reports", "tests"))
        self.assertEqual((code, len(kept)), (1, 1))
        self.assertIn(kept[0], said)
        with open(os.path.join(work, "reports", "tests", kept[0]), encoding="utf-8") as f:
            results = {r["test"]: r for r in json.load(f)}
        self.assertEqual({n: r["result"] for n, r in results.items()}, {"tests/test_0.py": "pass", "tests/test_1.py": "fail"})
        self.assertIn("said 1", results["tests/test_1.py"]["output"])

    def test_the_last_run_is_told_again_without_running(self):
        work = self.folder()
        self.assertEqual(self.last(work)[0], 1)   # (none yet)
        self.run_them(work)
        code, said = self.last(work)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  tests/test_1.py", said)
        self.assertIn("said 1", said)
        self.assertIn("1 of 2 test files passed", said)

    def test_only_the_last_ones_are_kept(self):
        work = self.folder()
        folder = os.path.join(work, "reports", "tests")
        os.makedirs(folder)
        for i in range(testing.KEPT + 5):
            with open(os.path.join(folder, f"tests-20260101-{i:06d}.json"), "w") as f:
                f.write("[]")
        with open(os.path.join(folder, "mine.json"), "w") as f:   # (not the runner's: left alone)
            f.write("[]")
        self.run_them(work, codes=(0,))
        names = sorted(os.listdir(folder))
        self.assertEqual(len(names), testing.KEPT + 1)
        self.assertIn("mine.json", names)
        self.assertNotIn("tests-20260101-000000.json", names)

    def test_a_report_asked_for_is_not_among_the_kept(self):
        work = self.folder()
        there = os.path.join(work, "asked", "r.json")
        self.run_them(work, report=there)
        self.assertTrue(os.path.isfile(there))
        self.assertFalse(os.path.isdir(os.path.join(work, "reports", "tests")))


class Command(Case):
    def test_every_command_says_what_it_does(self):
        spec = engine.load("osn_cli", os.path.join(ROOT, "tools", "dev", "cli.py"), [])
        self.assertIsInstance(spec, types.ModuleType)
        text = spec.parser().format_help()
        for name in ("setup", "doctor", "game", "build", "run", "log", "test", "bench", "clean"):
            self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
