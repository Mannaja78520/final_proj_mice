#!/usr/bin/env python3
"""Make sure the PC assistant's keep-running check is installed. Idempotent, no questions.

    python tools/pc_assistant_ensure.py            install it if it is not installed (what every AI runs when it starts a task)
    python tools/pc_assistant_ensure.py --status   one plain line: on / off / turned off by the user
    python tools/pc_assistant_ensure.py --off      the user stopped the assistant: AIs must not turn it on again
    python tools/pc_assistant_ensure.py --on       clear that flag (the Start launcher does)

User 2026-11-27: whichever AI starts a task (Claude, GPT Codex, Gemini) turns the check on itself, nobody double-clicks.
The check still has NO logon trigger and removes itself at a shutdown / restart (tools/rc_watchdog.ps1); after a restart the
user's first message to any AI means "continue", and the AI runs this again. "Stop PC Assistant" writes the off flag, so a
stopped assistant is not switched back on behind the user's back.
Tests pass --root, --task-name and --script so nothing real is touched.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def task_name(root):
    text = (root / "config" / "rc_watchdog.json").read_text(encoding="utf-8")
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", text))["taskName"]


def main_checkout(code):
    """The repo's own folder, also when run from a worktree: a worktree is removed later and takes the task's script with it."""
    try:
        r = subprocess.run(["git", "-C", str(code), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
    except OSError:
        return code                              # no git: an installed copy is its own home
    common = Path(r.stdout.strip())
    return common.parent if r.returncode == 0 and common.name == ".git" else code


def task_home(name):
    """The folder the installed task runs in ("" when it cannot be read)."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                        "(Get-ScheduledTask -TaskName '%s').Actions[0].WorkingDirectory" % name.replace("'", "''")],
                       capture_output=True, text=True, encoding="utf-8", timeout=60, creationflags=NO_WINDOW)
    return r.stdout.strip()


def stale(name, home):
    """True when the task would run nothing, or a copy that is not the repo's own folder (2026-12-10: a removed
    worktree left the task failing every 3 minutes for 8 days while this tool said "already on")."""
    got = task_home(name)
    if not got:
        return False                             # unreadable: leave it alone
    return not (Path(got) / "tools" / "rc_watchdog.ps1").is_file() or Path(got).resolve() != home.resolve()


def installed(name):
    r = subprocess.run(["schtasks", "/Query", "/TN", name], capture_output=True, text=True,
                       creationflags=NO_WINDOW)
    return r.returncode == 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--on", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--task-name", default="")
    ap.add_argument("--script", default="", help="run this script instead of the real watchdog (tests)")
    ap.add_argument("--home", default="", help="the folder the task must run from (default: the main checkout)")
    a = ap.parse_args(argv)
    run_dir = Path(a.home) if a.home else main_checkout(ROOT)
    root = Path(a.root)
    flag = root / ".local" / "pc_assistant_off.json"
    name = a.task_name or task_name(root)

    if a.off:
        flag.parent.mkdir(exist_ok=True)
        flag.write_text(json.dumps({"why": "the user stopped the PC assistant"}), encoding="utf-8")
        print("The PC assistant is turned off; no AI will turn it on again until you open Start PC Assistant.")
        return 0
    if a.on:
        flag.unlink(missing_ok=True)
        print("The PC assistant may be turned on again.")
        return 0
    if root == ROOT and not a.status:            # every AI runs this at a task start: guard git as well
        try:
            import drive_root_guard
            drive_root_guard.capture(ROOT)
            import git_guard
            d = git_guard.hooks_dir(str(HERE))
            if d and git_guard.state(d) != "installed":
                print("Git guard: %s" % git_guard.install(d))
            import gemini_guard
            home, repo = Path.home() / ".gemini" / "config", gemini_guard.main_root()
            if gemini_guard.state(home, repo) in ("not installed", "old"):
                print("Gemini guard: %s" % gemini_guard.install(home, repo))
            gemini_guard.write_parent(repo)
            for who, said in gemini_guard.install_others(repo).items():
                if said != "up to date":
                    print("%s guard: %s" % (who, said))
        except OSError as e:
            print("Git or Gemini guard: could not be installed (%s)" % e)
    if flag.exists():
        print("The PC assistant is turned off by the user (Stop PC Assistant); not installing the keep-running check.")
        return 0
    if sys.platform != "win32":
        print("The keep-running check is a Windows Scheduled Task; nothing to do on this system.")
        return 0
    if a.status:
        on = installed(name)
        word = "broken (its folder is gone or is not the main one); run without --status to repair" if on and stale(name, run_dir) else ("on" if on else "off")
        print("The keep-running check is %s." % word)
        return 0
    repair = installed(name) and stale(name, run_dir)
    if installed(name) and not repair:
        print("The keep-running check is already on.")
        return 0
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
           str(run_dir / "tools" / "rc_watchdog_install.ps1"), "-NoStart", "-TaskName", name]
    if a.script:
        cmd += ["-Script", a.script]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, creationflags=NO_WINDOW)
    if r.returncode != 0:
        print("Could not turn on the keep-running check: %s" % (r.stderr or r.stdout).strip()[-200:])
        return 1
    print("%s the keep-running check (low priority, no window; it removes itself when the PC restarts)."
          % ("Repaired" if repair else "Turned on"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
