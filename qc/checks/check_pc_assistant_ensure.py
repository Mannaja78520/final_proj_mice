"""Any AI turns the PC assistant's keep-running check on by itself, once, and never against the user's stop.

User 2026-11-27: whichever AI starts a task runs `python tools/pc_assistant_ensure.py` (no double-click); after a
restart the user's first message means "continue" and the AI runs it again; nothing starts by itself at logon;
"Stop PC Assistant" must hold. Everything here uses a throwaway task name, a throwaway root and a harmless script.
"""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
from unittest import mock
from pathlib import Path

import qc as F

AREA = "tooling"
TITLE = "the ensure step turns the check on once, respects Stop, never adds a logon trigger; AIs are told to run it"


def _load(path):
    spec = importlib.util.spec_from_file_location("mice_pc_ensure", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(t):
    if os.name != "nt":
        t.ok(True, "the keep-running check is a Windows Scheduled Task")
        return
    box = Path(tempfile.mkdtemp(prefix="qc_ensure_"))
    root = box / "root"
    (root / ".local").mkdir(parents=True)
    dummy = box / "dummy.ps1"
    dummy.write_text("Set-Content -Path '%s' -Value ok" % str(box / "ran.txt").replace("'", "''"), encoding="utf-8")
    name = "MiceEnsureQC%d" % os.getpid()
    py = [sys.executable, str(F.CODE / "tools" / "pc_assistant_ensure.py"), "--root", str(root),
          "--task-name", name, "--script", str(dummy), "--home", str(F.CODE)]

    def ensure(*extra):
        r = subprocess.run(py + list(extra), capture_output=True, text=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, r.stdout.strip()

    def triggers():
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-ScheduledTask -TaskName '%s' -ErrorAction SilentlyContinue).Triggers | "
                            "ForEach-Object { $_.CimClass.CimClassName }" % name],
                           capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout.split()

    def _sweep_stale_qc_tasks():
        ps = (
            "Get-ScheduledTask -TaskName 'MiceEnsureQC*' -ErrorAction SilentlyContinue | ForEach-Object { "
            "$n = $_.TaskName; "
            "if ($n -match '^MiceEnsureQC(\\d+)$') { "
            "$p = [int]$Matches[1]; "
            "if ($p -ne %d -and -not (Get-Process -Id $p -ErrorAction SilentlyContinue)) { "
            "Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue } } }" % os.getpid()
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    _sweep_stale_qc_tasks()
    uninst = F.CODE / "tools" / "rc_watchdog_uninstall.ps1"
    try:
        rc, out = ensure("--status")
        t.ok("off" in out, "before: the check is off", out)
        rc, out = ensure()
        t.ok(rc == 0 and "Turned on" in out, "the first run turns it on", out)
        kinds = triggers()
        t.ok(kinds and not any("Logon" in k for k in kinds),
             "and registers NO logon trigger (nothing starts by itself at logon)", repr(kinds))
        rc, out = ensure()
        t.ok(rc == 0 and "already on" in out, "the second run changes nothing: idempotent", out)
        rc, out = ensure("--status")
        t.ok("on" in out and "off" not in out, "status says on", out)

        # installed from a worktree that was later removed: the task fails every run, so "already on" was a lie
        gone = box / "worktree"
        (gone / "tools").mkdir(parents=True)
        (gone / "config").mkdir()
        for rel in ("tools/rc_watchdog_install.ps1", "tools/rc_watchdog.ps1", "config/rc_watchdog.json"):
            shutil.copy2(F.CODE / rel, gone / rel)
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(gone / "tools" / "rc_watchdog_install.ps1"), "-NoStart", "-TaskName", name,
                        "-Script", str(dummy)], capture_output=True, text=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        shutil.rmtree(gone)
        rc, out = ensure("--status")
        t.ok("broken" in out, "status says broken when the task's folder is gone", out)
        rc, out = ensure()
        t.ok(rc == 0 and "Repaired" in out, "the next run installs it again from the main folder", out)
        rc, out = ensure()
        t.ok("already on" in out, "and after the repair it is simply on", out)

        # the user pressed Stop: no AI may turn it on again
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(uninst),
                        "-TaskName", name], capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        rc, out = ensure("--off")
        t.ok(rc == 0 and (root / ".local" / "pc_assistant_off.json").exists(), "Stop writes the off flag", out)
        rc, out = ensure()
        t.ok("turned off by the user" in out and not triggers(),
             "while the flag is there an AI's ensure step does NOT install it", out)
        rc, out = ensure("--on")
        rc, out = ensure()
        t.ok("Turned on" in out, "Start clears the flag and the next ensure installs it", out)
    finally:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(uninst),
                        "-TaskName", name], capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _sweep_stale_qc_tasks()
    t.ok(not triggers(), "the throwaway task is gone again")

    # a REAL start (root is the tool's own tree) also installs the guards: that step must not change which folder the
    # task is installed from (2026-12-10 it did: the Gemini config folder, "rc_watchdog_install.ps1 does not exist")
    mod = _load(F.CODE / "tools" / "pc_assistant_ensure.py")
    seen = []
    guards = {"git_guard": mock.MagicMock(), "gemini_guard": mock.MagicMock()}
    with mock.patch.dict(sys.modules, guards), mock.patch.object(mod, "installed", return_value=False),             mock.patch.object(Path, "exists", return_value=False), mock.patch.object(mod, "main_checkout", return_value=F.CODE),             mock.patch.object(mod.subprocess, "run", side_effect=lambda c, **k: seen.append(c) or mock.MagicMock(returncode=0)),             contextlib.redirect_stdout(io.StringIO()):
        mod.main(["--task-name", name])
    script = next((c[c.index("-File") + 1] for c in seen if "-File" in c), "")
    t.ok(script == str(F.CODE / "tools" / "rc_watchdog_install.ps1"), "a real task start installs from the repo's own folder", script)

    # the AIs are told, and the launchers say it in plain words
    hint = subprocess.run([sys.executable, str(F.CODE / "tools" / "resume_hint.py")], capture_output=True,
                          text=True, timeout=60, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    t.ok("pc_assistant_ensure.py" in hint and "FIRST message" in hint,
         "a new session is told to run the ensure step and that the first message after a restart means continue", hint[:120])
    handoff = (F.CODE / "HANDOFF.md").read_text(encoding="utf-8")
    t.ok("pc_assistant_ensure.py" in handoff, "HANDOFF.md carries the rule for every AI")
    mem = list((F.CODE / "handoff" / "memory").glob("pc-assistant-ensure*.md"))
    t.ok(mem, "and it is in the shared memory")
    import json
    import re
    text = (F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8")
    prompts = json.loads(text)["prompts"]
    t.ok(all("pc_assistant_ensure" in prompts[k] for k in ("handoff", "resume", "handoff_round")),
         "Codex and Gemini are told in their task-start text")
    ldir = F.CODE / "main_python" / "launchers"
    start = (ldir / "Start PC Assistant.bat").read_text(encoding="utf-8")
    stop = (ldir / "Stop PC Assistant.bat").read_text(encoding="utf-8")
    t.ok("just send any message" in start and "--on" in start,
         "Start says in plain words: after a restart just send any message; and clears the off flag")
    t.ok("--off" in stop and "no AI will turn it on again" in stop,
         "Stop writes the off flag and says so in plain words")
