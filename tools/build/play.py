"""`dev run`: the engine started on data of its own (work/run/<profile>), on this PC alone.

The rules a development run keeps, whoever starts it: never a player's save or settings, never the official servers, never
Discord. A setting given by the caller's environment wins only where it is not one of those."""
import os
import re
import shutil
import subprocess
import time

from . import engine, game, live, toolchain, workspace

USER = "0123456789abcdeffedcba9876543210"   # (runtime/hle_acc.c's one player)
SAVE_SIZE = 0x5b4af8                          # (a whole system_data.bin: OpenSmash.Core/CompleteSave.cs)
HIDDEN = {"SSBU_HEADLESS": "1", "SDL_AUDIO_DRIVER": "dummy", "SSBU_VOLUME": "0"}


class Failed(Exception):
    pass


def environment(profile, hidden=False):
    """The run's environment. A server named in the caller's is refused unless it is this PC."""
    data = workspace.run(profile)
    env = {k: v for k, v in os.environ.items() if not k.startswith("SSBU_")}
    for name, value in os.environ.items():
        if not name.startswith("SSBU_"):
            continue
        if any(word in name for word in ("SERVER", "LOBBY", "RELAY", "RANKED_URL", "ACCOUNT_URL")) and not local(value):
            raise Failed(f"{name} names a server that is not this PC: a development run uses 127.0.0.1")
        env[name] = value
    env.update(SSBU_DATA_ROOT=data, SSBU_DISCORD="0", SSBU_BETA_DATA="0", SSBU_ERROR_DIALOG="0" if hidden else env.get("SSBU_ERROR_DIALOG", "1"))
    env.setdefault("SSBU_SKIP_MOVIES", "1")
    if hidden:
        env.update(HIDDEN)
    return env


def local(address):
    host = address.split("://", 1)[-1].split("/", 1)[0].strip()
    host = host[1:].split("]", 1)[0] if host.startswith("[") else host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    return host in ("", "0", "127.0.0.1", "localhost", "::1")


def program(config):
    out = workspace.engine(config)
    return (os.path.join(out, "OpenSmash.app", "Contents", "MacOS", "ssbu") if workspace.SYSTEM == "macos"
            else os.path.join(out, engine.PROGRAM[workspace.SYSTEM]))


