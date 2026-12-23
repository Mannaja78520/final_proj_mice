"""Work starts from a written plan (user 2026-12-23).

On 2026-12-23 most branches wrote the task file together with the code, or left the template text
in it. tools/plan_gate.py now answers "is there a plan" for the task tools and for this check.
The history cases run in a throwaway git repository; the last case judges this branch itself.
It proves that a plan was written first, not that the plan was good.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import plan_gate as P  # noqa: E402

AREA = "tools"
TITLE = "a branch commits its plan before its code"
SLOW = False

PLAN = ("# t\n\nOwner:\n\n## Goal\nStop the camera page from going black.\n\n## Doing now\n"
        "Change stream.py so the boundary matches, then run check_camera_stream.\n")


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=qc", "-c", "user.email=qc@localhost",
                    "-c", "commit.gpgsign=false"] + list(args), check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def commit(root, **files):
    for name, text in files.items():
        path = root / {"task": "handoff/tasks/t.md", "code": "tools/a.py", "gate": P.SELF, "doc": "docs/a.md",
                       "entry": P.ENTRIES + "e.md"}[name]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")


def run(t):
    template = (F.CODE / "handoff" / "TEMPLATE.md").read_text(encoding="utf-8")
    t.eq(P.gap(template), "no goal", "the untouched template is not a plan")
    t.eq(P.gap(template.replace("<the user's ask, in their words if possible>", "Fix the camera")), "no plan",
         "a goal alone is not a plan")
    t.eq(P.gap(PLAN), "", "a goal and a real plan pass")
    t.eq(P.gap(PLAN.replace("\n", "\r\n")), "", "Windows line ends change nothing")
    t.eq(P.gap(PLAN.split("Change stream")[0] + "fix it\n"), "no plan", "two words are not a plan")

    template_task = {"task": template}
    late = {"entry": "Late plan: urgent fix while the show was running\n"}
    for label, steps, red in (
            ("plan first, code after", [{"task": PLAN}, {"code": "1"}], False),
            ("code first, plan after", [{"code": "1"}, {"task": PLAN}], True),
            ("plan and code in one commit", [{"task": PLAN, "code": "1"}], True),
            ("template text first, code after", [template_task, {"code": "1"}], True),
            ("no task file", [{"code": "1"}], True),
            ("only documents", [{"doc": "1"}], False),
            ("a forgotten plan that is written down", [{"code": "1"}, dict(late, task=PLAN)], False),
            ("an empty late-plan line", [{"code": "1"}, {"entry": "Late plan: sorry\n"}], True)):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            git(root, "init", "-q")
            commit(root, gate="x")
            git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
            for step in steps:
                commit(root, **step)
            said = P.branch_gap(root)
            t.ok(bool(said) == red, "%s: %s" % (label, "refused" if red else "passes"), said)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        git(root, "init", "-q")
        commit(root, doc="old main")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        commit(root, code="1")
        t.eq(P.branch_gap(root), "", "a branch older than this gate is not judged")

    import handoff as H
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        H.TASKS, H._ensure_watcher = Path(tmp), lambda root: False
        for name, text in (("empty", template), ("ready", PLAN + "\n")):
            (Path(tmp) / (name + ".md")).write_text(text, encoding="utf-8")
        try:
            H.cmd_queue("empty", "normal")
            said = "queued"
        except SystemExit as e:
            said = str(e)
        t.ok("refused" in said and "no goal" in said, "handoff.py queue refuses a task without a plan", said)
        H.cmd_queue("ready", "normal")
        t.contains((Path(tmp) / "ready.md").read_text(encoding="utf-8"), "auto", "handoff.py queue takes a planned task")
    said = P.branch_gap(F.CODE)
    t.ok(not said, "this branch committed its plan before its code", said)
