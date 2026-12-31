"""`dev bench`: measure, keep the numbers, compare them.

    dev bench build      the engine from nothing, with nothing changed, after one source, after the widest header
    dev bench startup    start to library bound, to the game's own code, to the first frame shown (hidden, no sound)
    dev bench match      --seconds of a CPU match: frame times, stutters, shader waits, memory (off screen, drawn all the same)
    dev bench compare    the last report of each kind against the accepted one, or two reports: exit 1 on a regression
    dev bench accept     the last reports become what later ones are compared with

A report is work/reports/bench/<kind>-<time>.json: every run's numbers, their median and spread, and what was measured
(commit, whether the tree was changed, configuration, compiler). It names neither the PC nor its user. Accepted ones are in
work/reports/bench/accepted/: a number means something on the PC it was taken on, so none is in the repository.

A change counts as a regression when the median is worse by more than the metric's own limit AND by more than twice the
spread of either side; what is inside that is said to be the same."""
import json
import os
import shutil
import statistics
import subprocess
import time

from . import engine, game, identity, live, ninja, play, toolchain, workspace

FOLDER = workspace.path("reports", "bench")
KINDS = ("build", "startup", "match")
RUNS = {"build": 3, "startup": 5, "match": 1}
# metric: (unit, whether more is worse, the least change that counts: a share of the accepted value, and an amount)
METRICS = {
    "clean_s": ("s", True, 0.15, 1.0), "nothing_s": ("s", True, 0.25, 0.3), "one_source_s": ("s", True, 0.25, 0.5), "one_header_s": ("s", True, 0.25, 0.5),
    "program_mb": ("MB", True, 0.05, 0.2),
    "library_s": ("s", True, 0.20, 0.3), "game_code_s": ("s", True, 0.20, 0.3), "first_frame_s": ("s", True, 0.15, 0.5),
    "frame_p50_ms": ("ms", True, 0.03, 0.3), "frame_p95_ms": ("ms", True, 0.08, 1.0), "frame_p99_ms": ("ms", True, 0.10, 2.0),
    "late_pct": ("%", True, 0.25, 0.5), "stutters": ("", True, 0.25, 5), "shader_waits": ("", True, 0.25, 5), "shader_wait_ms": ("ms", True, 0.25, 50),
    "pipelines_in_play": ("", True, 0.25, 10),
    "commit_peak_mb": ("MB", True, 0.05, 150),
}


class Failed(Exception):
    pass


def about(config):
    def git(*args):
        r = subprocess.run(["git", "-C", workspace.ROOT, *args], capture_output=True, text=True)
        return r.stdout.strip() if not r.returncode else ""
    llvm = toolchain.part("llvm")
    return {"commit": git("rev-parse", "HEAD"), "changed": bool(git("status", "--porcelain", "--untracked-files=no")), "config": config,
            "system": workspace.SYSTEM, "processors": os.cpu_count(),
            "compiler": f"llvm {llvm.version}" if llvm and llvm.there() else "the system's", "game_id": identity.recorded(game.objects_folder())}


def bench_build(runs, config, _a, say):
    out = workspace.path("bench-engine")
    source, header = (os.path.join(engine.RUNTIME, n) for n in ("game/hle_bench.c", "core/host.h"))
    results = []

    def timed(what="once, not counted"):
        live.status(f"  building the engine: {what}", 0)
        t0 = time.perf_counter()
        engine.build(config, out=out, quiet=True, say=lambda _m: None, with_game=False)
        return time.perf_counter() - t0

    def touched(file, what):
        """The build after `file` alone changed (its date, which is put back)."""
        st = os.stat(file)
        try:
            os.utime(file)
            return timed(what)
        finally:
            os.utime(file, ns=(st.st_atime_ns, st.st_mtime_ns))
    timed()   # (the first one also makes what is made once: the codecs, the shader translator)
    for n in range(runs):
        if ninja.run(out, targets=("-t", "clean"), quiet=True):
            raise Failed("the last build could not be cleaned away")
        at = f"run {n + 1} of {runs}, "
        r = {"clean_s": timed(at + "all of it"), "nothing_s": timed(at + "nothing changed"),
             "one_source_s": touched(source, at + "one source"), "one_header_s": touched(header, at + "one header")}
        timed()   # (the dates put back)
        r["program_mb"] = os.path.getsize(os.path.join(out, engine.PROGRAM[workspace.SYSTEM])) / 1048576
        results.append(r)
        say(f"  run {n + 1}: " + ", ".join(f"{k} {v:.2f}" for k, v in r.items()))
    return results


