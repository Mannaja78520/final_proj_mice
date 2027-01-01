"""The repo's Claude hooks run on Linux as on Windows (user 2027-01-02): bash only, no PowerShell.

They were inline PowerShell, so on Ubuntu and in cloud sessions no guard ran at all. This runs the real lines of every
.claude/settings.json in bash against a made-up folder, and the push guard from the real one."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "the Claude hooks run in bash on every system"

ROOT_FILE = ".claude/settings.json"
BOOKS = (ROOT_FILE, "firmware/.claude/settings.json", "main_python/.claude/settings.json",
         "nong/main_python_set_nong/.claude/settings.json", "scient_test/.claude/settings.json")


def lines(book):
    data = json.loads((F.CODE / book).read_text(encoding="utf-8-sig"))
    return [(event, h) for event, groups in data.get("hooks", {}).items() for g in groups for h in g["hooks"]]


def bash():
    git = shutil.which("git")
    beside = Path(git).parent.parent / "bin" / "bash.exe" if git and os.name == "nt" else None   # not WSL's bash
    return str(beside) if beside and beside.is_file() else shutil.which("bash")


def run(t):
    for book in BOOKS:
        bad = [h["command"][:60] for _, h in lines(book) if h.get("shell") or "$env:" in h["command"]]
        t.ok(not bad, "%s has no PowerShell-only hook" % book, bad)
    sh = bash()
    t.ok(sh, "bash is here (Git for Windows brings it)", "no bash: Claude Code cannot run the hooks")
    if not sh:
        return

    def call(line, folder, data, remote=""):
        return subprocess.run([sh, "-c", line], input=json.dumps(data).encode("utf-8"), capture_output=True, timeout=60,
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=str(folder), CLAUDE_CODE_REMOTE=remote),
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "repo with space"
        (fake / "tools").mkdir(parents=True), (fake / "docs").mkdir()
        shutil.copy(F.CODE / "tools" / "hooks.py", fake / "tools")
        (fake / "docs" / "PLAN.html").write_text("A1-1: done\nA1-2: todo\n", encoding="utf-8")
        for book in BOOKS:
            folder = fake / Path(book).parent.parent
            folder.mkdir(parents=True, exist_ok=True)
            for event, h in lines(book):
                if "hooks.py" not in h["command"] or " resume;" in h["command"] or " guard;" in h["command"]:
                    continue
                r = call(h["command"], folder, {"prompt": "ทดสอบ " + book})
                t.ok(r.returncode == 0, "%s %s runs" % (book, event), r.stderr.decode("utf-8", "replace")[-200:])
                if "plan-note" in h["command"]:
                    t.contains(r.stdout.decode("utf-8"), "1 of 2 tasks done", "the plan note arrives")
                else:
                    log = folder / "promt.md"
                    t.ok(log.is_file() and "ทดสอบ " + book in log.read_text(encoding="utf-8"), "%s keeps the prompt" % book)
        root = [h["command"] for _, h in lines(ROOT_FILE)]
        before = (fake / "promt.md").read_bytes()
        call(next(c for c in root if "log-prompt" in c), fake, {"prompt": "<task-notification>x"})
        t.eq((fake / "promt.md").read_bytes(), before, "a notification is not logged as the person's words")
        log = next(c for c in root if "log-prompt" in c)
        call(log, fake, {"prompt": "secret words"}, remote="true")
        t.eq((fake / "promt.md").read_bytes(), before, "a cloud session writes no prompt into its branch")
        tree = fake / ".staging" / "task"
        (tree / "tools").mkdir(parents=True)
        shutil.copy(F.CODE / "tools" / "hooks.py", tree / "tools")
        call(log, tree, {"prompt": "from a worktree"})
        t.ok("from a worktree" in (fake / "promt.md").read_text(encoding="utf-8") and not (tree / "promt.md").exists(),
             "a worktree logs into the main checkout")
        (fake / "tools" / "resume_hint.py").write_text("print('RESUME')\n", encoding="utf-8")
        resume = next(c for c in root if " resume;" in c)
        t.eq(call(resume, tree, {}).stdout.decode().strip(), "RESUME" if os.name == "nt" else "",
             "restart help comes from the main checkout, on Windows only")
        t.eq(call(resume, tree, {}, remote="true").stdout, b"", "a cloud session is not told to resume other tasks")
        for c in root:
            r = call(c, Path(tmp) / "gone", {})
            t.ok(r.returncode == 0 and not r.stdout, "a missing script blocks nothing", c[:80])
    guard = next(h["command"] for e, h in lines(ROOT_FILE) if e == "PreToolUse")
    r = call(guard, F.CODE, {"cwd": "/x/final_proj_mice", "tool_input": {"command": "git push origin main"}})
    t.contains(r.stdout.decode("utf-8"), "deny", "a push to main is refused on this system too")
