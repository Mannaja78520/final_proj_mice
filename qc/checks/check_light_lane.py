"""A small safe QC run does not wait behind another tree's full run; a heavy one still does.

2026-12-03: every run took the machine-wide lock, so a 5-second check waited for a full QC
(one wait was 1,500 s, records 2026-12-02), and one AI answered with --no-lock for
everything. qc/lib/light_lane.py lets a run of ONLY small checks use a light slot:
 * browser, slow, fixed-port and long checks are refused, and so is a long list;
 * a light run starts while another tree holds the machine lock, but not in the SAME tree;
 * slots run out, a dead holder's slot is reused, two light runs never share one tree.
--changed on a git branch adds up the checks of every changed file and never asks for the full
suite; a file whose only difference is its line endings is not a change. --help runs nothing.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "small safe QC runs use a light lane; --changed works on a git branch"
SLOW = False

BROWSER = "import " + "browser"      # split: run_qc.py reads this very file for the same words
RULES = {"slots": 2, "maxCheckSecs": 10, "maxTotalSecs": 20, "unknownSecs": 5,
         "heavyMarks": [BROWSER], "soloInOwnTree": ["check_tree"], "never": ["check_never"]}


def _git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", *a],
                          cwd=cwd, capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def run(t):
    import light_lane as L
    import runlock
    import scope

    def why(stems, secs=None, src="", slow=(), solo=(), rules=RULES):
        return L.why_not(stems, {s: src for s in stems}, set(slow), set(solo), secs or {}, rules)
    t.eq(why(["check_a", "check_b"], {"check_a": 2}), None, "two small checks may use the light lane")
    t.ok(why(["check_a"], src=BROWSER), "a browser check may not")
    t.ok(why(["check_a"], slow=["check_a"]), "a slow check may not")
    t.ok(why(["check_port"], solo=["check_port"]), "a check that needs the machine to itself may not")
    t.eq(why(["check_tree"], solo=["check_tree"]), None, "one that only reads its own tree may")
    t.ok(why(["check_never"]), "a check on the never list may not")
    t.ok(why(["check_a"], {"check_a": 11}), "a long check may not")
    t.ok(why(["check_%d" % i for i in range(5)]), "a list that adds up to too long may not")
    t.ok(why([]) and why(["check_a"], rules=dict(RULES, slots=0)), "nothing selected, or 0 slots: the normal queue")

    kid = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    saved = os.environ.pop(runlock.OWNER_ENV, None)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            main = tmp / "main.lock"
            (tmp / "A").mkdir(), (tmp / "B").mkdir(), (tmp / "C").mkdir()

            def hold(path, tree, pid):
                path.write_text('{"pid": %d, "started": "x", "tree": "%s"}' % (pid, (tmp / tree).as_posix()))
            hold(main, "A", kid.pid)
            t0 = time.time()
            got = L.take(tmp / "B", 2, base=tmp, main_lock=main)
            t.ok(got and time.time() - t0 < 1, "a light run starts at once beside another tree's full run")
            t.ok(runlock.OWNER_ENV not in os.environ, "a light slot does not pass for the machine lock")
            got.release()
            t.eq(L.take(tmp / "A", 2, base=tmp, main_lock=main), None, "but not in the tree being tested")
            slots = L.slot_paths(2, tmp)
            hold(slots[0], "C", kid.pid)
            t.eq(L.take(tmp / "C", 2, base=tmp, main_lock=main), None, "two light runs never share one tree")
            t.ok(L.tree_busy(tmp / "C", slots), "a heavy run can see the light run in its tree and waits for it")
            got = L.take(tmp / "B", 2, base=tmp, main_lock=main)
            t.ok(got, "the second slot is free")
            got.release()
            hold(slots[1], "A", kid.pid)
            t.eq(L.take(tmp / "B", 2, base=tmp, main_lock=main), None, "no slot left: the normal queue")
            kid.kill(), kid.wait()
            got = L.take(tmp / "B", 2, base=tmp, main_lock=main)
            t.ok(got, "a dead run's slot is used again")
            got.release()

            # --changed on a git branch
            repo = tmp / "repo"
            (repo / "qc" / "checks").mkdir(parents=True), (repo / "qc" / "data").mkdir(), (repo / "tools").mkdir()
            (repo / "qc" / "data" / "scope.json").write_bytes((F.CODE / "qc" / "data" / "scope.json").read_bytes())
            for stem, text in (("check_systems", ""), ("check_steps", "steps.py"), ("check_feet", "footsteps.py"),
                               ("check_voice", "apps/voice/ui.js")):
                (repo / "qc" / "checks" / (stem + ".py")).write_text(text)
            (repo / "tools" / "steps.py").write_bytes(b"a\nb\n")
            (repo / "tools" / "ends.py").write_bytes(b"a\nb\n")
            _git(repo, "init", "-q", "-b", "main")
            _git(repo, "add", "-A")
            _git(repo, "commit", "-qm", "base")
            t.eq(scope.branch_changed(repo), None, "no origin/main: there is no branch to compare")
            _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
            (repo / "tools" / "steps.py").write_bytes(b"a\nc\n")
            _git(repo, "commit", "-qam", "one")
            (repo / "apps" / "voice").mkdir(parents=True)
            (repo / "apps" / "voice" / "ui.js").write_text("1")
            got = scope.branch_changed(repo)
            t.eq(got, ["apps/voice/ui.js", "tools/steps.py"], "committed and new files both count")
            kind, picked = scope.decide_branch(repo, got)[:2]
            t.eq((kind, sorted(picked)), ("checks", ["check_steps", "check_systems", "check_voice"]),
                 "two systems: their own checks, not the full suite, and steps.py does not find footsteps.py")
            t.eq(scope.decide_branch(repo, ["tools/nobody.py"])[0], "quick", "code no check names runs the quick suite")
            t.eq(scope.decide_branch(repo, ["handoff/tasks/x.md"])[1], ["check_systems"], "notes pick no checks by name")
    finally:
        if kid.poll() is None:
            kid.kill()
        if saved is not None:
            os.environ[runlock.OWNER_ENV] = saved

    import json
    import re
    raw = (F.QC / "data" / "qc_speed.json").read_text(encoding="utf-8")
    rules = json.loads(re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*', lambda m: m.group(1) or "", raw))["lightLane"]
    have = {f.stem for f in (F.QC / "checks").glob("check_*.py")}
    t.ok(set(rules["never"]) | set(rules["soloInOwnTree"]) <= have, "the light-lane lists name real checks",
         sorted((set(rules["never"]) | set(rules["soloInOwnTree"])) - have))
    out = subprocess.run([sys.executable, str(F.QC / "run_qc.py"), "--help"], capture_output=True, text=True,
                         timeout=60, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(out.returncode == 0 and "--changed" in out.stdout and "Building" not in out.stdout,
         "--help prints the help and starts nothing", out.stdout[-200:])