STAGES = (("library_s", "[boot] game library"), ("game_code_s", "[boot] nnMain entered"), ("first_frame_s", "[start] first frame shown"))


def drawn_by(renderer, log):
    """What the log says, once it is sure that the renderer asked for is the one that drew."""
    with open(log, encoding="utf-8", errors="replace") as f:
        said = f.read()
    if renderer == "vulkan" and "Direct3D 11 ready" in said:
        raise Failed(f"Vulkan was asked for and Direct3D 11 drew: {log}")
    return said


def bench_startup(runs, config, a, say):
    # (the renderer by its name: with auto, a game stopped this early counts as one Vulkan failed in, and after two auto takes Direct3D 11)
    results = []
    for n in range(runs + 1):
        process, log = play.start(config, "bench", hidden=True, log=os.path.join(FOLDER, "startup.log"), extra={"SSBU_RENDERER": a.renderer})
        r, t0 = {}, time.perf_counter()
        try:
            for name, words in STAGES:
                took, line = play.wait_for(process, log, (words,), 60)
                if took is None:
                    raise Failed(f"{name}: {line}: {log}")
                r[name] = time.perf_counter() - t0
        finally:
            play.stop(process)
        drawn_by(a.renderer, log)
        if n:   # (the first one reads a gigabyte from the disk: not counted)
            results.append(r)
        say(f"  {'run ' + str(n) if n else 'first, not counted'}: " + ", ".join(f"{k} {v:.2f}" for k, v in r.items()))
    return results


# from the title to the first fight, for a completed save: tools/dev/rb_bench.py's way there; the list below says who fights
MENUS = ("@movie 60 @until:2500-9000/30:A/120 60:SUP/30 20:SLEFT/18 30:A 90:PLUS 100:A @untilmark:module:lua2cpp_{p2}:A+PLUS/40/6")
FPS = 60


def share(times, part):
    return sorted(times)[min(len(times) - 1, int(len(times) * part))]


def bench_match(runs, config, a, say):
    """A CPU match, the same one every time (save, seed, fighters, stage), counted over its last --seconds."""
    p1, p2 = (a.fighters.split(",") + ["mario"])[:2]
    results, folder = [], workspace.run("bench")
    listed, frames, session = (os.path.join(FOLDER, "match.list"), os.path.join(FOLDER, "match.frames"), os.path.join(folder, "reports", "perf_session.json"))
    workspace.write_if_changed(listed, f"p1={p1},p2={p2},p1=cpu,p2=cpu,cpu=9,stage=battle_field,stock=9,items=off,hazards=off\n")
    count = int(a.seconds * FPS)
    for n in range(runs):
        for old in (session, frames):
            if os.path.exists(old):
                os.remove(old)
        play.fresh_save(config, "bench", always=True, say=say)
        t0 = time.perf_counter()
        process, log = play.start(config, "bench", hidden=not a.show, log=os.path.join(FOLDER, "match.log"),
                                  extra={"SSBU_DEBUG_MATCH_LIST": listed, "SSBU_SEQ": MENUS.format(p2=p2), "SSBU_FIXED_SEED": "1", "SSBU_VOLUME": "0",
                                         "SSBU_DEBUG_END": str(count), "SSBU_PERF_FRAMES": frames, "SSBU_RENDERER": a.renderer, "SSBU_ERROR_DIALOG": "0"})
        try:
            took, line = play.wait_for(process, log, ("SSBU_DEBUG_END: " + str(count) + " fight frames at",), 80 + a.seconds)
            if took is None:
                raise Failed(f"the match did not run through: {line}: {log}")
            process.wait(20)
        except subprocess.TimeoutExpired:
            pass
        finally:
            play.stop(process)
        said = drawn_by(a.renderer, log)
        with open(frames, encoding="ascii") as f:
            times = [float(x) for x in f.read().split()][-count:]
        s = read(session)
        r = {"frame_p50_ms": share(times, 0.5), "frame_p95_ms": share(times, 0.95), "frame_p99_ms": share(times, 0.99),
             "late_pct": 100 * sum(t > 25 for t in times) / len(times), "stutters": sum(t > 50 for t in times),
             "shader_waits": s["shader_compiles"], "shader_wait_ms": s["shader_hitch_ms"],
             "pipelines_in_play": said[said.find("[seq] mark fight"):].count("made in play: pipeline"), "commit_peak_mb": s["commit_peak_mb"]}
        results.append(r)
        say(f"  run {n + 1} ({time.perf_counter() - t0:.0f} s, {len(times)} frames of the fight): " + ", ".join(f"{k} {v:g}" for k, v in r.items()))
    return results


