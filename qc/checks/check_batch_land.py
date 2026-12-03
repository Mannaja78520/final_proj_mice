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
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, capture_output=True, text=True, check=True)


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
