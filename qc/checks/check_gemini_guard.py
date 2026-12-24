"""Gemini cannot push to main, skip the hooks or jump the QC queue, and gets the rules by itself.

User 2026-12-04: Gemini keeps skipping the rules although it works in the project folder. Cause: Gemini and
Codex both open the folder ABOVE the repo (E:/final_proj/mice, C:/MICE), where no rules file was loaded; the pointer
put there later named a path that does not exist. tools/gemini_guard.py writes real rules there and installs
Antigravity hooks. Asserted:
 * the three real pushes to main of 2026-12-03 (a worktree in a variable, `git -C $wt push origin HEAD:main`) are denied,
   as are quoted, nested-shell and --no-verify forms, switching git hooks off, --no-lock and gh pr merge;
 * ordinary commands, branch pushes and a commit message that only TALKS about main go through;
 * a push in a friend's repo asks the person;
 * in a Full access turn of the desk app the merge, main and hook rules are off, the others stay (user 2026-12-11);
 * the rules arrive at the session start, a turn that changed files must end with the checklist, once;
 * the whole thing as the program Antigravity starts: JSON in, JSON out, and nothing at all when it has no opinion or cannot read its input;
 * the files above the repo are written on a new PC and refreshed on an old one, from one source, and never over
   somebody else's file; a chat about another project is left alone; installing keeps other hooks.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Gemini's hooks refuse a push to main, --no-verify and --no-lock, and bring the rules"
SLOW = False

DENY = [
    'git -C $wt commit -m "feat(installer): add Photobooth"; git -C $wt push origin HEAD:main; git worktree remove $wt',
    "git push origin main", "git push origin 'HEAD:main'", "git push -f origin +x:refs/heads/main",
    'cd E:/final_proj/mice/mice_system && git push -u origin HEAD:main', 'cmd /c "git push origin main"',
    'powershell -Command "cd x; git push origin HEAD:main"', "git push origin gemini/x --no-verify", "git commit -n -m x",
    "git -c core.hooksPath=/dev/null push origin gemini/x", "git config core.hooksPath nothing",
    r"py -3.13 qc\run_qc.py --quiet --no-lock check_installer", "gh pr merge 12 --squash", "python tools/git_guard.py remove",
]
ALLOW = [
    "git push -u origin HEAD:refs/heads/gemini/fix", "git push origin gemini/main-menu", "git fetch origin main; git status",
    'git commit -m "stop git push origin main; use --no-verify never"', "python qc/run_qc.py --changed --quiet",
    "gh pr create --base main --head gemini/x", "git merge --no-edit origin/main", "rg -n 'push origin main' docs", "",
    r"cd e:\final_proj\mice\mice_system\.staging\photobooth-apoe-guest; git push origin gemini/photobooth",
]
FRIENDS = [r"cd e:\final_proj\mice\Face_Regonize; git push origin main", "git -C E:/final_proj/mice/Photobooth push origin main"]


REBOOTS = [
    "shutdown /r /t 0", "shutdown.exe /s /f", "shutdown -h now", "sudo reboot", "Restart-Computer -Force",
    "Stop-Computer -ComputerName pc2", "cmd /c shutdown /r", 'powershell -Command "Restart-Computer"',
    "ssh pi@192.168.137.5 sudo reboot", 'ssh -p 22 -i k u@nuc "sync; sudo poweroff"', "cd x && systemctl reboot",
    'Start-Process shutdown -ArgumentList "/r /t 0"',
]
NOT_REBOOTS = [
    "shutdown /a", "shutdown /?", "rg -n reboot docs", 'git commit -m "add reboot button"', "python tools/reboot_report.py",
    "ssh -p 2222 test@127.0.0.1 sudo reboot", "ssh pi@nong uptime", "VBoxManage controlvm mice-test poweroff",
    "Get-Help Restart-Computer -?", "server.shutdown()",
]


def _in_full_job(job_name, argv, cwd=None, data=b""):
    """Run argv the way the desk app runs a Full access turn: a child waits, is put in the named job, then starts it."""
    import ctypes
    k = ctypes.WinDLL("kernel32")
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    wait = ("import subprocess,sys; d=sys.stdin.buffer.read(); "
            "r=subprocess.run(sys.argv[1:], input=d, capture_output=True); "
            "sys.stdout.buffer.write(r.stdout); sys.stderr.buffer.write(r.stderr); sys.exit(r.returncode)")
    job = k.CreateJobObjectW(None, job_name)
    try:
        child = subprocess.Popen([sys.executable, "-c", wait, *argv], cwd=cwd, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not k.AssignProcessToJobObject(job, int(child._handle)):
            raise AssertionError("could not put the child in the job")
        out, err = child.communicate(data, timeout=60)
        return child.returncode, out, err.decode("utf-8", "replace")
    finally:
        k.CloseHandle(job)


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import gemini_guard as G
    for c in DENY:
        got = G.judge(c)
        t.ok(got and got[0] == "deny" and len(got[1]) > 20, "denied, with what to do: " + c[:60], got)
    for c in ALLOW:
        t.eq(G.judge(c), None, "goes through: " + (c[:60] or "an empty command"))
    for c in REBOOTS:
        t.eq((G.judge(c) or ["", ""])[0], "deny", "a reboot is denied: " + c[:60])
        t.eq((G.judge(c, full=True) or [""])[0], "deny", "also in a Full access turn: " + c[:50])
    for c in NOT_REBOOTS:
        t.eq(G.judge(c), None, "not a reboot of a real machine: " + c[:60])
    said = G.claude_reboot({"tool_input": {"command": "shutdown /r"}})
    t.eq((said.get("hookSpecificOutput") or {}).get("permissionDecision"), "deny", "Claude's hook denies a reboot")
    t.eq(G.claude_reboot({"tool_input": {"command": "git push origin main"}}), {}, "and judges nothing else")
    settings = json.loads((F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = json.dumps(settings.get("hooks", {}).get("PreToolUse"))
    t.ok("Bash|PowerShell" in wired and "gemini_guard.py" in wired and "$s reboot" in wired, "Claude is wired to it", wired[:200])
    for c in FRIENDS:
        t.eq((G.judge(c) or [""])[0], "force_ask", "a friend's repo asks the person: " + c[:50])
        t.eq((G.judge(c, full=True) or [""])[0], "force_ask", "also in a Full access turn: " + c[:50])
    for c in DENY:
        kept = "--no-lock" in c or "remove" in c.split()[-1]
        t.eq((G.judge(c, full=True) or [None])[0], "deny" if kept else None,
             ("still denied in Full: " if kept else "open in Full: ") + c[:50])

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "config with space"
        home.mkdir()
        (home / "hooks.json").write_text('{"theirs": {"Stop": []}}')
        t.eq(G.install(home, "R:/repo"), "installed", "the guard installs")
        t.eq((G.install(home, "R:/repo"), G.state(home, "R:/repo")), ("installed", "installed"), "twice is fine")
        book = json.loads((home / "hooks.json").read_text())
        t.ok("theirs" in book and book[G.NAME]["PreToolUse"][0]["matcher"] == "run_command", "other hooks are kept", book)
        (home / "hooks.json").write_text("{broken")
        t.ok("left alone" in G.install(home, "R:/repo") and (home / "hooks.json").read_text() == "{broken",
             "a hooks.json it cannot read is left alone")

        log = Path(tmp) / "t.jsonl"
        user, edit = {"type": "USER_INPUT"}, {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "edit_file", "args": {}}]}

        def call(event, text="", rows=(), cwd="e:\\final_proj\\mice", raw=None, **more):
            log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            data = {"cwd": cwd, "workspacePaths": [cwd], "transcriptPath": str(log),
                    "toolCall": {"name": "run_command", "args": {"CommandLine": text}}, **more}
            r = subprocess.run([sys.executable, str(home / G.COPY), "hook", event, "R:/repo"],
                               input=(raw if raw is not None else json.dumps(data)).encode(), capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return json.loads(r.stdout) if r.stdout.strip() else None
        t.eq(call("PreToolUse", "git push origin HEAD:main").get("decision"), "deny", "the installed copy denies it as a program")
        t.eq(call("PreToolUse", "git push origin HEAD:main", cwd="C:\\MICE").get("decision"), "deny", "and in C:\\MICE on the other PCs")
        if sys.platform == "win32":
            data = json.dumps({"cwd": "e:\\final_proj\\mice", "workspacePaths": [],
                               "toolCall": {"args": {"CommandLine": "gh pr merge 12"}}}).encode()
            argv = [sys.executable, str(home / G.COPY), "hook", "PreToolUse", "R:/repo"]
            code, out, err = _in_full_job(G.FULL_JOB, argv, data=data)
            t.ok(code == 0 and not out.strip(), "the installed copy stands aside inside a Full access turn", out or err)
        t.eq(call("PreToolUse", "git status"), None, "and prints NOTHING about git status: {} made Gemini refuse every command (2026-12-04)")
        t.eq(call("PreToolUse", "git push origin main", cwd="D:\\other"), None, "another project is left alone")
        t.eq(call("PreToolUse", raw="not json"), None, "input it cannot read does not stop Gemini")
        said = json.dumps(call("SessionStart"))
        t.ok("R:/repo/AI_RULES.md" in said and "Never push to main" in said, "the rules arrive with the real path", said[:200])
        t.eq(call("Stop", rows=[user, edit]).get("decision"), "continue", "a turn that changed files may not just stop")
        done = {"type": "PLANNER_RESPONSE", "content": "CHECKLIST\nbranch: x"}
        t.eq(call("Stop", rows=[user, edit, done]), None, "with the checklist it may")
        t.eq(call("Stop", rows=[user, edit], continuationActive=True), None, "it is asked once, never in a loop")
        t.eq(call("Stop", rows=[user, edit, done, user, {"type": "PLANNER_RESPONSE", "content": "hi"}]), None,
             "a later turn that only talks needs none")

    # the folder above the repo: what Gemini and Codex really open, on every PC
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "MICE_system"
        repo.mkdir()
        (repo / "AI_RULES.md").write_text("# shared\n- one rule")
        names = ["AGENTS.md", "CLAUDE.md", "GEMINI.md"]
        t.eq(G.write_parent(repo), [], "a plain copy of the repo does not write outside itself")
        t.eq(sorted(G.write_parent(repo, create=True)), names, "the installer writes all three on a new PC")
        t.eq(G.write_parent(repo, create=True), [], "nothing to do the second time")
        for n in names:
            (repo.parent / n).write_text("# Mice rules (pointer)\nold")
        (repo.parent / "CLAUDE.md").write_text("# somebody else's")
        t.eq(sorted(G.write_parent(repo, create=True)), ["AGENTS.md", "GEMINI.md"], "an old pointer is replaced, somebody else's file is not")
        t.contains((repo / ".local" / "backup" / "parent_rules" / "GEMINI.md").read_text(), "old", "the old text is kept")
        t.ok("AGENTS.md" in (repo.parent / "GEMINI.md").read_text(), "GEMINI.md points at the one AGENTS.md")
        claude = G.parent_rules(repo)["CLAUDE.md"]
        t.ok(claude.endswith("\n@MICE_system/CLAUDE.md\n") and "Never push to main" in claude and "AGENTS.md" not in claude,
             "CLAUDE.md imports the repo's CLAUDE.md, so Claude reads one copy of the rules", claude[-200:])
        agents = (repo.parent / "AGENTS.md").read_text()
        t.ok(repo.as_posix() + "/AI_RULES.md" in agents and "Never push to main" in agents and agents.endswith("- one rule"),
             "AGENTS.md (Codex and Gemini load it) holds the hard rules, the real path and all of AI_RULES.md", agents[:300])
        (repo / "AI_RULES.md").write_text("# shared\n- a changed rule")
        t.ok(G.write_parent(repo) == ["AGENTS.md"] and (repo.parent / "AGENTS.md").read_text().endswith("- a changed rule"),
             "a changed rule reaches the folder above the repo")
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))   # noqa: E731
        git("init", "-q"), git("add", "AI_RULES.md"), git("commit", "-qm", "x"), git("update-ref", "refs/remotes/origin/main", "HEAD")
        (repo / "AI_RULES.md").write_text("# an unmerged branch")
        t.eq(G.write_parent(repo), [], "the copy follows main, not the branch the folder happens to be on")
        side = Path(tmp) / "wt_task"
        git("worktree", "add", "-q", "-b", "task", str(side))
        G.write_parent(side)
        agents = (repo.parent / "AGENTS.md").read_text()
        t.ok(repo.name + "/AI_RULES.md" in agents and "wt_task" not in agents, "a task worktree never becomes the repo path", agents[:300])

        # main_root resolves linked worktrees (e.g. Codex worktrees) to the main checkout, and stale worktrees never downgrade the guard
        (repo / "tools").mkdir(exist_ok=True)
        (repo / "tools" / "gemini_guard.py").write_bytes((F.CODE / "tools" / "gemini_guard.py").read_bytes())
        git("add", "tools/gemini_guard.py"), git("commit", "-qm", "guard v1"), git("update-ref", "refs/remotes/origin/main", "HEAD")
        stale = Path(tmp) / "wt_stale"
        git("worktree", "add", "-q", "--detach", str(stale), "origin/main")
        got_root = subprocess.run([sys.executable, "-c",
                                   "import sys; sys.path.insert(0, sys.argv[1]); import gemini_guard as G; print(G.main_root())",
                                   str(stale / "tools")], capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        t.eq(Path(got_root).resolve(), repo.resolve(), "main_root resolves a linked worktree to the main checkout")
        (repo / "tools" / "gemini_guard.py").write_text("# v2-gemini-guard\n", encoding="utf-8")
        git("add", "tools/gemini_guard.py"), git("commit", "-qm", "guard v2"), git("update-ref", "refs/remotes/origin/main", "HEAD")
        stale_home = Path(tmp) / "stale_gemini_home"
        stale_home.mkdir()
        G.install(stale_home, repo.as_posix(), repo=stale)
        t.contains((stale_home / G.COPY).read_text(encoding="utf-8"), "# v2-gemini-guard",
                   "a stale worktree installs origin/main's Gemini guard instead of downgrading")
        t.eq(G.state(stale_home, repo.as_posix(), repo=stale), "installed", "and sees the origin/main Gemini guard as up to date")
        (stale / "tools" / "gemini_guard.py").write_text("# local-v3-gemini-guard\n", encoding="utf-8")
        G.install(stale_home, repo.as_posix(), repo=stale)
        t.contains((stale_home / G.COPY).read_text(encoding="utf-8"), "# local-v3-gemini-guard",
                   "while a local edit on the branch still wins")
    size = len((F.CODE / "AI_RULES.md").read_bytes())
    t.ok(size < 23000, "AI_RULES.md stays under Antigravity's 24,000 bytes for one rules file", size)

    ensure = (F.CODE / "tools" / "pc_assistant_ensure.py").read_text(encoding="utf-8")
    t.ok("gemini_guard.install(" in ensure and "gemini_guard.write_parent(" in ensure, "the start-of-task command refreshes both")
    steps = (F.CODE / "tools" / "installer" / "steps.py").read_text(encoding="utf-8")
    t.contains(steps, "write_parent(c.ours, create=True)", "the installer writes them on a new PC")