def summary(results):
    """{metric: {median, spread, runs}}; spread: from the least to the most."""
    out = {}
    for name in results[0]:
        values = [r[name] for r in results if name in r]
        out[name] = {"median": round(statistics.median(values), 3), "spread": round(max(values) - min(values), 3), "runs": [round(v, 3) for v in values]}
    return out


def verdict(name, was, now):
    """better, worse or same, and the change as a share."""
    _unit, more_is_worse, share, amount = METRICS[name]
    change = now["median"] - was["median"]
    limit = max(share * abs(was["median"]), amount, 2 * was["spread"], 2 * now["spread"])
    part = change / was["median"] if was["median"] else 0.0
    if abs(change) <= limit:
        return "same", part
    return ("worse" if (change > 0) == more_is_worse else "better"), part


def read(file):
    with open(file, encoding="utf-8") as f:
        return json.load(f)


def last(kind):
    names = sorted(n for n in os.listdir(FOLDER) if n.startswith(kind + "-") and n.endswith(".json")) if os.path.isdir(FOLDER) else []
    return os.path.join(FOLDER, names[-1]) if names else None


def accepted(kind):
    return os.path.join(FOLDER, "accepted", kind + ".json")


def compare(was, now, say):
    """How many metrics are worse."""
    if was["kind"] != now["kind"]:
        raise Failed(f"a {was['kind']} report and a {now['kind']} report are not comparable")
    worse = 0
    say(f"{now['kind']}: {was['about']['commit'][:8]}{'+' if was['about']['changed'] else ''} -> {now['about']['commit'][:8]}{'+' if now['about']['changed'] else ''}")
    for k in ("config", "compiler", "system", "processors", "renderer", "fighters", "seconds"):
        if was["about"].get(k) != now["about"].get(k):
            say(f"  note: {k} differs: {was['about'].get(k)} -> {now['about'].get(k)}")
    for name, value in now["metrics"].items():
        if name in was["metrics"]:
            word, part = verdict(name, was["metrics"][name], value)
            worse += word == "worse"
            say(f"  {word:6} {name:16} {was['metrics'][name]['median']:>9g} -> {value['median']:>9g} {METRICS[name][0]:3} ({part:+.0%})")
    return worse


def main(a, say):
    os.makedirs(FOLDER, exist_ok=True)
    if a.what == "accept":
        for kind in KINDS:
            if last(kind):
                os.makedirs(os.path.dirname(accepted(kind)), exist_ok=True)
                shutil.copyfile(last(kind), accepted(kind))
                say(f"{kind}: {os.path.basename(last(kind))}")
        return 0
    if a.what == "compare":
        if len(a.reports) == 2:
            return 1 if compare(read(a.reports[0]), read(a.reports[1]), say) else 0
        pairs = [(accepted(k), last(k)) for k in KINDS if last(k) and os.path.isfile(accepted(k))]
        if not pairs:
            raise Failed("nothing to compare: dev bench <what>, dev bench accept, and later dev bench <what> again")
        return 1 if sum(compare(read(x), read(y), say) for x, y in pairs) else 0
    config = "release" if a.release else "dev"
    if a.what != "build":
        note = engine.build(config, quiet=True, say=say)["note"]
        if note:
            raise Failed(note)
    results = {"build": bench_build, "startup": bench_startup, "match": bench_match}[a.what](a.runs or RUNS[a.what], config, a, say)
    report = {"kind": a.what, "about": {**about(config), **({"renderer": a.renderer, "fighters": a.fighters, "seconds": a.seconds} if a.what == "match" else {})}, "metrics": summary(results)}
    file = os.path.join(FOLDER, f"{a.what}-{time.strftime('%Y%m%d-%H%M%S')}.json")
    workspace.write_if_changed(file, json.dumps(report, indent=1) + "\n")
    for name, m in report["metrics"].items():
        say(f"{name:16} {m['median']:>9g} {METRICS[name][0]:3} (spread {m['spread']:g} over {len(m['runs'])})")
    say(file)
    if os.path.isfile(accepted(a.what)):
        return 1 if compare(read(accepted(a.what)), report, say) else 0
    return 0
