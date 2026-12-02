"""Batch full QC: one full run for many ready PRs, bisect only when it is red (user 2026-12-02).

    python tools/batch_land.py                    PRs labelled batch-ready: merge in a temp worktree, full QC once
    python tools/batch_land.py --prs 330 331 332  explicit PR numbers instead of the label
    python tools/batch_land.py --apply            then label the good ones auto-merge, send the bad ones back
    python tools/batch_land.py --qc "python x.py" other QC command (tests use this)

WHY: a full gate is ~7-25 min and was run once PER PR. Each PR already passed its own scoped QC, so a
red full run is rare. Run it once for all of them; only when it is red, split the list until the PR that
breaks it is found: about log2(N)+2 extra runs for one bad PR, instead of N runs every time.

Bisect (class Bisect, pure logic, no git): merge order is fixed. The smallest prefix that fails names the
culprit (binary search). Alone it fails -> its own fault. Alone it passes -> it breaks with an earlier PR
(smallest partner found by binary search); the later PR goes back to its owner. Then the rest is
re-checked, so two bad PRs are both found. Results are cached per exact list.

Not in anyone's way: it works in its own worktree (config/batch_qc.json) and run_qc.py takes the normal PC QC lock,
so it queues behind a live QC run instead of overlapping it. It never pushes code, only labels and comments.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config" / "batch_qc.json"


class Bisect:
    """Find the PRs that make `passes(list)` fail. `passes` is any callable: a real full QC or a test fake."""

    def __init__(self, passes, say=lambda m: None):
        self.passes, self.say, self.runs, self._memo = passes, say, 0, {}

    def check(self, prs):
        key = tuple(prs)
        if key not in self._memo:
            self.runs += 1
            self._memo[key] = bool(self.passes(list(prs))) if prs else True
            self.say(f"run {self.runs}: {list(prs)} -> {'PASS' if self._memo[key] else 'FAIL'}")
        return self._memo[key]

    def first_failing_prefix(self, prs):
        lo, hi = 1, len(prs)                    # prs[:hi] is known to fail
        while lo < hi:
            mid = (lo + hi) // 2
            if self.check(prs[:mid]):
                lo = mid + 1
            else:
                hi = mid
        return lo

    def find(self, prs):
        """-> (good, bad) with bad = [(pr, reason)]. Order of `prs` is the merge order."""
        good, bad = list(prs), []
        while good and not self.check(good):
            k = self.first_failing_prefix(good)
            culprit, earlier = good[k - 1], good[:k - 1]
            if not self.check([culprit]):
                reason = "fails full QC on its own"
            else:
                m = self.first_failing_prefix_with(earlier, culprit)
                reason = f"passes alone but breaks together with #{earlier[m - 1]}" if m else "breaks only in this batch"
            bad.append((culprit, reason))
            good.remove(culprit)
        return good, bad

    def first_failing_prefix_with(self, earlier, culprit):
        """Smallest m so that earlier[:m] + [culprit] fails (0 if never found)."""
        if not earlier or self.check(earlier + [culprit]):
            return 0
        lo, hi = 1, len(earlier)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.check(earlier[:mid] + [culprit]):
                lo = mid + 1
            else:
                hi = mid
        return lo


class GitBatch:
    """Builds `base + PRs merged in order` in one throwaway worktree and runs the QC command there."""

    def __init__(self, repo, wt, base, qc_cmd, heads, say=print):
        self.repo, self.wt, self.base, self.qc, self.heads, self.say = Path(repo), Path(wt), base, qc_cmd, heads, say
        self.conflicts = []

    def _git(self, *a, cwd=None, check=True):
        return subprocess.run(["git", *a], cwd=cwd or self.wt, capture_output=True, text=True, check=check)

    def _fresh(self):
        if not self.wt.exists():
            self.wt.parent.mkdir(parents=True, exist_ok=True)
            self._git("worktree", "add", "--detach", str(self.wt), self.base, cwd=self.repo)
        else:
            self._git("merge", "--abort", check=False)
            self._git("reset", "--hard", self.base)
            self._git("clean", "-fdq")

    def build(self, prs):
        """Merge in order. -> list of PRs that merged cleanly (conflicting ones are recorded, not fatal)."""
        self._fresh()
        ok = []
        for n in prs:
            r = self._git("-c", "user.name=batch-qc", "-c", "user.email=batch-qc@localhost",
                          "merge", "--no-ff", "--no-edit", "-m", f"batch: #{n}", self.heads[n], check=False)
            if r.returncode:
                self._git("merge", "--abort", check=False)
                self.conflicts.append(n)
            else:
                ok.append(n)
        return ok

    def passes(self, prs):
        if self.build(prs) != list(prs):
            return False                          # a subset that no longer merges counts as a failure
        return subprocess.run(self.qc, cwd=self.wt).returncode == 0

    def cleanup(self):
        self._git("worktree", "remove", "--force", str(self.wt), cwd=self.repo, check=False)


def load_cfg():
    return json.loads(CFG.read_text(encoding="utf-8"))


def gh(*a):
    return json.loads(subprocess.run(["gh", "api", *a], capture_output=True, text=True, check=True).stdout or "null")


def ready_prs(cfg):
    out = []
    for p in gh("--paginate", "repos/{owner}/{repo}/pulls?state=open&per_page=100"):
        if p["draft"] or p["base"]["ref"] != "main" or not p["head"]["repo"] or p["head"]["repo"]["fork"]:
            continue
        if any(l["name"] == cfg["readyLabel"] for l in p["labels"]):
            out.append(p["number"])
    return sorted(out)


def apply_verdict(cfg, good, bad):
    foot = "\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_"
    for n in good:
        gh("-X", "POST", f"repos/{{owner}}/{{repo}}/issues/{n}/labels", "-f", f"labels[]={cfg['mergeLabel']}")
    for n, why in bad:
        gh("-X", "POST", f"repos/{{owner}}/{{repo}}/issues/{n}/labels", "-f", f"labels[]={cfg['failedLabel']}")
        gh("-X", "POST", f"repos/{{owner}}/{{repo}}/issues/{n}/comments", "-f",
           f"body=Batch full QC held this PR back: {why}. Fix it, rebase on main, run your scoped QC, "
           f"then add `{cfg['readyLabel']}` again." + foot)
    for n in [*good, *[b[0] for b in bad]]:
        subprocess.run(["gh", "api", "-X", "DELETE", f"repos/{{owner}}/{{repo}}/issues/{n}/labels/{cfg['readyLabel']}"],
                       capture_output=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prs", nargs="*", type=int)
    ap.add_argument("--qc", help="QC command line (default: config/batch_qc.json)")
    ap.add_argument("--apply", action="store_true", help="label good PRs auto-merge, comment on bad ones")
    a = ap.parse_args(argv)
    cfg = load_cfg()
    prs = a.prs or ready_prs(cfg)
    if not prs:
        print("batch: no PRs labelled", cfg["readyLabel"])
        return 0
    heads = {}
    for n in prs:
        subprocess.run(["git", "fetch", "-q", "origin", f"pull/{n}/head:refs/batch/{n}"], cwd=ROOT, check=True)
        heads[n] = f"refs/batch/{n}"
    qc = a.qc.split() if a.qc else cfg["qcCommand"]
    gb = GitBatch(ROOT, ROOT / cfg["worktreeDir"], cfg["base"], qc, heads)
    t0 = time.time()
    try:
        merged = gb.build(prs)
        bad = [(n, "does not merge cleanly onto main") for n in gb.conflicts]
        good, bad2 = Bisect(gb.passes, say=lambda m: print("batch:", m, flush=True)).find(merged)
    finally:
        gb.cleanup()
    bad += bad2
    res = {"good": good, "bad": bad, "seconds": round(time.time() - t0)}
    out = ROOT / cfg["resultFile"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("batch:", json.dumps(res))
    if a.apply:
        apply_verdict(cfg, good, bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
