"""The outside tools and libraries (toolchain.toml): fetched into work/toolchain/, checked, found again.

`environment()` is how the rest of the build learns where they are: the compiler modules (tools/cc.py, tools/linux/toolchain.py)
read those variables, so nothing else has to know the workspace. What is not fetched falls back to what those modules find
on the system, and `status` says so: a build with another compiler is a build with another compiler."""
import contextlib
import glob
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import urllib.request
import zipfile

from . import workspace

FILE = os.path.join(workspace.ROOT, "toolchain.toml")
REQUIREMENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
AGENT = "opensmash-next-dev"   # (nothing about the user or the PC)


class Failed(Exception):
    """Something could not be fetched or is not what it should be; the text says it."""


class Part:
    """One entry of toolchain.toml, for one system."""

    def __init__(self, name, entry, system):
        own = entry[system]
        self.name, self.version, self.system = name, entry["version"], system
        self.why, self.groups, self.licence = entry["for"], tuple(entry["groups"]), entry["licence"]
        self.accepts = entry.get("accepts")
        self.url, self.size = own["url"], own.get("size")
        self.algorithm = "sha256" if "sha256" in own else "sha512"
        self.digest = own[self.algorithm]
        self.strip, self.keep, self.probe = own.get("strip", ""), [re.compile(k) for k in own.get("keep", ())], own["probe"]
        self.into = entry.get("into", f"{name}-{self.version}")

    @property
    def folder(self):
        return workspace.toolchain(*self.into.split("/"))

    @property
    def receipt(self):
        return workspace.toolchain("receipts", self.name + ".json")

    def there(self):
        """Fetched, whole and this very one."""
        try:
            with open(self.receipt, encoding="utf-8") as f:
                kept = json.load(f)
        except (OSError, ValueError):
            return False
        return kept.get("digest") == self.digest and os.path.exists(os.path.join(self.folder, *self.probe.split("/")))


def parts(system=workspace.SYSTEM, groups=None, file=FILE):
    with open(file, "rb") as f:
        entries = tomllib.load(f)
    found = [Part(n, e, system) for n, e in entries.items() if system in e]
    return [p for p in found if not groups or set(groups) & set(p.groups)]


def part(name, system=workspace.SYSTEM):
    return next((p for p in parts(system) if p.name == name), None)


# ---- fetching -----------------------------------------------------------------------------------
def digest_of(file, algorithm):
    with open(file, "rb") as f:
        return hashlib.file_digest(f, algorithm).hexdigest()


def download(p, say):
    """The part's archive, checked, in work/downloads."""
    archive = workspace.path("downloads", f"{p.digest[:16]}-{p.url.rsplit('/', 1)[1]}")
    if os.path.isfile(archive) and digest_of(archive, p.algorithm) == p.digest:
        return archive
    os.makedirs(os.path.dirname(archive), exist_ok=True)
    partial = archive + ".partial"
    for wait in (2, 5, None):   # (a server that drops a connection is asked again, twice)
        try:
            with urllib.request.urlopen(urllib.request.Request(p.url, headers={"User-Agent": AGENT}), timeout=60) as r, open(partial, "wb") as f:
                total, got, said = int(r.headers.get("Content-Length") or p.size or 0), 0, time.monotonic()
                while chunk := r.read(1 << 20):
                    f.write(chunk)
                    got += len(chunk)
                    if time.monotonic() - said > 5:
                        said = time.monotonic()
                        say(f"  {p.name}: {got / 1e6:,.0f} of {total / 1e6:,.0f} MB")
            break
        except OSError as e:
            if wait is None:
                raise Failed(f"{p.name} {p.version} could not be downloaded from {p.url}: {e}")
            time.sleep(wait)
    got = digest_of(partial, p.algorithm)
    if got != p.digest:
        os.remove(partial)
        raise Failed(f"{p.name} {p.version}: what {p.url} sent is not what toolchain.toml names ({p.algorithm} {got}). Nothing was kept")
    os.replace(partial, archive)
    return archive


def wanted(p, name):
    """Where an archive's member goes in the part's folder, or None. A path that would leave the folder is refused."""
    name = name.replace("\\", "/").removeprefix("./")
    if not name.startswith(p.strip):
        return None
    name = name[len(p.strip):]
    if not name or name.endswith("/") or p.keep and not any(k.fullmatch(name) for k in p.keep):
        return None
    if name.startswith("/") or ":" in name or ".." in name.split("/"):
        raise Failed(f"{p.name}: its archive names {name!r}, outside its folder")
    return name


