#!/usr/bin/env python3
"""QC — re-check every part of the MICE project after any change.

    python qc/run_qc.py              everything (browser checks included, ~2 min)
    python qc/run_qc.py --quick      skip the browser checks (~10 s)
    python qc/run_qc.py connection   only areas/files matching "connection"
    python qc/run_qc.py --changed    only the checks this branch's changes need
    python qc/run_qc.py --shard 2/8  one eighth of the suite, for CI (every check is in exactly one shard)
    python qc/run_qc.py --windows-only   the checks CI leaves out of the Linux shards (qc_speed.json)
    python qc/run_qc.py --pc-only        the checks that prove more on the user's PC than on any CI machine
    python qc/run_qc.py --list       what is covered today
    python qc/run_qc.py --changed --again   run even if these files already passed (else a
                                     named or --changed set that passed under 6 h ago is not repeated)
    python qc/run_qc.py --help       this text (runs nothing)

Run a named or --changed set of small checks any time: it does not wait for another
tree's full run (qc/lib/light_lane.py). Add --quiet for failures + one summary line.

Nothing is registered by hand. Every `checks/check_*.py` is discovered, so
covering a NEW part of the project means dropping a new file in `checks/` —
see qc/README.md. That is the point: the suite grows with the project instead
of going stale.

Exit code 0 = everything green, 1 = something regressed.
"""
import os
import subprocess
import sys
import time
from pathlib import Path
# Hubs a check starts never launch a real voice helper (A55-1, main_python/voice_helper.py).
os.environ.setdefault("MICE_VOICE_AUTOSTART", "0")
os.environ.setdefault("MICE_TIMINGS_DIR", "off")   # test runs are not how the apps really run
# checks assert the config ids, not this PC's newer-model picks (tools/limitwatch/model_choice.py)
os.environ.setdefault("MICE_MODEL_CHOICE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-model-choice.json"))

QC = Path(__file__).resolve().parent
CODE = QC.parent
sys.path.insert(0, str(QC / "lib"))
sys.path.insert(0, str(QC))

import qc as F  # noqa: E402
import check_pool  # noqa: E402
import jobguard  # noqa: E402
import nopop_guard  # noqa: E402
import passcache  # noqa: E402
sys.path.insert(0, str(CODE / "tools"))
import polite  # noqa: E402


# ---- proof that a particular tree passed ------------------------------
# promote.py runs this suite as its gate. Running it a SECOND time on a tree
# that has not changed since a green run proves nothing, and costs another
# nine to fifteen minutes — the single biggest tax on getting work landed.
#
# So a green run leaves a receipt: the hash of every source file it could have
# read. promote.py accepts that receipt only while the tree still hashes the
# same. One changed byte and it is worthless, so this can never let something
# through that the suite has not actually seen.
RECEIPT = CODE / ".qc-receipt.json"

SKIP_PARTS = {".git", ".pio", "__pycache__", ".staging", "_out", "node_modules",
              ".vscode", ".claude", ".unsnooze", "dist", "build", "patches",
              "patches_code", "generated", "tts_cache", "reports",
              "projects", "sequences", "shows", ".local", "scratch", "results"}


def tree_fingerprint():
    """One hash over every source file, so any edit invalidates the receipt."""
    import hashlib
    h = hashlib.sha256()
    files = []
    for parent, dirs, names in os.walk(CODE):
        dirs[:] = [name for name in dirs if name not in SKIP_PARTS
                   and not name.startswith('.staging')]
        files.extend(Path(parent) / name for name in names)
    for f in sorted(files):
        rel = f.relative_to(CODE)
        if f.suffix in (".pyc", ".pyo", ".tmp", ".exe", ".bin", ".elf", ".log"):
            continue
        # The receipt itself, and files the RUNNING system writes, are not
        # source: including them would invalidate every receipt immediately.
        # (PATCHES.md is only the index of saved snapshots.) The list is shared
        # with the rerun cache, qc/lib/passcache.py.
        if f.name in passcache.VOLATILE:
            continue
        # Private runtime output, not an input: the real-CAD check rewrites it.
        # .local/ and scratch/ above likewise hold generated PC data/evidence.
        if rel.as_posix() == "qc/_urdf_real.json":
            continue
        h.update(rel.as_posix().encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def _speed():
    """How wide the suite runs. DATA, so a measurement is one edit, not code."""
    import json
    import re as _re
    try:
        raw = (QC / "data" / "qc_speed.json").read_text(encoding="utf-8")
        return json.loads(_re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*',
                                  lambda m: m.group(1) or "", raw))
    except Exception:                                        # noqa: BLE001
        return {}


SPEED = _speed()

# ---- how long each check took, last time -------------------------------
# Written by every full run (qc/last_timing.json, git-ignored) and read by the
# next one, so the slowest checks are started FIRST. A pool that begins with
# the 90-second checks finishes when the last of them does; one that begins
# with the 1-second checks and ends with a 90-second one waits on it alone.
# qc/data/qc_durations.json is the committed seed for a fresh clone. 2026-11-25.
TIMING_FILE = CODE / "qc" / "last_timing.json"
# Written every ~10 s during a run (what is running, how long, what finished
# last): git-ignored and not part of tree_fingerprint. qc/lib/check_pool.py.
PROGRESS_FILE = CODE / "qc" / "last_progress.json"
TIMING_SEED = QC / "data" / "qc_durations.json"
CI_TIMING = QC / "data" / "ci_durations.json"      # seconds per check on GitHub's Linux machines (--shard)


