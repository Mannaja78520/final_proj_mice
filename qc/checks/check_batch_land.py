"""Batch full QC finds the one PR that breaks a batch in about log2(N) extra runs (user 2026-12-02).

Old rule: a full QC (7-25 min) per PR. New rule: merge every ready PR into one temp branch, run full QC ONCE, and only when it is
red bisect (tools/batch_land.py). Played here on a real throwaway git repo with a fake 'QC' (a script that fails on a marker file):
 * all good -> exactly 1 run; * one bad PR among 8 -> found, and runs <= 2 + ceil(log2 8) + 1 (far fewer than 8);
 * a PR that passes alone but breaks WITH another is named with its partner; * two bad PRs are both found;
 * a PR that conflicts with main is held back without a QC run for it; * the base repo and its checkout stay untouched.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Batch full QC: one run for all ready PRs, bisect finds the PR that breaks it"
SLOW = False

QC = "import sys,os\nsys.exit(1 if os.path.exists('bad.txt') or (os.path.exists('a.txt') and os.path.exists('b.txt')) else 0)\n"


def _git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _repo(tmp, specs):
    """specs: {pr: {file: text}} -> repo with main + one branch per PR; returns (repo, heads)."""
    repo = Path(tmp) / "repo"
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    (repo / "qc.py").write_text(QC)
    (repo / "shared.txt").write_text("base\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    heads = {}
    for n, files in specs.items():
        _git(repo, "checkout", "-q", "-b", f"pr{n}", "main")
        for f, txt in files.items():
            (repo / f).write_text(txt)
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", f"pr{n}")
        heads[n] = f"pr{n}"
    _git(repo, "checkout", "-q", "main")
    return repo, heads


def _drive(L, tmp, specs, order=None):
    repo, heads = _repo(tmp, specs)
    gb = L.GitBatch(repo, Path(tmp) / "wt", "main", [sys.executable, "qc.py"], heads)
    try:
        merged = gb.build(order or list(specs))
        b = L.Bisect(gb.passes)
        good, bad = b.find(merged)
    finally:
        gb.cleanup()
    return good, [(n, w) for n, w in bad] + [(n, "conflict") for n in gb.conflicts], b.runs


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import batch_land as L
    with tempfile.TemporaryDirectory() as tmp:
        ok8 = {n: {f"f{n}.txt": "x"} for n in range(1, 9)}
        good, bad, runs = _drive(L, tmp + "/a", ok8)
        t.ok(len(good) == 8 and not bad and runs == 1, "all 8 good: ONE full run, all merge", repr((good, bad, runs)))

        one = {n: {f"f{n}.txt": "x"} for n in range(1, 9)}
        one[6] = {"bad.txt": "boom"}
        good, bad, runs = _drive(L, tmp + "/b", one)
        t.ok([b[0] for b in bad] == [6] and good == [1, 2, 3, 4, 5, 7, 8], "one bad PR among 8 is named, the other 7 are good", repr((good, bad)))
        t.ok(runs < 8, "...in fewer runs than the 8 full runs of the old way", f"runs={runs}")

        pair = {1: {"a.txt": "x"}, 2: {"f2.txt": "x"}, 3: {"f3.txt": "x"}, 4: {"b.txt": "x"}}
        good, bad, runs = _drive(L, tmp + "/c", pair)
        t.ok([b[0] for b in bad] == [4] and "#1" in bad[0][1] and good == [1, 2, 3],
             "PR that passes alone but breaks with another: later PR held back, partner #1 named", repr((good, bad)))

        two = {n: {f"f{n}.txt": "x"} for n in range(1, 7)}
        two[2], two[5] = {"bad.txt": "x"}, {"bad.txt": "y"}
        good, bad, runs = _drive(L, tmp + "/d", two)
        t.ok(sorted(b[0] for b in bad) == [2, 5] and good == [1, 3, 4, 6], "two bad PRs are both found", repr((good, bad)))

        clash = {1: {"shared.txt": "one\n"}, 2: {"shared.txt": "two\n"}, 3: {"f3.txt": "x"}}
        good, bad, runs = _drive(L, tmp + "/e", clash)
        t.ok(good == [1, 3] and bad == [(2, "conflict")], "a PR that conflicts with the batch is held back, others still go", repr((good, bad)))
        repo = Path(tmp) / "e" / "repo"
        t.ok(not (repo / "f3.txt").exists() and not (Path(tmp) / "e" / "wt").exists(),
             "the real checkout never got the merge; the temp worktree is removed", "")

        calls = []
        b = L.Bisect(lambda p: calls.append(p) or (7 not in p))
        good, bad = b.find(list(range(1, 17)))
        t.ok([x[0] for x in bad] == [7] and b.runs <= 8, "16 PRs, PR 7 bad: found in <= 8 runs (16 the old way)", f"runs={b.runs}")

        repo, heads = _repo(tmp + "/f", clash)
        gb = L.GitBatch(repo, Path(tmp) / "f" / "wt", "main", [sys.executable, "qc.py"], heads)
        try:
            t.ok(gb.passes([1, 2]) is False and gb.passes([1, 3]) is True, "a subset that does not merge is a FAIL, never a pass", "")
        finally:
            gb.cleanup()

        # Shared files (2026-12-03): every PR appends to the records and rebuilds generated docs, so three
        # batches in a row landed nothing. Append-only files are unioned, generated ones rebuilt; a conflict
        # in any other file still holds the PR back.
        # PC land6 2026-12-03: a text-mode read of the records returned None on Windows -> bytes now;
        # a byte that is not UTF-8 (\xe9) fails any text-mode read here too, and new.md is add/add (no base).
        shared = {1: {"records.md": "base\nentry one\n", "gen.txt": "g1\n", "new.md": "one\n"},
                  2: {"records.md": "base\nentry two\n", "gen.txt": "g2\n", "new.md": "two\n"},
                  3: {"shared.txt": "three\n"}, 4: {"shared.txt": "four\n"}}
        repo, heads = _repo(tmp + "/g", {})
        (repo / "records.md").write_bytes(b"base caf\xe9\n")
        (repo / "gen.txt").write_text("g0\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "shared base")
        for n, files in shared.items():
            _git(repo, "checkout", "-q", "-b", f"pr{n}", "main")
            for f, txt in files.items():
                (repo / f).write_bytes(txt.replace("base", "base caf\xe9").encode("latin-1"))
            _git(repo, "add", "-A")
            _git(repo, "commit", "-qm", f"pr{n}")
            heads[n] = f"pr{n}"
        _git(repo, "checkout", "-q", "main")
        regen = [sys.executable, "-c", "open('gen.txt','w').write('rebuilt\\n')"]
        resolve = L.AutoResolve(["records.md", "new.md"], [{"files": ["gen.txt"], "cmd": regen}])
        wt = Path(tmp) / "g" / "wt"
        gb = L.GitBatch(repo, wt, "main", [sys.executable, "qc.py"], heads, resolve=resolve)
        try:
            merged = gb.build([1, 2, 3, 4])
            t.ok(merged == [1, 2, 3] and gb.conflicts == [4], "records + generated file settle; a real conflict is held",
                 repr((merged, gb.conflicts)))
            rec = (wt / "records.md").read_bytes()
            t.ok(b"entry one" in rec and b"entry two" in rec and b"caf\xe9" in rec,
                 "both PRs' records are kept, bytes untouched", repr(rec))
            new = (wt / "new.md").read_bytes()
            t.ok(b"one" in new and b"two" in new, "a file both PRs added (no common base) is unioned", repr(new))
            t.ok((wt / "gen.txt").read_text() == "rebuilt\n", "the generated file is rebuilt, not hand-merged",
                 repr((wt / "gen.txt").read_text()))
        finally:
            gb.cleanup()
        gb = L.GitBatch(repo, wt, "main", [sys.executable, "qc.py"], heads, resolve=resolve)
        try:
            gb.build([3])                                 # no conflict at all: generated file still rebuilt
            t.ok((wt / "gen.txt").read_text() == "rebuilt\n", "generated files are rebuilt after every batch merge",
                 repr((wt / "gen.txt").read_text()))
        finally:
            gb.cleanup()

        # Lander: one PR at a time; the next starts only after GitHub merged the previous one.
        log, done = [], set()

        pending = []

        def label(n):
            log.append(("label", n))
            pending.append(n)

        def sleep(s):                                    # fake GitHub merges the labelled PR while we wait
            log.append(("wait", s))
            done.update(pending)

        lander = L.Lander(lambda n: log.append(("sync", n)) or n != 5, label, lambda n: n in done,
                          sleep=sleep, timeout=60, every=30, say=lambda m: None)
        landed, held = lander.land([3, 5, 7])
        t.ok(log == [("sync", 3), ("label", 3), ("wait", 30), ("sync", 5), ("sync", 7), ("label", 7), ("wait", 30)],
             "sync, label and wait for the merge per PR, in order", repr(log))
        t.ok(landed == [3, 7] and [h[0] for h in held] == [5], "a PR that cannot sync is held, the rest land", repr((landed, held)))
        stuck = L.Lander(lambda n: True, lambda n: None, lambda n: False, sleep=lambda s: None, timeout=60, every=30,
                         say=lambda m: None)
        landed, held = stuck.land([1, 2])
        t.ok(landed == [] and [h[0] for h in held] == [1, 2], "a PR that never merges stops the line: no pile-up",
             repr((landed, held)))