def unpack(p, archive, into):
    """The archive's wanted files into the folder `into`."""
    if archive.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                name = wanted(p, info.filename)
                if name:
                    dest = os.path.join(into, *name.split("/"))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with z.open(info) as a, open(dest, "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)
                    if os.name != "nt" and info.external_attr >> 16:
                        os.chmod(dest, stat.S_IMODE(info.external_attr >> 16) | stat.S_IRUSR | stat.S_IWUSR)
    elif archive.endswith(".dmg"):
        unpack_dmg(p, archive, into)
    else:
        with zst(p, archive) if archive.endswith(".zst") else tarfile.open(archive) as t:
            for m in t:
                name = wanted(p, m.name)
                if not name or not (m.isfile() or m.issym() or m.islnk()):
                    continue
                if m.islnk():
                    m.linkname = wanted(p, m.linkname) or m.linkname
                t.extract(m.replace(name=name, deep=False), into, filter="tar")


@contextlib.contextmanager
def zst(p, archive):
    """A .tar.zst opened. The project's own Python reads it (LLVM's has a 1 GB window, which only tools/msvc_deps.py's reader
    takes): the one that runs `dev` may be older than 3.14 and without the zstandard package, and may not be the one the
    environment was made with, so its packages cannot simply be imported here."""
    code = "import shutil, sys; sys.path.insert(0, sys.argv[1]); import msvc_deps; shutil.copyfileobj(msvc_deps.zstd_reader(sys.argv[2]), sys.stdout.buffer, 1 << 20)"
    with tempfile.TemporaryFile() as errors:
        reader = subprocess.Popen([python(), "-c", code, os.path.join(workspace.ROOT, "tools"), archive], stdout=subprocess.PIPE, stderr=errors)
        try:
            with tarfile.open(fileobj=reader.stdout, mode="r|") as t:
                yield t
            while reader.stdout.read(1 << 20):   # (what comes after the archive's end, so that the reader ends by itself)
                pass
            ended = reader.wait()
        except tarfile.ReadError:   # (cut short: the reader says why)
            ended = reader.wait() or 1
        finally:
            reader.stdout.close()
            reader.kill()
            reader.wait()
        if ended:
            errors.seek(0)
            raise Failed(f"{p.name}: {archive} could not be read:\n{errors.read().decode(errors='replace')[-800:]}")


def unpack_dmg(p, archive, into):
    mount = into + ".mount"
    os.makedirs(mount, exist_ok=True)
    r = subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mount, archive], capture_output=True, text=True)
    if r.returncode:
        raise Failed(f"{p.name}: {archive} could not be opened: {r.stderr[:500]}")
    try:
        r = subprocess.run(["ditto", os.path.join(mount, p.strip), into], capture_output=True, text=True)
        if r.returncode:
            raise Failed(f"{p.name}: {r.stderr[:500]}")
    finally:
        subprocess.run(["hdiutil", "detach", mount], capture_output=True)
        os.rmdir(mount)


def fetch(p, say=print):
    """The part in its folder, whole or not at all."""
    if p.there():
        return False
    t0 = time.monotonic()
    say(f"{p.name} {p.version}: {p.why}")
    archive = download(p, say)
    fresh = p.folder + f".{os.getpid()}.partial"
    shutil.rmtree(fresh, ignore_errors=True)
    os.makedirs(fresh)
    try:
        unpack(p, archive, fresh)
        if not os.path.exists(os.path.join(fresh, *p.probe.split("/"))):
            raise Failed(f"{p.name} {p.version}: {p.probe} is not in {p.url}")
        # (a part may stand inside another's folder, linux-parts/dxvk-headers: what is there stays)
        shutil.copytree(fresh, p.folder, symlinks=True, dirs_exist_ok=True) if os.path.isdir(p.folder) else os.replace(fresh, p.folder)
    finally:
        shutil.rmtree(fresh, ignore_errors=True)
    workspace.write_if_changed(p.receipt, json.dumps({"version": p.version, "url": p.url, "digest": p.digest, "licence": p.licence}, indent=1) + "\n")
    os.remove(archive)
    say(f"  in {os.path.relpath(p.folder, workspace.ROOT)} ({time.monotonic() - t0:.0f} s)")
    return True


# ---- finding ------------------------------------------------------------------------------------
def ninja():
    p = part("ninja")
    if p and p.there():
        return os.path.join(p.folder, p.probe)
    found = shutil.which("ninja")
    for place in (r"C:\Program Files\Microsoft Visual Studio", r"C:\Program Files (x86)\Microsoft Visual Studio") if os.name == "nt" else ():
        found = found or next(iter(sorted(glob.glob(place + r"\*\*\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe"), reverse=True)), None)
    if not found:
        raise Failed("Ninja is not here: dev setup")
    return found


_dotnet = []


def dotnet():
    """The dotnet program with an SDK toolchain.toml accepts, or None."""
    if not _dotnet:
        p = part("dotnet")
        found = os.path.join(p.folder, p.probe) if p.there() else None
        if not found and shutil.which("dotnet"):
            said = subprocess.run(["dotnet", "--list-sdks"], capture_output=True, text=True).stdout
            if any(int(v) >= p.accepts for v in re.findall(r"^(\d+)\.", said, re.M)):
                found = shutil.which("dotnet")
        _dotnet.append(found)
    return _dotnet[0]