def load_durations():
    """{check stem: seconds} from the last run, else the seed, else empty."""
    return {**_durations_in(TIMING_SEED), **_durations_in(TIMING_FILE)}      # the newer file wins


def _durations_in(path):
    import json
    out = {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return out
    for stem, row in (data.get("checks") or {}).items():
        try:
            out[stem] = float(row["secs"] if isinstance(row, dict) else row)
        except (TypeError, ValueError, KeyError):
            pass
    return out


def longest_first(group, durations):
    """Slowest first; checks never timed keep file order after the timed ones."""
    return sorted(group, key=lambda fm: -durations.get(fm[0].stem, 0.0))


def write_receipt(passed, failed, fingerprint=None):
    import json
    import time as _t
    try:
        RECEIPT.write_text(json.dumps({
            "tree": fingerprint if fingerprint is not None else tree_fingerprint(),
            "passed": passed, "failed": failed,
            "when": _t.strftime("%Y-%m-%d %H:%M"),
            "full": True,
        }, indent=1), encoding="utf-8")
    except OSError:
        pass                      # a receipt is an optimisation, never required


def _int_arg(argv, name, default):
    """`--jobs 8` or `--jobs=8`, without pulling in argparse."""
    for i, a in enumerate(argv):
        if a == name and i + 1 < len(argv):
            try:
                return max(1, int(argv[i + 1]))
            except ValueError:
                return default
        if a.startswith(name + "="):
            try:
                return max(1, int(a.split("=", 1)[1]))
            except ValueError:
                return default
    return default


def _load(f):
    """Import one check file. Returns (module, error) - never raises.

    Split out of discover() so a pool worker can load the one check it was
    given without importing the other eighty-five.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("qc_" + Path(f).stem, str(f))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:                           # a broken check is a failure
        return None, e
    return mod, None


def discover():
    """Every checks/check_*.py, in file order. No registry to keep in sync."""
    out = []
    for f in sorted((QC / "checks").glob("check_*.py")):
        mod, err = _load(f)
        out.append((f, mod, err) if err is None else (f, None, err))
    return out


G, R, Y, B, D = "\033[32m", "\033[31m", "\033[33m", "\033[1m", "\033[0m"
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleMode(
            ctypes.windll.kernel32.GetStdHandle(-11), 7)
    except Exception:
        G = R = Y = B = D = ""

# The Windows console codepage is cp1252, which cannot encode most of what the
# web apps actually contain — "✓", "→", "⚠", "…". Printing a FAILURE whose
# detail carries one of those raised UnicodeEncodeError inside the reporting
# loop and killed the entire run, so a single failing check took every later
# check down with it and the summary was never printed. The worst possible
# moment to lose the output is the moment something broke.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):        # pre-3.7, or a stream that cannot be
    pass                                 # reconfigured — carry on regardless


# Checks that grab something the whole MACHINE has only one of. They cannot
# share a worker pool with anything, so they run on their own. Everything else
# is safe in parallel because a separate process gets its own fake_serial, its
# own qc_marks and its own hub - the isolation is the point, not a side effect.
SOLO = {
    "check_short_name",     # binds port 80
    "check_name_claim",     # answers mDNS on 5353
    "check_mdns",           # the same
    "check_build_split",    # writes firmware/.pio, which other checks read
    # It ADDS A THEME to the real shared/web/themes.css and takes it out again -
    # which is the only honest way to prove a new theme needs no code. But that
    # file is served to every page, so while it runs, any other check reading
    # the stylesheet sees a theme that is not there, and the page-version hash
    # sees the file change twice. Raised by the panel 2026-08-20.
    "check_themes",
    # It breaks an app.json on purpose to prove a broken registry does not read
    # as an empty one, and puts it back. Any check reading the app registry
    # while that is happening sees a fault that is not theirs.
    "check_tools_list",
    # It lists every file in the tree to prove each has one subsystem, and
    # other checks create and delete files while they run: the first full
    # gate 2026-09-21 saw studio's header "out of date" for a file that
    # existed only for a moment. Alone, it sees the tree as it really is.
    "check_systems",
    # MOVED TO THE POOL 2026-11-26 (they were SOLO for "starved margin" - the
    # check is right, the margin slips with ten workers - hub_clock,
    # studio_playback, gacha_ui, translate, voice, voice_stt, voice_tts,
    # flash_remote, crash_gate, flash_type, flash_confirm, chatty_board):
    # green in a crowded full run with the PC to itself, three times in a
    # row (docs/experiments/experiment-records.md). The earlier red gates
    # coincided with other QC runs overlapping on the same PC; runlock.py
    # now stops that. If one goes red in the crowd again, put it back HERE
    # with the date and the evidence - never loosen its assertions.
}


# SOLO checks that must finish before anything else starts: others read what
# they produce. See the note where they run.
RUN_FIRST = {"check_build_split"}


def _plan(msg):
    """Say on the plan page what QC is doing, right now.

    Asked for directly, 2026-08-20: *why it not update plan.html make update
    everytime as default when run this plan*. A gate that runs for minutes with
    the page saying nothing cannot be told from a gate that died. Best effort
    only - the plan is a convenience and must never be able to fail a run.
    """
    try:
        subprocess.run([sys.executable, str(CODE / "tools" / "plan.py"),
                        "running", msg],
                       capture_output=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:                              # noqa: BLE001
        pass


def _one(path_str):
    """Run a single check in THIS process and return a picklable result.

    Everything it prints is captured and handed back, so a pool of workers
    cannot interleave half-lines from eight checks into unreadable soup.
    """
    import io
    import contextlib
    path = Path(path_str)
    buf = io.StringIO()
    mod, err = _load(path)
    if err:
        return (path_str, "", [], 0.0, "", err, "")
    with contextlib.redirect_stdout(buf):
        case, secs, crash = F.run_check(mod)
    # The captured text comes BACK now. It was thrown away, and with it every
    # "QC SLOW" line the browser harness printed - the evidence for why a check
    # that passes alone failed in the gate (A26-94).
    return (path_str, getattr(mod, "TITLE", path.stem),
            [(bool(g), l, d) for g, l, d in case.results],
            secs, crash or "", "", buf.getvalue())


# The headroom governor (tools/polite.py), set up in __main__ when polite mode is on. Pools ask it
# before starting EXTRA checks; None = polite mode off.
GOVERNOR = None
PAUSE_CLOCK = polite.PauseClock()


def _timing_report(timings, phases, wall, full_run, top=12):
    """Where the time went: per-phase wall clock and the slowest checks.

    Asked 2026-11-25 (*why does QC take so long*): without this nobody could
    say whether the wait was the pool, one slow check, or the solo tail.
    Also saved, so the next run starts its slowest checks first.
    """
    import json
    if not timings:
        return
    lanes = {}
    for row in timings.values():
        lanes.setdefault(row["lane"], [0, 0.0])
        lanes[row["lane"]][0] += 1
        lanes[row["lane"]][1] += row["secs"]
    total = sum(r["secs"] for r in timings.values())
    print("\n%sQC TIMING%s  wall %.0fs, sum of checks %.0fs (x%.1f overlap)"
          % (B, D, wall, total, total / max(wall, 0.1)))
    for name, secs in phases.items():
        print("  phase %-34s %6.0fs" % (name, secs))
    for lane, (n, secs) in sorted(lanes.items()):
        print("  lane  %-8s %3d checks, %6.0fs of work" % (lane, n, secs))
    print("  slowest checks:")
    for stem, row in sorted(timings.items(), key=lambda kv: -kv[1]["secs"])[:top]:
        print("    %6.1fs  %-8s %s" % (row["secs"], row["lane"], stem))
    if full_run:                      # a filtered run would erase the history
        try:
            TIMING_FILE.write_text(json.dumps(
                {"wall": round(wall, 1),
                 "phases": {k: round(v, 1) for k, v in phases.items()},
                 "checks": timings}, indent=1), encoding="utf-8")
        except OSError:
            pass


def _patterns(argv):
    """The check names / areas asked for (the VALUE after --jobs is not one)."""
    skip_next, pats = False, []
    for a in argv:
        if skip_next:
            skip_next = False
        elif a in ("--jobs", "--browsers", "--done-file", "--shard"):
            skip_next = True
        elif not a.startswith("-"):
            pats.append(a.lower())
    return pats


_SCOPE = {}


def _scope(argv):
    """--changed as ("full"|"quick"|"checks"|"none", ...), worked out once per run."""
    if "got" in _SCOPE:
        return _SCOPE["got"]
    import scope
    # promote.py --only names the files being landed: scope those, not
    # every difference the shared staging happens to carry (2026-09-17)
    only = [x for x in (os.environ.get("MICE_QC_ONLY") or "").split("|") if x]
    branch = None if only else scope.branch_changed(CODE)
    if branch is not None:           # a git branch: the full suite runs once, at the merge
        got = scope.decide_branch(CODE, branch)
    elif F.LAYOUT.in_copy:
        got = scope.decide(CODE, only or scope.changed(CODE, F.REAL))
    else:
        got = ("none", "--changed needs a git branch (origin/main fetched) or a working copy (.staging/<task>)")
    _SCOPE["got"] = got
    return got


def _asked_for(f, mod, pats, exact):
    if exact is not None and f.stem not in exact:
        return False
    return not pats or any(p in getattr(mod, "AREA", "?").lower() or p in f.stem.lower()
                           or p in getattr(mod, "TITLE", f.stem).lower() for p in pats)


def _unknown(argv):
    """The names asked for that match no check. Such a run checked nothing, and its
    "0 passed, 0 failed" read as green (2026-12-23)."""
    pats = [] if "--list" in argv else _patterns(argv)
    found = discover() if pats else []
    return [p for p in pats if not any(_asked_for(f, mod, [p], None) for f, mod, _err in found)]


def _shard_of(argv):
    """`--shard 2/8` as (2, 8), or None."""
    for i, a in enumerate(argv):
        v = a.split("=", 1)[1] if a.startswith("--shard=") else argv[i + 1] if a == "--shard" and i + 1 < len(argv) else ""
        if v:
            k, n = (int(x) for x in v.split("/"))
            if not 1 <= k <= n:
                raise SystemExit("--shard needs k/n with 1 <= k <= n, not %s" % v)
            return k, n
    return None


def shard(stems, k, n, durations, together):
    """The stems of shard k of n. Group i of `together` (checks that need each other's output or the
    same big package) is always in shard i; the rest go longest first into the emptiest shard, so
    the machines finish together. Every stem lands in exactly one shard."""
    load, out, left = [0.0] * n, [[] for _ in range(n)], set(stems)

    def put(i, stem):
        load[i] += durations.get(stem, 5.0)
        out[i].append(stem)
        left.discard(stem)
    for i, group in enumerate(together or []):
        for stem in sorted(set(group) & left):
            put(i % n, stem)
    for stem in sorted(left, key=lambda x: (-durations.get(x, 5.0), x)):
        put(load.index(min(load)), stem)
    return set(out[k - 1])


LIGHT = [False]                      # this run holds a light slot, not the machine lock


def _light_reason(argv):
    """None when this run may use the light lane (qc/lib/light_lane.py), else why not."""
    import light_lane
    exact, pats = None, _patterns(argv)
    if "--changed" in argv:
        got = _scope(argv)
        if got[0] != "checks":
            return "not a set of named checks"
        exact = set(got[1])
    elif not pats:
        return "not a set of named checks"
    picked = [(f, m) for f, m, err in discover() if err is None and _asked_for(f, m, pats, exact)]
    return light_lane.why_not(
        [f.stem for f, _m in picked], {f.stem: f.read_text(encoding="utf-8", errors="replace") for f, _m in picked},
        {f.stem for f, m in picked if getattr(m, "SLOW", False)},
        SOLO | {f.stem for f, m in picked if getattr(m, "SOLO", False)}, load_durations(), SPEED.get("lightLane"))


def main(argv):
    if "--rebuild-firmware" in argv:
        # pool children inherit the environment, not argv (qc/lib/fw_cache.py)
        os.environ["MICE_QC_REBUILD"] = "1"
    quick = "--quick" in argv
    listing = "--list" in argv
    # HOW MANY AT ONCE. Default is most of the machine: the suite spent 836s on
    # one core of 24 while the other 23 idled, and the user asked for the whole
    # machine to be used. Not ALL of them - each browser check starts an Edge,
    # and 24 browsers thrash a laptop rather than finishing sooner.
    # Polite mode keeps `reserveCpus` logical CPUs free for the person using the PC.
    _spare = int(SPEED.get("reserveCpus") or 2) if polite.enabled(argv) else 2
    _room = max(2, (os.cpu_count() or 4) - max(2, _spare))
    jobs = _int_arg(argv, "--jobs", default=max(2, min(
        int(SPEED.get("workers") or 10), _room)))
    if "--serial" in argv:
        jobs = 1
    verbose = "-v" in argv or "--verbose" in argv
    if LIGHT[0]:
        jobs = min(jobs, int(SPEED["lightLane"].get("jobs") or 3))
    pats = _patterns(argv)

    # No browser tab or file may open on the user's screen, from any child (check_no_visible_browser)
    opened_log = None if listing else nopop_guard.arm()

    # --changed: only the checks for what differs from the tree this one lands
    # in; the full suite when a core file or more than one system changed
    # (rules in qc/data/scope.json). Asked 2026-09-16.
    exact = None
    if "--changed" in argv:
        got = _scope(argv)
        if got[0] == "none":
            print(got[1])
            return 2
        print("%sSCOPE:%s %s -> %s" % (B, D, got[-1], got[0] if got[0] != "checks"
                                        else "%d checks" % len(got[1])), flush=True)
        if got[0] == "quick":
            quick = True
        elif got[0] == "checks":
            exact = set(got[1])

    # --no-build: promote.py has just built these assets itself.
    if not listing and "--no-build" not in argv:
        print('Building web assets before QC...', flush=True)
        built = subprocess.run([sys.executable, str(CODE / 'tools/build_web.py'), str(CODE)], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if built.returncode:
            print('QC REFUSED: web build failed.', flush=True)
            RECEIPT.unlink(missing_ok=True)
            return 1
    found = discover()
    if listing:
        print("%sQC coverage%s — %d checks\n" % (B, D, len(found)))
        for f, mod, err in found:
            if err:
                print("  %s%-28s BROKEN: %s%s" % (R, f.stem, err, D))
                continue
            print("  %-14s %-30s %s" % (getattr(mod, "AREA", "?"),
                                        getattr(mod, "TITLE", f.stem),
                                        "(slow)" if getattr(mod, "SLOW", False) else ""))
        return 0

    try:                       # clear anything a killed run left behind
        if LIGHT[0]:
            raise RuntimeError("a light run opens no browser and leaves other runs' alone")
        import browser
        browser.sweep()
        # browsers whose runner is gone (or older than 6 h): 119 were still alive on the PC
        # 2026-11-26. A live run's browsers are never touched (qc/lib/jobguard.py).
        dead = jobguard.kill_stale()
        if dead:
            print("QC cleaned up %d browser process(es) left by earlier runs" % len(dead))
    except Exception:
        pass

    t_all = time.time()
    total_pass = total_fail = 0
    broken, skipped = [], []
    failures = []

    # The generated firmware tables are built ONCE, here, before any worker
    # exists. Left to the checks, every process built them on first use and
    # they wrote the same files at the same time.
    try:
        F.generated()
    except Exception as e:                            # noqa: BLE001
        print("%sgen_tables failed:%s %s" % (R, D, e))

    part = _shard_of(argv)
    full_run = not pats and not quick and exact is None and part is None
    before_tree = None
    if full_run:
        print('Fingerprinting QC inputs...', flush=True)
        before_tree = tree_fingerprint()

    # Which checks will actually run, after --quick and any filter.
    wanted = []
    for f, mod, err in found:
        if err:
            broken.append((f.stem, err))
            continue
        title = getattr(mod, "TITLE", f.stem)
        if not _asked_for(f, mod, pats, exact):
            continue
        if quick and getattr(mod, "SLOW", False):
            skipped.append(title)
            continue
        wanted.append((f, mod))

    win_only = set(SPEED.get("windowsOnly") or [])
    for flag, key in (("--windows-only", "windowsOnly"), ("--pc-only", "pcOnly")):
        if flag in argv:
            full_run = False
            wanted = [(f, m) for f, m in wanted if f.stem in (SPEED.get(key) or [])]
    if part:
        # the committed times, not this machine's last run: every machine must cut the same way
        mine = shard([f.stem for f, _m in wanted if f.stem not in win_only], part[0], part[1],
                     {**_durations_in(TIMING_SEED), **_durations_in(CI_TIMING)}, SPEED.get("shardTogether"))
        wanted = [(f, m) for f, m in wanted if f.stem in mine]

    failed_checks = []
    passed = {}                  # stem -> assertions passed, for the rerun cache
    # the same checks on the same files already passed: say so instead of running them
    # (user 2026-12-25, time). Never for the full suite, which writes the receipt.
    cache_key = None if os.environ.get("CI") else passcache.key(CODE)
    if wanted and not broken and not full_run and passcache.eligible(argv):
        got = passcache.covered(CODE, cache_key, [f.stem for f, _m in wanted])
        if got:
            if opened_log:
                Path(opened_log).unlink(missing_ok=True)
            print("%sQC PASS%s  %d passed, 0 failed in %.1fs (not run again: same files passed at %s;"
                  " --again to force)" % (G, D, got[0], time.time() - t_all,
                                          time.strftime("%H:%M", time.localtime(got[1]))), flush=True)
            return 0

    def report(f, mod, case_results, secs, crash, printed):
        """Print one check's block and count it. Same output, either path."""
        nonlocal total_pass, total_fail
        print("%s[%s]%s %s" % (B, getattr(mod, "AREA", "?"), D,
                               getattr(mod, "TITLE", f.stem)))
        timings[f.stem] = {"secs": round(secs, 2),
                           "lane": lane_of.get(f.stem, "plain"),
                           # seconds into the run when the main process saw it
                           # finish; end - secs = start, so idle gaps in a
                           # lane can be read afterwards
                           "end": round(time.time() - t_all, 1)}
        if printed:
            sys.stdout.write(printed)
        n_fail = 0
        for good, label, detail in case_results:
            if good:
                total_pass += 1
                if verbose:
                    print("   %sok%s   %s" % (G, D, label))
            else:
                total_fail += 1
                n_fail += 1
                print("   %sFAIL%s %s" % (R, D, label))
                if detail:
                    print("        %s" % detail.replace(chr(10), chr(10) + "        "))
                failures.append("%s / %s" % (getattr(mod, "TITLE", f.stem), label))
        if crash:
            total_fail += 1
            n_fail += 1
            print("   %sCRASH%s %s" % (R, D, crash.strip().splitlines()[-1]))
            if verbose:
                print("        " + crash.replace(chr(10), chr(10) + "        "))
            failures.append("%s / crashed" % getattr(mod, "TITLE", f.stem))
        if not case_results and not crash:
            total_fail += 1
            n_fail += 1
            print("   %sFAIL%s asserted nothing — this check has gone silent"
                  % (R, D))
            failures.append("%s / asserted nothing" % getattr(mod, "TITLE", f.stem))
        if n_fail:
            failed_checks.append(f.stem)
        else:
            passed[f.stem] = len([1 for g, _l, _d in case_results if g])
        print("   %s%d ok, %d failed, %.1fs%s"
              % (G if not n_fail else R,
                 len([1 for g, _l, _d in case_results if g]), n_fail, secs, D))

    def _said(results, crash, printed):
        """What the check printed, but only when it went wrong.

        A green check's notes are noise in a 300-line gate; a red one's are
        the evidence (QC SLOW lines from the browser harness, A26-94)."""
        return printed if printed and _red(results, crash) else ""

    retries = int(SPEED.get("browserRetriesAlone") or 0)
    flaky = []
    durations = load_durations()
    timings = {}                 # stem -> {"secs", "lane"}; written at the end
    lane_of = {}                 # stem -> plain | browser | solo
    phases = {}                  # phase name -> wall seconds

    def _red(results, crash):
        return bool(crash) or not results or any(not g for g, _l, _d in results)

    def _budget(f):
        """Hard limit for one check: the floor, or 3x its slowest healthy time."""
        return check_pool.budget_for(
            f.stem, durations, SPEED.get("checkTimeoutFloorSecs") or 600)

    def _kill_browsers(pid):
        import browser
        browser.kill(browser.tag_for(pid))

    def _result_of(f, kind, value, secs):
        """A CheckPool outcome as the 7-tuple _one returns. A timeout or a dead
        process is a FAILED check (crash text), never a hang or a silent pass."""
        if kind == "done":
            if isinstance(value, tuple) and value and value[0] == "__error__":
                return (str(f), "", [], secs, "", value[1], "")
            return value
        return (str(f), "", [], secs, value, "", "")

    def _alone(f):
        """One more run of one check, in a fresh process, with nothing beside it."""
        pool = check_pool.CheckPool(_one, 1, on_kill=_kill_browsers)
        pool.submit(str(f), str(f), _budget(f))
        while True:
            for _key, kind, value, secs in pool.poll():
                return _result_of(f, kind, value, secs)
            time.sleep(0.2)

    def run_isolated(items):
        """Keep sequential checks sequential, each in a fresh process."""
        for f, mod in items:
            (_path, _title, results, secs, crash, err,
             printed) = _alone(f)
            if err:
                broken.append((f.stem, err))
            else:
                report(f, mod, results, secs, crash, _said(results, crash, printed))

    solo = [(f, m) for f, m in wanted
            if f.stem in SOLO or getattr(m, "SOLO", False)]
    rest = [(f, m) for f, m in wanted if (f, m) not in solo]

    # A BROWSER IS NOT A CORE. Ten workers each starting Edge saturates the
    # machine, and every check that waits on a page then slips its deadline:
    # two different browser checks failed in parallel gates on 2026-08-20 and
    # passed alone every time. Throttling the whole suite to fix that would
    # give the speed back for nothing, since most checks never open a browser.
    # So the browser ones get their own narrower lane, and everything else
    # still uses the machine.
    def needs_browser(f):
        try:
            return "import browser" in f.read_text(encoding="utf-8")
        except OSError:
            return False
    heavy = [(f, m) for f, m in rest if needs_browser(f)]
    para = [(f, m) for f, m in rest if (f, m) not in heavy]
    for f, _m in heavy:
        lane_of[f.stem] = "browser"
    for f, _m in solo:
        lane_of[f.stem] = "solo"
    if jobs > 1 and len(para) > 1:
        import concurrent.futures as _cf
        # ONE BROWSER AT A TIME. Three was still too many: four different
        # browser checks passed alone and failed in a gate on 2026-08-20, each
        # costing a nine-minute rerun - which is far more than the couple of
        # minutes running them in turn costs. The other seventy-odd checks
        # still use the whole machine; only this phase is single file.
        # THREE, and this is a measurement not a preference. Four browser
        # checks failed in gates on 2026-08-20 - but at least one of those
        # gates had bench measurements running against real boards at the same
        # time, which is interference, not contention. One-at-a-time made the
        # gate 932s, slower than the 836s it started at, so the cure cost more
        # than the disease. Back to three, watched.
        # Widths are DATA (qc/data/qc_speed.json), overridable per run with
        # --browsers N, so a measurement never needs a code edit.
        browser_jobs = _int_arg(argv, "--browsers",
                                default=min(int(SPEED.get("browserLanes") or 3), _room))
        print("%srunning %d checks on %d workers, %d browser checks on %d, "
              "%d on their own%s"
              % (B, len(para), jobs, len(heavy), browser_jobs, len(solo), D))
        done_n = 0
        total_n = len(para) + len(heavy) + len(solo)
        # BOTH LANES AT ONCE. They ran one after the other, so the browser lane
        # idled through the whole plain phase - measured 2026-09-17 with the
        # CPU at 2% during a gate: the suite was waiting, not working.
        # The firmware build goes FIRST, alone. check_flash, check_ota and
        # check_ota_only read the images it leaves in firmware/.pio/build, and
        # on a fresh staging tree there are none until it has run - so the
        # first gate on every new staging went red on those three and the
        # second passed (A26-83, seen five times on 2026-09-21).
        first = [(f, m) for f, m in solo if f.stem in RUN_FIRST]
        solo = [(f, m) for f, m in solo if f.stem not in RUN_FIRST]
        run_isolated(first)
        heavy_paths = {str(f) for f, _m in heavy}
        suspect = []        # browser checks that failed in the crowd: retried alone
        pools, by_path = [], {}
        t_pool = time.time()
        for group, width in ((para, jobs), (heavy, browser_jobs)):
            if not group:
                continue
            group = longest_first(group, durations)
            # One process per check (hub threads outlive a check), each with a
            # hard time limit - qc/lib/check_pool.py.
            pool = check_pool.CheckPool(_one, width, on_kill=_kill_browsers,
                                        hold=GOVERNOR.holding if GOVERNOR else None,
                                        clock=PAUSE_CLOCK)
            pools.append(pool)
            for f, m in group:
                by_path[str(f)] = (f, m)
                pool.submit(str(f), str(f), _budget(f))
        beat = check_pool.Heartbeat(PROGRESS_FILE, len(para) + len(heavy), pools,
                                    held=(lambda: GOVERNOR.hold) if GOVERNOR else None)
        while any(p.busy() for p in pools):
            got = [r for p in pools for r in p.poll()]
            for key, kind, value, secs_w in got:
                f, mod = by_path[key]
                path_s, _title, results, secs, crash, err, printed = _result_of(
                    f, kind, value, secs_w)
                beat.finished(f.stem)
                if err:
                    broken.append((f.stem, err))
                    continue
                # a check that hit its hard limit is not retried: it would
                # only hang again, for another full budget
                if path_s in heavy_paths and retries and _red(results, crash)                         and kind != "timeout":
                    suspect.append((f, mod, results, secs, crash, printed))
                    continue
                report(f, mod, results, secs, crash, _said(results, crash, printed))
                done_n += 1
                if done_n % 10 == 0:
                    _plan("QC %d/%d checks" % (done_n, total_n))
            beat.tick()
            if not got:
                time.sleep(0.2)
        for f, mod, results, secs, crash, printed in suspect:
            again = [_alone(f) for _ in range(retries)]
            if all(not _red(r[2], r[4]) and not r[5] for r in again):
                flaky.append(f.stem)
                print("%sFLAKY%s %s failed in the parallel run, passed alone %d/%d"
                      % (R, D, f.stem, retries, retries))
                # WHAT it said in the crowd, not just that it said something.
                # Without this a flaky check is a name and no evidence, and the
                # next person has to reproduce a race to learn anything (A26-94).
                for good, label, detail in results:
                    if not good:
                        print("        in the crowd: %s%s"
                              % (label, (" - " + detail.replace(chr(10), " ")[:200])
                                 if detail else ""))
                if crash:
                    print("        in the crowd it crashed: %s"
                          % crash.strip().splitlines()[-1])
                if printed:
                    sys.stdout.write(printed)
                _p, _t, r_res, r_secs, _c, _e, _pr = again[-1]
                report(f, mod, r_res, r_secs, None, "")
            else:
                # real: it blocks - with whatever the crowded run printed
                report(f, mod, results, secs, crash, _said(results, crash, printed))
        phases["parallel (plain + browser lanes)"] = time.time() - t_pool
        t_solo = time.time()
        run_isolated(solo)
        phases["solo (one at a time)"] = time.time() - t_solo
        _plan("QC finished: %d passed, %d failed" % (total_pass, total_fail))

    else:
        # One at a time: --jobs 1, or a filter that left a single check.
        run_isolated(wanted)

    print("\n" + "=" * 62)
    for name, err in broken:
        print("%sBROKEN CHECK%s %s: %s" % (R, D, name, err))
    if skipped:
        print("%sskipped (--quick):%s %s" % (Y, D, ", ".join(skipped)))
    if full_run:
        # QC must leave no browser behind (qc/lib/jobguard.py): a leak fails the run
        left = jobguard.left_behind(t_all)
        if left:
            total_fail += 1
            failures.append("QC left %d browser process(es) behind (killed now): owners %s"
                            % (len(left), sorted({o for _p, o, _a in left})))
            print("%sFAIL%s QC left %d browser process(es) behind" % (R, D, len(left)))
    popped = nopop_guard.opened(opened_log) if opened_log else []
    if popped:
        total_fail += 1
        failures.append("a check tried to open on the screen (blocked): %s" % popped[:5])
        print("%sFAIL%s QC tried to open %d browser tab(s) or file(s)" % (R, D, len(popped)))
    if opened_log:
        Path(opened_log).unlink(missing_ok=True)
    ok = total_fail == 0 and not broken
    after_tree = None
    if ok and full_run:
        print('Checking that QC inputs stayed unchanged...', flush=True)
        after_tree = tree_fingerprint()
        if after_tree != before_tree:
            ok = False
            total_fail += 1
            failures.append('QC input tree changed during checks; receipt refused')
    print("%s%s%s  %d passed, %d failed in %.1fs"
          % (G if ok else R, "QC PASS" if ok else "QC FAIL", D,
             total_pass, total_fail, time.time() - t_all))
    if ok:                       # a check that needed a second try is not remembered
        passcache.record(CODE, cache_key, {k: v for k, v in passed.items() if k not in flaky})
    # A receipt only for a FULL green run: a filtered or --quick run has not
    # seen everything, so promote must not be allowed to trust it.
    if ok and full_run:
        write_receipt(total_pass, total_fail, after_tree)
    elif RECEIPT.exists() and full_run:
        RECEIPT.unlink()          # this tree is not green any more

    _timing_report(timings, phases, time.time() - t_all,
                   full_run or bool(os.environ.get("CI")))       # each CI machine reports its own part
    if GOVERNOR:
        st = GOVERNOR.stats()
        peak = jobguard.job_peak_memory_gb()
        print("QC polite: held new checks in %d of %d load samples; CPU cap %.0f%% (lowest %.0f%%)%s"
              % (st["held_ticks"], st["ticks"], st["cap_now"], st["cap_min"],
                 "; peak job memory %.1f GB" % peak if peak else ""), flush=True)

    if flaky:
        # Counted as passed, never hidden: these are the checks to make steadier.
        print("\n%sFLAKY (failed in the parallel run, green alone):%s %s"
              % (R, D, ", ".join(flaky)))
    if failures:
        print("\nwhat regressed:")
        for x in failures:
            print("  - " + x)
    # Remind a direct chat to ask a stronger AI when the same check fails twice
    # after a code change; never let this helper change the QC exit code.
    try:
        import stuck as _stuck
        _failed_for_stuck = [] if ok else (failed_checks + [name for name, _err in broken])
        _stuck_msg = _stuck.report(_failed_for_stuck, root=CODE)
        if _stuck_msg:
            print("\n" + _stuck_msg)
    except Exception:                                        # noqa: BLE001
        pass
    return 0 if ok else 1


# --quiet (user 2026-10-21, tokens): an agent's context keeps every line QC
# prints and re-reads it on every later call; a full run printed ~2,000 lines.
# The whole log goes to qc/last_run.log, the screen gets only the failures
# (with their detail lines) and the summary. Pass/fail and the receipt are the same.
QUIET_LOG = CODE / "qc" / "last_run.log"
QUIET_SHOW = ("FAIL", "CRASH", "BROKEN", "FLAKY", "QC PASS", "what regressed",
              "in the crowd", "skipped (--quick)",
              "STUCK:", "Ask a stronger AI:", "No AI advisor is enabled",
              "First write the wrong idea")


class _Quiet:
    def __init__(self, screen, path):
        self.screen, self.log, self.buf, self.detail = screen, open(path, "w", encoding="utf-8"), "", False

    def write(self, text):
        self.log.write(text)
        if "\n" in text:
            self.log.flush()           # the full test reads this log for its percent (tools/fulltest/progress.py)
        self.buf += text
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            show = any(k in line for k in QUIET_SHOW) or line.startswith("  - ")
            if "skipped (--quick)" in line:   # ~90 titles on one line: name it, keep the list in the log
                self.screen.write("skipped (--quick): the slow checks, listed in the log\n")
                self.detail = False
                continue
            # a FAIL's detail lines are indented under it; keep them with it
            if show or (self.detail and line.startswith("        ")):
                self.screen.write(line + "\n")
            self.detail = show or (self.detail and line.startswith("        "))
        return len(text)

    def flush(self):
        self.log.flush()
        self.screen.flush()

    def close(self):
        self.screen.write(self.buf + "full log: %s\n" % QUIET_LOG.relative_to(CODE))
        self.log.close()


def _done_file(argv):
    """`--done-file path`: write {code, when} when the run ends, so a background
    run is waited on once instead of polled (user 2026-11-05, tokens)."""
    for i, a in enumerate(argv):
        if a == "--done-file" and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith("--done-file="):
            return a.split("=", 1)[1]
    return None


def _write_done(path, code):
    if path:
        import json, time
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"code": code, "when": time.strftime("%Y-%m-%d %H:%M:%S")}, f)