def first_save(config, say=print):
    """The save a new profile begins with, work/run-save: the game's own first one, made by a hidden run once, then completed
    (every fighter, no first-run screens: tools/dev/complete_save). A run from an empty save sits in those screens."""
    folder = workspace.path("run-save")
    done = os.path.join(folder, "complete.txt")
    if os.path.isfile(done):
        return os.path.join(folder, "save")
    if not toolchain.dotnet():
        raise Failed("a first save needs the .NET SDK, once: dev setup")
    say("the first run's save, once:")
    shutil.rmtree(folder, ignore_errors=True)
    save = os.path.join(folder, "save")
    system = os.path.join(save, USER, "save_data", "system_data.bin")
    process, log = start(config, "first-save", hidden=True, prepared=False, extra={"SSBU_DATA_ROOT": folder, "SSBU_MAKES_SAVE": "1", "SSBU_PERF_SESSION": "0"})

    def made():
        names = os.listdir(save) if os.path.isdir(save) else []
        return (os.path.isfile(system) and os.path.getsize(system) == SAVE_SIZE
                and not any(n == USER + ".commit" or n.startswith(USER + ".journal.") for n in names))
    try:
        t0 = time.monotonic()
        while not made():
            if process.poll() is not None or time.monotonic() - t0 > 90:
                raise Failed(f"the game made no save: {log}")
            time.sleep(0.2)
    finally:
        stop(process)
    r = subprocess.run([toolchain.dotnet(), "run", "--project", os.path.join(workspace.ROOT, "tools", "dev", "complete_save"), "--", folder, folder],
                       capture_output=True, text=True, env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"})
    if r.returncode:
        raise Failed(f"the save could not be completed:\n{(r.stdout + r.stderr)[-2000:]}")
    say("  " + r.stdout.strip().splitlines()[-1][:200])
    # once through the title to the main menu, as fast as it goes: the announcements a new save shows there are seen
    process, log = start(config, "first-save", hidden=True, prepared=False, extra={
        "SSBU_DATA_ROOT": folder, "SSBU_PERF_SESSION": "0", "SSBU_SPEED": "0", "SSBU_SEQ": "@movie 20 @until:900-9000/8:A+X/24 480"})
    try:
        took, line = wait_for(process, log, ("the sequence has ended",), 60)
    finally:
        stop(process)
    if took is None:
        raise Failed(f"the main menu was not reached: {line}: {log}")
    say(f"  its announcements seen, in {took:.0f} s")
    workspace.write_if_changed(done, r.stdout)
    return save


def fresh_save(config, profile, always=False, say=print):
    """A profile without a save gets the first one; always: whatever it has (a measurement starts every run alike)."""
    save = os.path.join(workspace.run(profile), "save")
    if always or not os.path.isfile(os.path.join(save, USER, "save_data", "system_data.bin")):
        first = first_save(config, say)
        shutil.rmtree(save, ignore_errors=True)
        shutil.copytree(first, save, ignore=shutil.ignore_patterns("*.work.*"))


AGAIN = re.compile(rb"\[settings\] started again as process (\d+)")


class Process:
    """A process of a number, on Windows, with what the callers of subprocess.Popen use here."""
    def __init__(self, pid):
        import ctypes
        self.api, self.pid = ctypes.WinDLL("kernel32", use_last_error=True), pid
        self.api.OpenProcess.restype = ctypes.c_void_p
        self.handle = ctypes.c_void_p(self.api.OpenProcess(0x100000 | 0x1000 | 1, False, pid))   # (to wait for it, read its exit code, end it)

    def poll(self):
        import ctypes
        if not self.handle or self.api.WaitForSingleObject(self.handle, 0) != 0x102:   # (WAIT_TIMEOUT: it runs)
            code = ctypes.c_uint32(0)
            if self.handle:
                self.api.GetExitCodeProcess(self.handle, ctypes.byref(code))
            return code.value
        return None

    def terminate(self):
        self.api.TerminateProcess(self.handle, 1)


class Game:
    """The game, also after it has started itself again (Windows: a new process, said in the log; the old one ends with 0)."""
    def __init__(self, process, log):
        self.process, self.log, self.seen, self.returncode = process, log, 0, None

    def again(self):
        with open(self.log, "rb") as f:
            said = AGAIN.findall(f.read())
        if len(said) <= self.seen:
            return False
        self.seen, self.process = len(said), Process(int(said[-1]))
        return True

    def poll(self):
        code = self.process.poll()
        while code == 0 and os.name == "nt" and self.again():
            code = self.process.poll()
        self.returncode = code
        return code

    def wait(self, timeout=None):
        t0 = time.monotonic()
        while self.poll() is None:
            if timeout is not None and time.monotonic() - t0 > timeout:
                raise subprocess.TimeoutExpired("ssbu", timeout)
            time.sleep(0.05)
        return self.returncode

    @property
    def pid(self):
        return self.process.pid

    def terminate(self):
        self.process.terminate()

    kill = terminate


def start(config="dev", profile="dev", hidden=False, args=(), extra=None, log=None, prepared=True):
    """The game's process and its log file. It runs with work/run/<profile> as its folder, so that what it writes beside
    itself (reports/, build/) stays there too."""
    exe = program(config)
    if not os.path.isfile(exe):
        raise Failed("no engine yet: dev build")
    if not os.path.isfile(game.library()):
        raise Failed("no game library yet: dev game --from <a dump folder>")
    if prepared:
        fresh_save(config, profile)
    modules = workspace.game("dump", "modules")
    folder = workspace.run(profile)
    os.makedirs(folder, exist_ok=True)
    log = log or os.path.join(folder, "log.txt")
    with open(log, "wb") as out:
        process = subprocess.Popen([exe, modules, *args], cwd=folder, env={**environment(profile, hidden), **(extra or {})},
                                   stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
    return Game(process, log), log


def stop(process):
    """The run this tool started, and no other."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for(process, log, words, limit):
    """Seconds until a line of the log has one of `words`: (seconds, line), or (None, why)."""
    t0, at, last = time.perf_counter(), 0, ""
    while time.perf_counter() - t0 < limit:
        ended = process.poll() is not None
        with open(log, "rb") as f:
            f.seek(at)
            lines = f.read().split(b"\n")
        for line in lines[:-1] if not ended else lines:
            if any(w.encode() in line for w in words):
                return time.perf_counter() - t0, line.decode("utf-8", "replace").strip()
            at += len(line) + 1
            last = line.decode("utf-8", "replace").strip() or last
        live.status(f"  {time.perf_counter() - t0:4.0f} s  {last}")
        if ended:
            return None, f"the game ended (exit {process.returncode})"
        time.sleep(0.02)
    return None, f"not in {limit:.0f} s"
