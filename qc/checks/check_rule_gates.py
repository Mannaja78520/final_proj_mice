"""No code before the ask was questioned (user 2027-01-02): the task file holds the record, QC and the hook ask for it."""
import importlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "code changes need an objection record in the task file"

TASK = "# t\n\nStatus: doing\nBranch: work\n\n## Goal\nStop the camera page from going black.\n\n## Doing now\nChange a.py, b.py, c.py and d.py, checked by the camera check.\n"
RECORD = "\n## Objections\nChecked `a.py`: the ask does not say which camera; no other objection.\n"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    O, P = importlib.import_module("objection"), importlib.import_module("plan_gate")
    t.ok(O.gap(TASK), "no record is a gap")
    t.ok(O.gap(TASK + "\n## Objections\nnone\n"), "a bare 'none' is a gap")
    t.eq(O.gap(TASK + RECORD), "", "a record that names what was checked passes")
    t.ok(O.gap(F.CODE.joinpath("handoff", "TEMPLATE.md").read_text(encoding="utf-8")), "the untouched template does not pass")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        (root / "tools").mkdir(parents=True), (root / "handoff" / "tasks").mkdir(parents=True)

        def git(*a):
            subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                           capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

        def commit(files):
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            git("add", "-A"), git("commit", "-qm", "x")

        git("init", "-q", "-b", "main")
        commit({"tools/plan_gate.py": "x\n", "a.py": "x\n"})
        git("update-ref", "refs/remotes/origin/main", "HEAD"), git("checkout", "-qb", "old")
        commit({"handoff/tasks/t.md": TASK.replace("work", "old")})
        t.eq(O.edit_refusal(root / "a.py"), "", "a branch from before the gate is not asked")
        git("checkout", "-q", "main")
        commit({"tools/objection.py": "x\n"})
        git("update-ref", "refs/remotes/origin/main", "HEAD"), git("checkout", "-qb", "work")
        t.eq(O.edit_refusal(root / "a.py"), "", "no task file: no opinion")
        commit({"handoff/tasks/t.md": TASK})
        t.contains(O.edit_refusal(root / "a.py"), "handoff/tasks/t.md", "a code edit waits, and the task file is named")
        t.eq(O.edit_refusal(root / "handoff" / "tasks" / "t.md"), "", "notes are always open")
        t.eq(O.edit_refusal(Path(tmp) / "elsewhere.py"), "", "files outside a repo are not judged")
        (root / ".git" / "info").mkdir(exist_ok=True)
        (root / ".git" / "info" / "exclude").write_text("scratch/\n", encoding="utf-8")
        t.eq(O.edit_refusal(root / "scratch" / "t.py"), "", "an ignored scratch file is not judged")

        hook = subprocess.run([sys.executable, str(F.CODE / "tools" / "hooks.py"), "guard"], capture_output=True,
                              input=json.dumps({"tool_input": {"file_path": str(root / "a.py")}}).encode(),
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t.contains(hook.stdout.decode(), '"deny"', "the Claude hook refuses the edit")

        commit({n: "y\n" for n in ("a.py", "b.py", "c.py", "d.py")})
        t.contains(P.branch_gap(root), "questioned", "QC asks for the record too")
        commit({"handoff/tasks/t.md": TASK + RECORD.replace("a.py", "tools/nothing.py")})
        t.contains(P.branch_gap(root), "questioned", "a cited file that does not exist is not evidence")
        commit({"handoff/tasks/t.md": TASK + RECORD})
        t.ok("questioned" not in P.branch_gap(root), "a real record satisfies QC", P.branch_gap(root))
        t.eq(O.edit_refusal(root / "a.py"), "", "and the edit is open")
    H, R = importlib.import_module("hooks"), importlib.import_module("rule_check")
    for command, word in (("git push -u origin x", "change-log"), ("git reset --hard HEAD", "deletes"), ("python cam.py --find", "phone camera"),
                          ('git -C "a b" push', "change-log"),
                          ("pio run -t upload", "motor"), ("python qc/run_qc.py", "--changed")):
        got = H.guard({"tool_input": {"command": command}})["hookSpecificOutput"]
        t.ok(word in got["additionalContext"] and "permissionDecision" not in got, "reminder, no block: " + command, got)
    for command in ("git status", "git log --grep=push", "python qc/run_qc.py --changed --quiet"):
        t.eq(H.guard({"tool_input": {"command": command}}), None, "no reminder: " + command)
    with tempfile.TemporaryDirectory() as tmp:
        R.record("a", 2, 1, "x | y", root=Path(tmp))
        t.eq(R.record("b", 0, 0, "clean", root=Path(tmp)), 2, "one row per delivery")
    t.contains(R.brief(F.CODE), "Changed files", "the checker gets a brief")
    above = subprocess.run([sys.executable, str(F.CODE / "tools" / "gemini_guard.py"), "guard", str(F.CODE / "tools" / "hooks.py")],
                           capture_output=True, input=json.dumps({"cwd": "C:/MICE", "tool_input": {"command": "git push"}}).encode(),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.contains(above.stdout.decode(), "MICE reminder", "a chat opened above the repo is reminded through the guard")
    for name in ("new_job.py", "idle_improve.py", "limitwatch/planner.py"):
        t.contains((F.CODE / "tools" / name).read_text(encoding="utf-8"), "objection.SECTION", "a program-written task asks for the record: " + name)
    t.ok(O.gap("# t\n\n" + O.SECTION), "the placeholder is not a record")
    wired = json.loads((F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    t.ok(any(all(w in g["matcher"] for w in ("Edit", "Write", "Bash", "PowerShell")) and " guard;" in g["hooks"][0]["command"] for g in wired), "Claude's edits run the guard")