def _run():
    if "--quiet" in sys.argv or "-q" in sys.argv:
        quiet = sys.stdout = _Quiet(sys.stdout, QUIET_LOG)
        try:
            code = main(sys.argv[1:])
        finally:
            sys.stdout = quiet.screen
            quiet.close()
        return code
    return main(sys.argv[1:])


def _take_run_lock(argv):
    """One heavy QC run at a time on this PC (qc/lib/runlock.py); small safe sets use
    the light lane beside it. Waits and says who holds it; --no-lock and --list skip it."""
    if "--no-lock" in argv or "--list" in argv:
        return None
    import light_lane
    import runlock
    say = lambda m: print(m, file=sys.__stderr__, flush=True)      # noqa: E731
    slots = int((SPEED.get("lightLane") or {}).get("slots") or 0)
    if not runlock.inherited():
        why = _light_reason(argv[1:])          # argv[0] is this script, not a check name
        lock = light_lane.take(CODE, slots, say=say) if why is None else None
        if lock:
            LIGHT[0] = True
            return lock
        if why and runlock.holder():
            say("QC: this set needs the machine to itself (%s)." % why)
    lock = runlock.RunLock(say=say, tree=CODE)
    lock.acquire()
    while lock.held and light_lane.tree_busy(CODE, light_lane.slot_paths(slots)):
        time.sleep(0.5)              # a light run is still reading this same tree
    return lock


