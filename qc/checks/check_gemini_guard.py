"""Gemini cannot push to main, skip the hooks or jump the QC queue, and gets the rules by itself.

User 2026-12-04: Gemini keeps skipping the rules although it works in the project folder. Cause: Gemini and
Codex both open the folder ABOVE the repo (E:/final_proj/mice, C:/MICE), where no rules file was loaded; the pointer
put there later named a path that does not exist. tools/gemini_guard.py writes real rules there and installs
Antigravity hooks. Asserted:
 * the three real pushes to main of 2026-12-03 (a worktree in a variable, `git -C $wt push origin HEAD:main`) are denied,
   as are quoted, nested-shell and --no-verify forms, switching git hooks off, --no-lock and gh pr merge;
 * ordinary commands, branch pushes and a commit message that only TALKS about main go through;
 * a merge in a friend's repo asks the person, and so does a push that rewrites or deletes a branch; a plain push is allowed;
 * a command that could wake the user's phone camera is denied, and no program in tools/ or qc/ opens one by number;
 * Claude and Codex get the same judge in the folder above the repo, not only Gemini (user 2026-12-26);
 * in a Full access turn of the desk app the merge, main and hook rules are off, the others stay (user 2026-12-11);
 * the rules arrive at the session start, a turn that changed files must end with the checklist, once;
 * the whole thing as the program Antigravity starts: JSON in, JSON out, and nothing at all when it has no opinion or cannot read its input;
 * the files above the repo are written on a new PC and refreshed on an old one, from one source, and never over
   somebody else's file; a chat about another project is left alone; installing keeps other hooks.
"""
import json
import shlex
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
FRIENDS = [r"cd e:\final_proj\mice\Face_Regonize; git push --force origin main", "git -C E:/final_proj/mice/Photobooth push origin +main",
           "git -C E:/final_proj/mice/APOE push origin --delete x", "git -C E:/final_proj/mice/APOE push -uf origin x",
           "git -C E:/final_proj/mice/APOE push origin :x", "git -C E:/final_proj/mice/APOE push --force-with-lease origin x",
           "gh pr merge 3 -R Kittifirst/Photobooth-APOE --squash"]
FRIEND_PUSHES = [r"cd e:\final_proj\mice\Face_Regonize; git push origin main", "git -C E:/final_proj/mice/APOE push -u origin fix-door",
                 "git -C E:/final_proj/mice/All-Jao-Games push"]