def python():
    """The project's own Python environment's interpreter (tools/build/requirements.txt), or this one where there is none."""
    own = workspace.toolchain("python", *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    return own if python_there() else sys.executable


def packages():
    with open(REQUIREMENTS, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def python_there():
    """Whether the environment has the packages asked for, and the Python it was made with is still on this PC. Which Python
    started `dev` does not matter: a PC may have several, and a shell and an editor may each find another one first."""
    try:
        with open(workspace.toolchain("receipts", "python.txt"), encoding="ascii") as f:
            if f.read() != packages():
                return False
        with open(workspace.toolchain("python", "pyvenv.cfg"), encoding="utf-8") as f:
            home = dict(line.split(" = ", 1) for line in f.read().splitlines() if " = " in line).get("home", "")
        return os.path.isdir(home)
    except OSError:
        return False


def make_python(say):
    folder = workspace.toolchain("python")
    say("python packages (tools/build/requirements.txt), in an environment of the project's own")
    shutil.rmtree(folder, ignore_errors=True)
    r = subprocess.run([sys.executable, "-m", "venv", folder], capture_output=True, text=True)
    if not r.returncode:
        own = os.path.join(folder, *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
        r = subprocess.run([own, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", REQUIREMENTS], capture_output=True, text=True)
    if r.returncode:
        raise Failed("the Python environment could not be made" + (" (Debian and Ubuntu: install python3-venv)" if "ensurepip" in r.stdout else "")
                     + f":\n{(r.stdout + r.stderr)[-1500:]}")
    workspace.write_if_changed(workspace.toolchain("receipts", "python.txt"), packages())


def visual_studio():
    """(Windows) Whether Visual Studio's C runtime and a Windows SDK are installed, which clang-cl then finds by itself."""
    roots = (r"C:\Program Files", r"C:\Program Files (x86)")
    return (any(glob.glob(r + r"\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*\lib\x64\libcmt.lib") for r in roots)
            and any(glob.glob(r + r"\Windows Kits\10\Lib\*\um\x64\kernel32.lib") for r in roots))


def winsysroot():
    """(Windows) The C runtime and SDK fetched without Visual Studio (dev setup --accept-microsoft-licence), or None."""
    folder = workspace.toolchain("msvc")
    return folder if os.path.isfile(os.path.join(folder, "windowsmash.json")) else None


ADDED = set()   # (what use() set: a test that asks for no compiler runs without it)


def use():
    """Set environment()'s variables for this process and what it starts."""
    env = environment()
    ADDED.update(env)
    os.environ.update(env)


def environment():
    """The variables that tell the compiler modules where the workspace's parts are. The caller's own win."""
    env = {"OSN_GAME_DIR": workspace.game(), "OSN_CODECS_DIR": workspace.path("codecs")}
    llvm, sdl3 = part("llvm"), part("sdl3")
    if workspace.SYSTEM == "windows":
        if llvm.there() and (winsysroot() or visual_studio()):
            env["SSBU_CLANG"] = os.path.join(llvm.folder, "bin", "clang-cl.exe")
            if winsysroot():
                env["OSN_WINSYSROOT"] = winsysroot()
    elif workspace.SYSTEM == "linux":
        if llvm.there():
            env["SSBU_LLVM_BIN"] = os.path.join(llvm.folder, "bin")
        env["SSBU_LINUX_TOOLCHAIN"] = workspace.toolchain("linux-parts")
    for p, variable in ((sdl3, "SSBU_SDL3_DIR"), (part("glslang"), "SSBU_GLSLANG_DIR")):
        if p and p.there():
            env[variable] = p.folder
    return {k: v for k, v in env.items() if not os.environ.get(k)}


def compiler_there():
    if workspace.SYSTEM == "windows":
        import cc
        return bool(shutil.which(cc.CLANG) or os.path.isfile(cc.CLANG))
    return bool(part("llvm") and part("llvm").there() or shutil.which("clang"))


def setup(groups=None, everything=False, accept_microsoft=False, say=print):
    """`dev setup`: what this system lacks, fetched."""
    fetched = 0
    if not python_there():   # (first: it unpacks the compiler, zst())
        make_python(say)
        fetched += 1
    for p in parts(groups=groups):
        if p.name == "dotnet" and not everything and dotnet():
            if not p.there():
                say(f"dotnet: the system's ({dotnet()})")
            continue
        fetched += fetch(p, say)
    if workspace.SYSTEM == "windows" and (not groups or "engine" in groups) and not visual_studio() and not winsysroot():
        # Microsoft's C runtime and Windows SDK: their licence is the developer's to accept, never this tool's
        os.environ["OSN_MSVC_DIR"] = workspace.toolchain("msvc")
        import msvc_deps
        agreed, channel = msvc_deps.agree(accept_microsoft)
        if agreed and channel:
            msvc_deps.install_msvc(channel)
        elif not agreed:
            raise Failed("the engine needs Microsoft's C runtime and Windows SDK: accept their licence "
                         "(dev setup --accept-microsoft-licence), or install Visual Studio's C++ build tools")
    say("everything toolchain.toml names is here" if not fetched else f"{fetched} fetched into {os.path.relpath(workspace.toolchain(), workspace.ROOT)}")