if __name__ == "__main__":
    if {"--help", "-h"} & set(sys.argv[1:]):     # it used to start the whole suite (2026-12-03)
        print(__doc__)
        sys.exit(0)
    _bad = _unknown(sys.argv[1:])                # before the lock: a refusal never waits for another run
    if _bad:
        print("QC REFUSED: no check matches %s. See python qc/run_qc.py --list" % ", ".join(_bad), flush=True)
        _write_done(_done_file(sys.argv), 2)
        sys.exit(2)
    # Before anything is started, so every child belongs to the job: the browsers die
    # with the runner even if it is killed hard (qc/lib/jobguard.py).
    _polite = polite.enabled()
    if _polite:
        polite.lower_priority()          # the runner, then its children inherit it
    else:
        print("QC: running at NORMAL priority (polite mode off); expect a busier PC.", flush=True)
    if "--no-job" not in sys.argv:
        _cap = _mem = None
        if _polite:
            _st = polite.yield_settings()
            _cores = os.cpu_count() or 4
            _cap = float(_st["cpuCapPercent"] or max(25.0, (_cores - _st["reserveCpus"]) * 100.0 / _cores))
            _ram = polite.LoadSampler.total_ram_gb()
            if _ram:
                _mem = max(4.0, min(_ram * float(SPEED.get("jobMemoryPct") or 50) / 100.0,
                                    _ram - _st["reserveRamGb"]))
        if jobguard.install(cpu_cap_percent=_cap, below_normal=_polite, job_memory_gb=_mem) and _polite:
            GOVERNOR = polite.Governor(_st, pids=jobguard.job_pids, clock=PAUSE_CLOCK,
                                       set_cap=jobguard.set_cpu_cap, base_cap=_cap,
                                       say=lambda m: print(m, flush=True),
                                       job_mem_gb=jobguard.job_current_memory_gb,
                                       job_mem_limit_gb=_mem)
        jobguard.install_exit_hooks()
    sys.argv = [a for a in sys.argv if a != "--no-job"]
    _lock = _take_run_lock(sys.argv)
    sys.argv = [a for a in sys.argv if a != "--no-lock"]
    _df = _done_file(sys.argv)
    if _df:                       # strip it so main() never sees an unknown flag
        _i = sys.argv.index("--done-file") if "--done-file" in sys.argv else None
        sys.argv = [a for j, a in enumerate(sys.argv)
                    if not a.startswith("--done-file") and (_i is None or j != _i + 1)]
    try:
        _code = _run()
    except SystemExit as e:
        _code = e.code if isinstance(e.code, int) else 1
    if _lock:
        _lock.release()
    _write_done(_df, _code)
    sys.exit(_code)
