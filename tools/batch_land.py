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
so it queues behind a live QC run instead of overlapping it.

Shared files (2026-12-03): every PR appends to docs/experiments/experiment-records.md and regenerates
docs/CHANGELOG.md / docs/systems/*, so any two PRs "conflicted" and three batches in a row landed nothing.
AutoResolve (config autoResolve) settles ONLY those files: append-only ones are unioned, generated ones are
rebuilt by their own build command; any other conflict still holds the PR back. With --apply the good PRs
then land ONE AT A TIME (Lander): main is merged into the PR branch the same way and pushed, the PR gets
the merge label, and the next one starts only after GitHub merged it - so a PR never waits on a conflict
GitHub cannot see past. Code pushed: only merges of main into a PR branch.
"""
import fnmatch
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from limitwatch.draft_only import is_draft_only  # noqa: E402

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


class AutoResolve:
    """Settle merge conflicts that are only in append-only or generated files. -> True when settled."""

    def __init__(self, union=(), regenerate=()):
        self.union, self.regenerate = list(union), list(regenerate)

    @staticmethod
    def _hit(path, globs):
        return any(fnmatch.fnmatch(path, g) for g in globs)

    def settle(self, git, wt):
        files = [f for f in git("diff", "--name-only", "--diff-filter=U", check=False).stdout.split("\n") if f]
        cmds = []
        for f in files:
            if self._hit(f, self.union):
                # Bytes, not text: on Windows a text-mode read of a Thai file returned None (PC land6,
                # 2026-12-03). A missing stage (add/add, no common base) reads as empty.
                stage = lambda k: subprocess.run(["git", "show", ":%d:%s" % (k, f)], cwd=wt,  # noqa: E731
                                                 capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout or b""
                tmp = [Path(wt) / (".batch_%s.%d" % (Path(f).name, k)) for k in (1, 2, 3)]
                for k, path in zip((1, 2, 3), tmp):
                    path.write_bytes(stage(k))
                git("merge-file", "--union", str(tmp[1]), str(tmp[0]), str(tmp[2]), check=False)
                (Path(wt) / f).write_bytes(tmp[1].read_bytes())
                for path in tmp:
                    path.unlink()
                git("add", f)
                continue
            rule = next((r for r in self.regenerate if self._hit(f, r["files"])), None)
            if rule is None:
                return False                              # a real conflict: the owner has to look
            git("checkout", "--ours", "--", f)
            git("add", f)
            if rule["cmd"] not in cmds:
                cmds.append(rule["cmd"])
        for cmd in cmds:
            if subprocess.run(cmd, cwd=wt, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode:
                return False
        for rule in self.regenerate:
            if rule["cmd"] in cmds:
                git("add", "-A", "--", *rule["files"], check=False)
        return git("-c", "user.name=batch-qc", "-c", "user.email=batch-qc@localhost",
                   "commit", "--no-edit", check=False).returncode == 0


    def refresh(self, git, wt):
        """Rebuild every generated file after the merges and commit any change. Two PRs that each
        regenerated correctly can still leave a stale file together (PC land7 2026-12-03: AI_RULES.md
        out of sync after #335 + #340), and a PR that missed a newer generator gets it here too."""
        for rule in self.regenerate:
            subprocess.run(rule["cmd"], cwd=wt, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            git("add", "-A", "--", *rule["files"], check=False)
        if git("diff", "--cached", "--quiet", check=False).returncode:
            git("-c", "user.name=batch-qc", "-c", "user.email=batch-qc@localhost",
                "commit", "-q", "-m", "batch: rebuild generated files", check=False)


class GitBatch:
    """Builds `base + PRs merged in order` in one throwaway worktree and runs the QC command there."""

    def __init__(self, repo, wt, base, qc_cmd, heads, say=print, resolve=None):
        self.repo, self.wt, self.base, self.qc, self.heads, self.say = Path(repo), Path(wt), base, qc_cmd, heads, say
        self.resolve = resolve or AutoResolve()
        self.conflicts = []

    def _git(self, *a, cwd=None, check=True):
        return subprocess.run(["git", *a], cwd=cwd or self.wt, capture_output=True, encoding="utf-8",
                              errors="replace", check=check, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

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
            if r.returncode and not self.resolve.settle(self._git, self.wt):
                self._git("merge", "--abort", check=False)
                self.conflicts.append(n)
            else:
                ok.append(n)
        self.resolve.refresh(self._git, self.wt)
        return ok

    def passes(self, prs):
        if self.build(prs) != list(prs):
            return False                          # a subset that no longer merges counts as a failure
        return subprocess.run(self.qc, cwd=self.wt, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 0

    def cleanup(self):
        self._git("worktree", "remove", "--force", str(self.wt), cwd=self.repo, check=False)


class Lander:
    """Land good PRs one at a time: sync main into the PR, push, label, wait until GitHub merged it."""

    def __init__(self, sync, label, merged, sleep=time.sleep, timeout=3600, every=30, say=print):
        self.sync, self.label, self.merged, self.sleep = sync, label, merged, sleep
        self.timeout, self.every, self.say = timeout, every, say

    def land(self, prs):
        """-> (landed, held) with held = [(pr, why)]. Stops at the first PR that does not merge in time."""
        landed, held = [], []
        for i, n in enumerate(prs):
            if not self.sync(n):
                held.append((n, "main moved and its conflict is not only in shared generated files"))
                continue
            self.label(n)
            waited = 0
            while not self.merged(n) and waited < self.timeout:
                self.sleep(self.every)
                waited += self.every
            if not self.merged(n):
                held += [(m, "waiting: #%d did not merge within %d min" % (n, self.timeout // 60)) for m in prs[i:]]
                break
            landed.append(n)
            self.say("landed #%d" % n)
        return landed, held


def sync_pr(cfg, n, resolve):
    """Merge origin/main into PR n's branch in the batch worktree (shared files settled) and push it."""
    ref = gh(f"repos/{{owner}}/{{repo}}/pulls/{n}")["head"]["ref"]
    wt = ROOT / cfg["worktreeDir"]
    git = lambda *a, check=True: subprocess.run(["git", *a], cwd=wt, capture_output=True, encoding="utf-8",  # noqa: E731
                                                errors="replace", check=check, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    subprocess.run(["git", "fetch", "-q", "origin", "main", ref], cwd=ROOT, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not wt.exists():
        wt.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "worktree", "add", "--detach", str(wt), "origin/" + ref], cwd=ROOT, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    git("merge", "--abort", check=False)
    git("checkout", "-q", "--detach", "origin/" + ref)
    git("reset", "-q", "--hard", "origin/" + ref)
    r = git("-c", "user.name=batch-qc", "-c", "user.email=batch-qc@localhost",
            "merge", "--no-edit", "-m", "Merge main into #%d (batch land)" % n, "origin/main", check=False)
    if r.returncode and not resolve.settle(git, wt):
        git("merge", "--abort", check=False)
        return False
    resolve.refresh(git, wt)
    return git("push", "-q", "origin", "HEAD:refs/heads/" + ref, check=False).returncode == 0


def load_cfg():
    return json.loads(CFG.read_text(encoding="utf-8"))


def gh(*a):
    return json.loads(subprocess.run(["gh", "api", *a], capture_output=True, encoding="utf-8", errors="replace", check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout or "null")


def ready_prs(cfg):
    out = []
    for p in gh("--paginate", "repos/{owner}/{repo}/pulls?state=open&per_page=100"):
        if p["draft"] or p["base"]["ref"] != "main" or not p["head"]["repo"] or p["head"]["repo"]["fork"] or is_draft_only(p["head"]["ref"]):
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
                       capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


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
        subprocess.run(["git", "fetch", "-q", "origin", f"pull/{n}/head:refs/batch/{n}"], cwd=ROOT, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        heads[n] = f"refs/batch/{n}"
    qc = a.qc.split() if a.qc else cfg["qcCommand"]
    ar = cfg.get("autoResolve") or {}
    resolve = AutoResolve(ar.get("union", ()), ar.get("regenerate", ()))
    gb = GitBatch(ROOT, ROOT / cfg["worktreeDir"], cfg["base"], qc, heads, resolve=resolve)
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
        apply_verdict(cfg, [], bad)
        label = lambda n: gh("-X", "POST", f"repos/{{owner}}/{{repo}}/issues/{n}/labels", "-f", f"labels[]={cfg['mergeLabel']}")  # noqa: E731
        merged = lambda n: bool(gh(f"repos/{{owner}}/{{repo}}/pulls/{n}").get("merged"))  # noqa: E731
        landed, held = Lander(lambda n: sync_pr(cfg, n, resolve), label, merged,
                              timeout=int(cfg.get("landTimeoutSeconds", 3600))).land(good)
        gb.cleanup()
        apply_verdict(cfg, [], held)
        for n in landed:
            subprocess.run(["gh", "api", "-X", "DELETE", f"repos/{{owner}}/{{repo}}/issues/{n}/labels/{cfg['readyLabel']}"],
                           capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        print("batch: landed", landed, "held", held)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