PHONES = [
    'ffmpeg -f dshow -i video="manny (Windows Virtual Camera)" -frames:v 1 x.png', "ffplay -f dshow -i 'video=Galaxy Tab S9'",
    'python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"', "py -3.13 -c 'import cv2; [cv2.VideoCapture(i) for i in range(4)]'",
    "python - <<'EOF'\nimport cv2\nfor i in range(3):\n    cap = cv2.VideoCapture(i)\nEOF",
    'python -c "import cv2; cv2.VideoCapture(n, cv2.CAP_DSHOW)"',
    "python - <<'EOF'\nimport cv2\nfor index in range(4):\n    cap = cv2.VideoCapture(index)\nEOF",
    'agent-browser eval "navigator.mediaDevices.getUserMedia({video:true})"', 'cmd /c "ffmpeg -f dshow -i video=iPhone x.png"',
]
NOT_PHONES = [
    'ffmpeg -f dshow -i video="FHD Camera" -frames:v 1 iphone-check.png', "ffmpeg -list_devices true -f dshow -i dummy",
    'python -c "import cv2; cv2.VideoCapture(\'a.mp4\')"', "python -c 'import cv2; cv2.VideoCapture(path)'",
    "python -c 'import cv2; [cv2.VideoCapture(path) for path in range_files]'",
    'rg -n "VideoCapture(0)" tools', 'git commit -m "never cv2.VideoCapture(0) or getUserMedia({video:true})"',
    'agent-browser eval "navigator.mediaDevices.getUserMedia({audio:true})"',
    "agent-browser eval \"navigator.mediaDevices.getUserMedia({video:{deviceId:{exact:id}}})\"",
]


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
    for c in PHONES:
        t.eq((G.judge(c) or ["", ""])[1], G.CAMERA, "may wake the phone camera: " + c[:60])
    for c in NOT_PHONES:
        t.eq(G.judge(c), None, "opens no phone camera: " + c[:60])
    for d in ("tools", "qc"):
        for f in sorted((F.CODE / d).rglob("*.py")):
            code = f.read_text(encoding="utf-8", errors="replace")
            if "VideoCapture" in code and f.name not in ("check_gemini_guard.py", "gemini_guard.py"):
                t.ok(not G.by_number(code), "opens no camera by number: " + f.name)
    import boot_probe as B
    import cam_day
    from unittest import mock
    cv2, opened = mock.MagicMock(), []
    shot = lambda cmd, **k: opened.append(cmd[cmd.index("-i") + 1]) or mock.Mock(returncode=0, stdout=bytes([90]) * 2304)
    with mock.patch.object(B.subprocess, "run", side_effect=shot):
        with mock.patch.object(B, "camera_names", return_value=["manny (Windows Virtual Camera)", "FHD Camera"]):
            t.eq(B.cameras(), {"manny (Windows Virtual Camera)": "a phone, not opened", "FHD Camera": "mean 90"},
                 "the boot probe names the phone and looks at the PC camera")
        t.eq(opened, ["video=FHD Camera"], "it opens only by name, never the phone")
        with mock.patch.object(B, "camera_names", return_value="no ffmpeg"):
            B.cameras()
        t.eq(len(opened), 1, "without names it opens nothing")
    listed = json.dumps({"cameras": [{"name": "Galaxy Tab S9", "dev": "pc:Galaxy Tab S9"},
                                     {"name": "FHD Camera", "dev": "pc:FHD Camera"}]}).encode()
    with tempfile.TemporaryDirectory() as tmp, \
            mock.patch.object(cam_day, "get", side_effect=lambda url, **k: listed if url.endswith("cameras") else b"") as asked:
        cam_day.run("http://x", Path(tmp))
    t.eq([c.args[0].rsplit("=", 1)[-1] for c in asked.call_args_list][1:], ["pc%3AFHD%20Camera"],
         "the camera day asks no phone for a picture")
    with mock.patch.dict(sys.modules, {"cv2": cv2}), mock.patch.object(B.urllib.request, "urlopen", side_effect=OSError("no hub")) as asked:
        B.via_hub(["Galaxy Tab S9", "FHD Camera"])
    t.eq([c.args[0].rsplit("=", 1)[1] for c in asked.call_args_list], ["pc%3AFHD%20Camera"], "nor asks the hub for a phone")

    def shared(command, cwd="E:\\final_proj\\MICE", **k):
        return (G.tool_answer({"cwd": cwd, "tool_input": {"command": command}}, **k).get("hookSpecificOutput") or {}).get("permissionDecision")
    t.eq([shared(c) for c in ("shutdown /r", "git push origin main", "gh pr merge 1", PHONES[0], "git status")],
         ["deny"] * 4 + [None], "Claude is held to the same rules")
    t.eq((shared(FRIENDS[0]), shared(FRIENDS[0], codex=True)), ("ask", "deny"),
         "a friend's repo: Claude asks; Codex has no ask (it would run it), so it is denied")
    t.eq(shared("git push origin main", cwd="D:\\other"), None, "another project is left alone")
    t.eq([shared(c, codex=codex) for c in FRIEND_PUSHES for codex in (False, True)], [None] * 6,
         "a plain push to a friend's repo goes through, for Codex too")
    t.eq(shared(FRIEND_PUSHES[0] + " --no-verify"), "deny", "but never past the git hooks")
    t.eq(shared(FRIEND_PUSHES[0] + "; git -C E:/final_proj/MICE/mice_system push origin main"), "deny", "and our main stays shut on the same line")
    for c in ("gh pr merge gemini/photobooth", 'gh pr merge 42 --squash --subject "Fix APOE sync"'):
        t.eq((G.judge(c) or [""])[0], "deny", "a friend's name in a branch or title is still our merge: " + c)
    apoe = "E:\\final_proj\\MICE\\APOE"
    got = G.answer("PreToolUse", {"cwd": apoe, "toolCall": {"args": {"CommandLine": "git push -f origin feat"}}}, "R:/repo")
    t.eq(got.get("decision"), "force_ask", "Gemini too asks for a forced push from inside a friend's folder")
    t.eq([shared(c, cwd=apoe) for c in ("git -C E:\\final_proj\\MICE\\mice_system push origin main", "gh pr merge 12 -R owner/mice_system")],
         ["deny", "deny"], "a command that names our repo is judged as ours")
    t.eq(shared("git -C ../mice_system push origin main", cwd=apoe), "deny", "a relative -C leaves the friend's folder")
    t.eq(shared("""powershell -NoProfile -Command git commit -m 'fix "a (b)"' --no-verify"""), "deny",
         "quotes inside a message do not hide what follows")
    cam = "can wake a camera, seen by review: "
    for c in ("python - <<'EOF'\nimport subprocess\nsubprocess.run('ffmpeg -f dshow -i video=\"manny (Windows Virtual Camera)\" x.png', shell=True)\nEOF",
              'agent-browser eval "navigator.mediaDevices.getUserMedia({video:true}).then(ds => ds.map(d => d.deviceId))"',
              'cmd /c ffmpeg -f dshow -i video="manny (Windows Virtual Camera)" -frames:v 1 x.png',
              'cmd /c python -c "import cv2; cv2.VideoCapture(0)"',
              "@'\nimport cv2\ncv2.VideoCapture(0)\n'@ | python -",
              "@'\nimport cv2\ncv2.VideoCapture(0)\n'@ | python",
              """powershell -NoProfile -Command python -c 'import cv2; print("cam (0)"); cv2.VideoCapture(0)'""",
              'python -c "import cv2; cv2.VideoCapture(-1)"', 'python -c "import cv2; cv2.VideoCapture(index=0)"',
              'python -c "import cv2; [cv2.VideoCapture(i, 700) for i in range(4)]"'):
        t.eq((G.judge(c) or ["", ""])[1], G.CAMERA, cam + c[:70])
    for c in ('python -c \'import subprocess; subprocess.run(["ffmpeg", "-f", "dshow", "-i", "video=FHD Camera", "iphone-check.png"])\'',
              'agent-browser eval "navigator.mediaDevices.getUserMedia({audio:true, video:false})"'):
        t.eq(G.judge(c), None, "no phone camera in it: " + c[:70])
    t.eq((G.judge("powershell -NoProfile -Command git push origin main") or [""])[0], "deny", "an unquoted shell line is read too")
    settings = json.loads((F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = json.dumps(settings.get("hooks", {}).get("PreToolUse"))
    t.ok("Bash|PowerShell" in wired and "tools/gemini_guard.py" in wired and "claude; fi" in wired, "Claude is wired to it", wired[:200])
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

        above, person = Path(tmp) / "MICE", Path(tmp) / "person"
        (above / "mice_system").mkdir(parents=True), (person / ".codex").mkdir(parents=True), (person / ".claude").mkdir()
        t.eq(sorted(G.install_others(above / "mice_system", home=person)), ["Codex"], "a folder without our CLAUDE.md gets no Claude hook")
        (above / "CLAUDE.md").write_text("x"), (above / ".claude").mkdir()
        book = above / ".claude" / "settings.json"
        book.write_text('{"model": "m", "hooks": {"PreToolUse": [{"matcher": "Edit", "hooks": []}], "Stop": [{"hooks": '
                        '[{"type": "command", "command": "python end_guard.py"}, {"type": "command", "command": "python save_session.py"}]}]}}')
        t.eq(G.install_others(above / "mice_system", home=person), {"Claude": "installed", "Codex": "up to date"}, "Claude and Codex are wired")
        before = book.read_bytes()
        t.eq(G.install_others(above / "mice_system", home=person)["Claude"], "up to date", "the second time writes nothing")
        real, n = G.source_bytes, []
        with mock.patch.object(G, "source_bytes", side_effect=lambda r=None: (n.append(1), book.write_bytes(before + b" " * len(n))) and real(r)):
            t.contains(G.install_book(book, above / "mice_system"), "left alone", "a file saved while we write is not overwritten")
        book.write_bytes(before)
        got = json.loads(before)
        t.ok(got["model"] == "m" and [h["matcher"] for h in got["hooks"]["PreToolUse"]] == ["Edit", "Edit|Write|NotebookEdit|Bash|PowerShell", "Bash|PowerShell"]
             and json.dumps(got["hooks"]["Stop"]).count("end_guard.py") == 1 and "save_session.py" in json.dumps(got["hooks"]["Stop"]) and book.read_bytes() == before, "other settings are kept", got)
        # another python that exists stays in the line: a changed line makes Codex drop the user's trust
        other = Path(tmp) / "python.exe"
        other.write_text("x")
        cfg = person / ".codex" / "hooks.json"
        kept = cfg.read_text()
        cfg.write_bytes(kept.replace(Path(sys.executable).as_posix(), other.as_posix()).encode())  # same line ends as installed
        t.eq(G.install_others(above / "mice_system", home=person)["Codex"], "up to date", "the python in an installed line is kept")
        other.unlink()
        t.eq((G.install_others(above / "mice_system", home=person)["Codex"], cfg.read_text()), ("installed", kept), "one that is gone is replaced")

        def as_program(hook):
            line = hook["command"]
            if hook.get("shell") == "powershell":
                return ["powershell", "-NoProfile", "-Command", line]
            return line if sys.platform == "win32" else shlex.split(line)
        guard = above / "mice_system" / "tools" / "end_guard.py"
        for who, cfg in (("claude", book), ("codex", person / ".codex" / "hooks.json")):
            line = as_program(json.loads(cfg.read_text())["hooks"]["Stop"][-1]["hooks"][0])

            def stop():
                r = subprocess.run(line, input=b'{"cwd": "mice_system/here"}', capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                return r.returncode, r.stdout.decode().strip()
            t.eq(stop(), (0, ""), "%s may stop when the repo is gone" % who)
            guard.parent.mkdir(exist_ok=True)
            guard.write_text("import json, sys\nprint(json.load(sys.stdin)['cwd'])\n")
            t.eq(stop(), (0, "mice_system/here"), "%s's Stop hook reaches end_guard.py" % who)
            r = subprocess.run(line, input=b'{"cwd": "D:/other"}', capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            t.eq((r.returncode, r.stdout.strip()), (0, b""), "%s's Stop hook leaves another project alone" % who)
            r = subprocess.run(line, input=b'{"cwd": "E:/final_proj/MICE/APOE"}', capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            t.eq((r.returncode, r.stdout.strip()), (0, b""), "%s's Stop hook leaves a friend's repo alone" % who)
            guard.unlink()
            line = as_program(json.loads(cfg.read_text())["hooks"]["PreToolUse"][-1]["hooks"][0])
            for command, want in (("git push origin main", "deny"), ("git status", None)):
                r = subprocess.run(line, input=json.dumps({"cwd": str(above).replace("MICE", "mice_system"), "tool_input": {"command": command}}).encode(),
                                   capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                said = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout.strip() else None
                t.ok(said == want, "%s's installed hook, run as a program: %s" % (who, command), r.stderr[-200:])
        book.write_text("{broken")
        t.ok("left alone" in G.install_others(above / "mice_system", home=person)["Claude"] and book.read_text() == "{broken", "broken settings are left alone")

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
        t.eq(call("PreToolUse", "git push origin HEAD:main", cwd="D:\\work\\final_proj_mice").get("decision"), "deny", "and in a clone with the name GitHub gives it")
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
    t.ok("gemini_guard.install_others(" in ensure, "and Claude's and Codex's hooks")
    steps = (F.CODE / "tools" / "installer" / "steps.py").read_text(encoding="utf-8")
    t.contains(steps, "write_parent(c.ours, create=True)", "the installer writes them on a new PC")
    t.contains(steps, "gemini_guard.install_others(", "and wires Claude and Codex")
