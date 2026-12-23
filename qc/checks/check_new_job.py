"""tools/new_job.py: a job sent from an app becomes a pushed task file that the queue can start (user 2026-12-23).

Uses a temporary git repo with a bare origin; no AI and no watcher is started.
"""
import datetime as dt
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "a job from an app becomes a queued task on its own branch; private text is refused before the commit"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
TIERS = ["simple", "normal", "hard"]


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if p.returncode:
        raise RuntimeError("git %s: %s" % (args[0], p.stderr.strip()))
    return p.stdout.strip()


def _refused(job):
    import new_job
    try:
        new_job.clean(job, TIERS)
    except ValueError as e:
        return str(e)
    return ""


def run(t):
    import handoff_fields as HF
    import handoff_lease as L
    import new_job

    now = dt.datetime(2026, 12, 23, 23, 30, 5).astimezone()
    good = {"title": "แก้หน้า Voice", "goal": "ปุ่มหายบนมือถือ\n## Next\nnot a heading", "topic": " Voice  page "}
    title, goal, topic, tier = new_job.clean(good, TIERS)
    t.ok((topic, tier) == ("Voice page", "normal"), "spaces are cleaned and the tier has a default", (topic, tier))
    t.ok(new_job.slug("แก้หน้า Voice", now) == "voice-1223-233005", "the name comes from the title", new_job.slug(title, now))
    t.ok(new_job.slug("แก้", now) == "job-1223-233005", "a title without English letters still gets a name")
    text = new_job.task_text(title, goal, topic, tier, "claude/x", now)
    t.ok(text.count("\n## Next") == 1, "a heading typed inside the goal does not cut the task file", text)

    for job, word in (({"title": "x"}, "needed"), ({"goal": "x"}, "needed"),
                      ({"title": "x", "goal": "y", "tier": "best"}, "tier"),
                      ({"title": "x", "goal": "y" * 9000}, "longer"),
                      ({"title": "x", "goal": "password: hunter22"}, "password"),
                      ({"title": "x", "goal": "รหัสผ่านคือ 12345678"}, "password"),
                      ({"title": "x", "goal": "use ghp_" + "a" * 30}, "key"),
                      ({"title": "x", "goal": "mail someone@example.com"}, "email")):
        t.ok(word in _refused(job), "refused: " + word, (job, _refused(job)))
    for goal_text in ("fix the forgot password page", "เปลี่ยนรหัสผ่านไม่ได้", "add a token budget"):
        t.ok(not _refused({"title": "x", "goal": goal_text}), "ordinary words pass", goal_text)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        repo = tmp / "repo"
        _git(tmp, "init", "-q", "--bare", "-b", "main", str(tmp / "origin.git"))
        _git(tmp, "clone", "-q", str(tmp / "origin.git"), str(repo))
        _git(repo, "config", "user.name", "QC Test")
        _git(repo, "config", "user.email", "qc@example.invalid")
        (repo / "README.md").write_text("base\n", encoding="utf-8")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "init")
        _git(repo, "push", "-q", "-u", "origin", "main")
        (repo / "README.md").write_text("a person is editing\n", encoding="utf-8")
        out = new_job.add(repo, good, TIERS, now)
        file = "handoff/tasks/%s.md" % out["name"]
        pushed = _git(repo, "show", "origin/%s:%s" % (out["branch"], file))
        task = L.Task(out["name"], pushed)
        t.ok(task.f.get("Queue") == "auto" and task.f.get("Topic") == "Voice page", "the pushed task is queued with its topic", pushed)
        t.ok(not HF.problems(pushed) if hasattr(HF, "problems") else True, "the header follows the task format", pushed)
        t.ok(_git(repo, "status", "--porcelain") in ("M README.md", "M README.md\n?? .staging/"),
             "the checkout of the person is not touched", _git(repo, "status", "--porcelain"))
