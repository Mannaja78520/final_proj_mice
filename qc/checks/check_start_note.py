"""An AI that starts a task is told when its rules are older than origin/main (user 2026-12-23).

A checkout behind origin/main gave sessions old rules without a word. tools/start_note.py says so
at session start (Claude's hook) and in `handoff.py check` and `claim` (every AI). This runs it
against a throwaway repository: old rules are named, current ones stay silent, unknown is said.
"""
import importlib.util
import subprocess
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "a task starts with a warning when the rules are old"


def load():
    spec = importlib.util.spec_from_file_location("start_note_under_test", str(F.CODE / "tools" / "start_note.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=qc", "-c", "user.email=qc@localhost",
                    "-c", "commit.gpgsign=false"] + list(args), check=True, capture_output=True)


def commit(root, name, text):
    (root / name).write_text(text, encoding="utf-8")
    git(root, "add", name)
    git(root, "commit", "-q", "-m", name)


def run(t):
    S = load()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        git(root, "init", "-q")
        commit(root, "AI_RULES.md", "old")
        t.ok("not known" in S.rules_note(root), "no origin/main: the age is reported as not known", S.rules_note(root))
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        t.eq(S.rules_note(root), "", "current rules stay silent")
        t.ok("last fetch" in S.rules_note(root, fetch=True), "a failed fetch is said, not hidden", "old data looks fresh")
        commit(root, "AI_RULES.md", "my own edit")
        t.eq(S.rules_note(root), "", "my own rule edit is not called old")
        git(root, "checkout", "-q", "--detach", "refs/remotes/origin/main")
        commit(root, "code.py", "1")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(root, "checkout", "-q", "--detach", "HEAD~1")
        t.eq(S.rules_note(root), "", "newer code alone is not called old rules")
        git(root, "checkout", "-q", "--detach", "refs/remotes/origin/main")
        commit(root, "AI_RULES.md", "new")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(root, "checkout", "-q", "--detach", "HEAD~1")
        note = S.rules_note(root)
        t.ok("RULES ARE OLD" in note and "AI_RULES.md" in note, "newer rules on main are named", note)

    t.ok("packs/task_work.md" in S.note(F.CODE), "every start names the task rules, also after a compaction", S.note(F.CODE))

    handoff = (F.CODE / "tools" / "handoff.py").read_text(encoding="utf-8")
    hint = (F.CODE / "tools" / "resume_hint.py").read_text(encoding="utf-8")
    t.ok("start_note" in handoff, "handoff.py check and claim print it", "Codex and Gemini never see the warning")
    t.ok("start_note" in hint, "Claude's start hook prints it", "Claude never sees the warning")
