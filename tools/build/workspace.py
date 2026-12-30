"""Where everything generated goes: one folder, work/ in the checkout (OSN_WORK names another), never the sources.

    toolchain/<name>-<version>/   what `dev setup` fetched, checked against toolchain.toml
    downloads/                    its archives, by their SHA-256
    game/                         the recompiled game: dump/ (its files), build/ (its C and objects)
    engine/<system>-<config>/     the engine's build: build.ninja, obj/, gen/, the program and the game library
    run/<profile>/                a run's own data: save, settings, logs. Never a player's
    reports/                      benchmarks and test reports
"""
import os
import sys

# (realpath on Windows: one spelling of the drive and its folders, however the checkout was entered: a build's commands name it)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname((os.path.realpath if os.name == "nt" else os.path.abspath)(__file__))))
WORK = os.path.abspath(os.environ.get("OSN_WORK") or os.path.join(ROOT, "work"))
SYSTEM = "windows" if sys.platform == "win32" else "macos" if sys.platform == "darwin" else "linux"
SYSTEMS = ("windows", "linux", "macos")


def path(*parts):
    return os.path.join(WORK, *parts)


def toolchain(*parts):
    return path("toolchain", *parts)


def game(*parts):
    return path("game", *parts)


def engine(config="dev", system=SYSTEM):
    return path("engine", f"{system}-{config}")


def run(profile="dev"):
    if not profile.replace("-", "").replace("_", "").isalnum():
        raise ValueError(f"{profile!r} is no profile name: letters, digits, - and _")
    return path("run", profile)


def write_if_changed(file, text):
    """Write `file` only when its text differs, whole or not at all, so what is made from it stays current."""
    try:
        with open(file, encoding="utf-8", newline="") as f:
            if f.read() == text:
                return False
    except (OSError, UnicodeDecodeError):
        pass
    os.makedirs(os.path.dirname(os.path.abspath(file)), exist_ok=True)
    partial = f"{file}.{os.getpid()}.partial"
    with open(partial, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(partial, file)
    return True
