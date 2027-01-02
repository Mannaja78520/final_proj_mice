#!/usr/bin/env python3
"""Watch every AI worker for usage limits; resume after the reset or hand the work on.

    python tools/ai_watch.py start | stop        turn the watcher ON / OFF (in the background, low priority)
    python tools/ai_watch.py status              ON/OFF, limits, scheduled and running jobs, last events
    python tools/ai_watch.py providers           show the local provider switches
    python tools/ai_watch.py provider codex off  disable managed Codex/GPT use (on to enable)
    python tools/ai_watch.py install | uninstall put / remove the desktop shortcuts AI Watch ON and OFF
    python tools/ai_watch.py run                 the watcher loop itself, in this window (start runs it hidden)
    python tools/ai_watch.py tick                one pass, then exit
    python tools/ai_watch.py parse "<text>" [--provider codex]   what the watcher would read from a message

User 2026-10-29: Codex and Gemini stop at a usage limit and never come back by
themselves; Claude does, but a weekly limit leaves its work stuck for days.
Rules and commands are in config/ai_watch.json; state and logs in _out/ai_watch/.
User 2026-10-29 (later): never start at logon, it costs RAM and heat while
gaming or when no AI runs; the user turns it on and off from the desktop.
The shortcuts run a small launcher (%LOCALAPPDATA%/MiceAIWatch/launch.py) that
tries the renamed repo, the old name, then the copy install ran from, so the
code -> mice_system rename and the merge need no new install.
"""
import argparse
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import RepoLayout  # noqa: E402  one root rule for every tool (A51-1)
from limitwatch.jobs import pid_alive  # noqa: E402
from limitwatch.watcher import Watcher  # noqa: E402
from limitwatch.worktrees import main_worktree  # noqa: E402

LAYOUT = RepoLayout(Path(__file__).resolve().parent)
TASK = "MiceAIWatch"
STARTUP = Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs\Startup" / (TASK + ".vbs")


def main_file(rel, root=None, fallback=None):
    """Return `main_worktree(root) / rel` when that file exists, else `root / rel` or `fallback`."""
    base = Path(root) if root is not None else LAYOUT.work
    cand = main_worktree(base) / rel
    if cand.is_file():
        return cand.resolve()
    own = base / rel
    if own.is_file():
        return own.resolve()
    return Path(fallback).resolve() if fallback is not None else own.resolve()


def load_cfg(path=None):
    return json.loads(Path(path or main_file(Path("config") / "ai_watch.json")).read_text(encoding="utf-8"))


def load_agents_cfg(cfg, root=None):
    rel = cfg.get("agents_config")
    if not rel or not cfg.get("providers"):
        return None
    base = Path(root) if root else LAYOUT.work
    path = Path(rel) if Path(rel).is_absolute() else (base / rel)
    if not path.exists() and not Path(rel).is_absolute():
        path = main_worktree(base) / rel
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def make(args):
    cfg = load_cfg(args.config)
    repo_root = main_worktree(LAYOUT.real)
    out = Path(args.out) if args.out else (repo_root / LAYOUT.data["out"]["home"] / "ai_watch")
    return Watcher(cfg, out, repo_root, agents_cfg=load_agents_cfg(cfg, root=repo_root))


def control(cfg):
    return cfg.get("control", {})


# Windows priority class / POSIX nice per config name.
PRIORITY = {"idle": (0x40, 19), "below_normal": (0x4000, 10), "normal": (0x20, 0)}


def lower_priority(name):
    cls, nice = PRIORITY.get(name, PRIORITY["idle"])
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.argtypes = []
            k.GetCurrentProcess.restype = wintypes.HANDLE
            k.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            k.SetPriorityClass.restype = wintypes.BOOL
            k.SetPriorityClass(k.GetCurrentProcess(), cls)
        elif nice:
            os.nice(nice)
    except Exception:  # a lower priority is a courtesy, never a reason not to watch
        pass


def watcher_pid(w):
    """The running watcher's pid, or 0. The loop touches watcher.pid after every
    pass, so a pid left by a crash or a reboot (and maybe reused by a game)
    goes stale after two passes instead of reading as ON forever."""
    pidf = w.out / "watcher.pid"
    try:
        pid = int(pidf.read_text().strip())
        age = time.time() - pidf.stat().st_mtime
    except (OSError, ValueError):
        return 0
    return pid if pid_alive(pid) and age < 2 * w.cfg["poll_seconds"] + 60 else 0


def wake_in(w):
    """Seconds to the next pass: the poll, or sooner when a resume falls due."""
    wait, now = w.cfg["poll_seconds"], w.now()
    for j in w.state["jobs"]:
        if j["status"] == "pending":
            due = (dt.datetime.fromisoformat(j["due"]) - now).total_seconds() + 1
            wait = min(wait, max(10, due))  # 10 s floor: a job that will not fire is no busy loop
    for j in w.state.get("auto_jobs", {}).values():
        wait = min(wait, w.cfg.get("job_poll_seconds", 60))    # quota speed needs fresh readings
        if j.get("not_before"):
            wait = min(wait, max(2, (dt.datetime.fromisoformat(j["not_before"]) - now).total_seconds()))
    disp = getattr(w, "dispatcher", None)
    if disp and disp.completion.incoming_jobs():
        wait = min(wait, 5)
    return wait


def nap(w, stop):
    """Sleep wake_in(), waking every stop_check_seconds to look for the OFF flag and for a job of ours
    that died: that one is handled now, not at the next poll (user 2026-12-11)."""
    end = time.time() + wake_in(w)
    step = control(w.cfg).get("stop_check_seconds", 2)
    running = [j["pid"] for j in w.state.get("auto_jobs", {}).values() if j.get("pid") and pid_alive(j["pid"])]
    registry = getattr(w, "registry", None)
    switches = tuple(registry.enabled(aid) for aid in registry.ids()) if registry else ()
    while time.time() < end and not stop.exists() and all(pid_alive(p) for p in running):
        if registry and switches != tuple(registry.enabled(aid) for aid in registry.ids()):
            break
        time.sleep(max(0.05, min(step, end - time.time())))


def refresh_board(w):
    """Each tick: write the lease board to .local/handoff_board.md (a private log; AIs read the live
    `handoff.py board` instead) and log every task that turned LOST (owner's lease ran out while doing)."""
    try:
        root = Path(w.repo_root)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import datetime
        import handoff_lease as L
        now = datetime.datetime.now().astimezone()
        if w.dispatcher:
            tasks = [t for _, t, _ in w.dispatcher.discover_tasks(now)]
        else:
            tasks = [L.Task(f.stem, f.read_text(encoding="utf-8")) for f in sorted((root / "handoff" / "tasks").glob("*.md"))]
        out = root / ".local" / "handoff_board.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        before = out.read_text(encoding="utf-8") if out.exists() else ""
        out.write_text(L.board(tasks, now), encoding="utf-8")
        for t in tasks:
            line = L.board_line(t, now)
            if line.startswith("LOST") and line not in before:
                w.event("LOST task %s: owner %s, lease ended %s" % (t.name, t.owner, t.f.get("Lease-until")))
    except Exception as e:                                       # noqa: BLE001 - the board must never stop the watcher
        w.event("BOARD ERROR %r" % e)


def code_mtimes(tools_dir=None):
    """Snapshot mtimes of ai_watch.py and limitwatch/*.py so a long-lived watcher reloads after main updates."""
    base = Path(tools_dir) if tools_dir else Path(__file__).resolve().parent
    files = [base / "ai_watch.py"] + sorted((base / "limitwatch").glob("*.py"))
    out = {}
    for p in files:
        try:
            out[str(p)] = p.stat().st_mtime
        except OSError:
            pass
    return out


def code_changed(baseline, tools_dir=None):
    return code_mtimes(tools_dir) != baseline


def cmd_run(args):
    w = make(args)
    pidf, stop = w.out / "watcher.pid", w.out / "stop"
    w.out.mkdir(parents=True, exist_ok=True)
    if watcher_pid(w) not in (0, os.getpid()):
        print("already running, pid %d" % watcher_pid(w))
        return 0
    lower_priority(control(w.cfg).get("priority", "idle"))
    stop.unlink(missing_ok=True)
    pidf.write_text(str(os.getpid()))
    baseline = code_mtimes()
    reload_now = False
    w.event("WATCHER START pid=%d" % os.getpid())
    w.save()
    try:
        while not stop.exists():
            try:
                w.tick()
                refresh_board(w)
            except Exception as e:  # a bad line must not kill the watcher
                w.event("ERROR %r" % e)
                w.save()
            pidf.touch()
            local_jobs(w)
            if control(w.cfg).get("auto_stop_when_idle", True) and w.providers and not w.has_active_work():
                if idle_job(w):
                    continue
                w.event("WATCHER AUTO-STOP: no live lease, no queued task, no running job")
                w.save()
                break
            if code_changed(baseline) and not stop.exists():
                w.event("WATCHER RELOAD: watcher code changed on disk")
                w.save()
                reload_now = True
                break
            nap(w, stop)
    finally:
        pidf.unlink(missing_ok=True)
        w.event("WATCHER STOP pid=%d" % os.getpid())
        w.save()
    if reload_now and not stop.exists():     # OFF pressed meanwhile stays OFF
        try:
            relaunch(sys.argv)
        except OSError as e:
            w.event("ERROR restart after the code change failed, AI Watch is OFF: %r" % e)
            return 1
    return 0


def relaunch(argv):
    """Start the same command again on the new code. Not os.execv: Windows joins its arguments without quotes, so
    with python in "Program Files" the new process died at once and every update left AI Watch off (2026-12-23)."""
    py, flags = console_python()
    return subprocess.Popen([py] + list(argv), creationflags=flags, start_new_session=os.name != "nt",
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def say(args, cfg, key, extra=""):
    """Print; from a desktop shortcut (pythonw, no console) also show a box."""
    text = control(cfg).get("messages", {}).get(key, key) + extra
    try:
        print(text)
    except UnicodeEncodeError:  # a non-UTF-8 console or pipe: the Thai text still goes in the box
        print(text.encode("ascii", "backslashreplace").decode())
    if getattr(args, "popup", False) and os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "AI Watch", 0x40 | 0x10000 | 0x40000)


def local_jobs(w):
    """Small jobs for the model on this PC go on while nobody uses it, and stop by themselves (tools/local_ai.py)."""
    try:
        cfg = w.cfg.get("local_jobs", {})
        if not cfg.get("enabled"):
            return
        import local_ai
        if local_ai.waiting(Path(w.repo_root) / ".local" / "local_ai"):
            said = local_ai.start_when_free(cfg, *console_python())
            if said:
                w.event("LOCAL MODEL: " + said)
    except Exception as e:                       # noqa: BLE001 - never a reason to stop watching
        w.event("LOCAL MODEL ERROR %r" % e)


def idle_job(w):
    """Nothing is left to do: one small improvement a day may start now (tools/idle_improve.py)."""
    try:
        import idle_improve
        return idle_improve.run(w)
    except Exception as e:                       # noqa: BLE001 - never a reason to stay on
        w.event("IDLE ERROR %r" % e)
        return False


def cmd_start(args):
    w = make(args)
    if watcher_pid(w):
        say(args, w.cfg, "already_on")
        return 0
    if getattr(args, "if_work", False) and w.providers and not w.has_active_work():
        print("no work: the watcher stays off")
        return 0
    w.out.mkdir(parents=True, exist_ok=True)
    (w.out / "stop").unlink(missing_ok=True)
    launch_args = argparse.Namespace(**vars(args))
    if not getattr(launch_args, "config", None):
        cfg_file = main_file(Path("config") / "ai_watch.json", root=getattr(args, "root", None))
        if cfg_file.is_file():
            launch_args.config = str(cfg_file)
    argv, flags = launch_spec(launch_args, root=getattr(args, "root", None))
    if os.name == "nt":
        try:
            subprocess.Popen(argv, cwd=str(w.repo_root), creationflags=flags | 0x01000000, start_new_session=False,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            subprocess.Popen(argv, cwd=str(w.repo_root), creationflags=flags, start_new_session=False,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.Popen(argv, cwd=str(w.repo_root), creationflags=flags, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        if watcher_pid(w):
            say(args, w.cfg, "on")
            return 0
        time.sleep(0.1)
    say(args, w.cfg, "stuck")
    return 1


def ensure_running(root=None, cfg_path=None, out_dir=None, start_fn=None):
    """Ensure the single repo watcher is running under the main worktree (idempotent, `control.auto_start`)."""
    root_p = Path(root) if root else LAYOUT.work
    main_root = main_worktree(root_p)
    cpath = Path(cfg_path) if cfg_path else main_file(Path("config") / "ai_watch.json", root=root_p)
    if not cpath.is_file():
        return False
    cfg = load_cfg(cpath)
    if not control(cfg).get("auto_start", True):
        return False
    out = Path(out_dir) if out_dir else (main_root / "_out" / "ai_watch")
    w = Watcher(cfg, out, main_root, agents_cfg=load_agents_cfg(cfg, root=main_root))
    if watcher_pid(w):
        return True
    args = argparse.Namespace(config=str(cpath), out=str(out), popup=False, root=str(root_p))
    if start_fn is not None:
        return bool(start_fn(args))
    return cmd_start(args) == 0


def cmd_stop(args):
    """Raise the OFF flag; the loop sees it within stop_check_seconds and exits.
    A tick that hangs past stop_wait_seconds is killed. Resumed AI workers keep
    running: they are someone's work, not the watcher."""
    w = make(args)
    pid = watcher_pid(w)
    if not pid:
        say(args, w.cfg, "already_off")
        return 0
    (w.out / "stop").write_text("off", encoding="utf-8")
    end = time.time() + control(w.cfg).get("stop_wait_seconds", 20)
    while time.time() < end and pid_alive(pid):
        time.sleep(0.2)
    if pid_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        time.sleep(1)
    if pid_alive(pid):
        say(args, w.cfg, "stuck")
        return 1
    (w.out / "watcher.pid").unlink(missing_ok=True)
    say(args, w.cfg, "off")
    return 0


def _common(args):
    return sum((["--" + k, getattr(args, k)] for k in ("config", "out") if getattr(args, k, None)), [])


def cmd_tick(args):
    w = make(args)
    w.tick()
    refresh_board(w)
    return cmd_status(args)


def cmd_providers(args):
    w = make(args)
    if not w.registry:
        raise SystemExit("No agent registry configured")
    for aid in w.registry.ids():
        print("%s: %s" % (aid, "ON" if w.registry.enabled(aid) else "OFF"))


def cmd_provider(args):
    w = make(args)
    if not w.registry:
        raise SystemExit("No agent registry configured")
    try:
        w.registry.set_enabled(args.agent, args.switch == "on")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    cmd_providers(args)


def cmd_tokens(args):
    from limitwatch import token_budget as TB
    w = make(args)
    if not w.registry:
        raise SystemExit("No agent registry configured")
    s = TB.settings((w.registry.cfg.get("completion") or {}).get("task_tokens"))
    rows = TB.read_rows(Path(w.repo_root) / ".local" / "ai_watch" / "token_usage.jsonl")
    print("\n".join(TB.table(rows, s, w.state.get("token_budget") or {}, w.state.get("auto_jobs") or {}, args.task)))


def cmd_status(args):
    from limitwatch.activity import format_status_line

    w = make(args)
    pid = watcher_pid(w)
    print("AI Watch: %s" % ("ON (pid %d)" % pid if pid else "OFF"))
    if w.registry:
        for aid in w.registry.ids():
            print("provider %s: %s" % (aid, "ON" if w.registry.enabled(aid) else "OFF"))
    for p, until in w.state["limited"].items():
        t = dt.datetime.fromisoformat(until)
        if t > w.now():
            print("limited: %s until %s" % (p, t.astimezone().strftime("%Y-%m-%d %H:%M")))
    for aid, info in sorted(w.state.get("availability", {}).items()):
        until = info.get("unavailable_until")
        if until and not args.all:
            t = dt.datetime.fromisoformat(until)
            until = t.astimezone().strftime("%Y-%m-%d %H:%M") if t > w.now() else "- (reset passed, not checked yet)"
        print("agent %-8s %-11s until=%s" % (aid, info.get("status", "?"), until or "-"))
    for name, rec in sorted(w.state.get("reassigned", {}).items()):
        print("reassigned %-24s %s -> %s" % (name, rec.get("original_agent"), rec.get("current_agent")))
    for name, job in sorted(w.state.get("auto_jobs", {}).items()):
        print(format_status_line(name, job, now=w.now()))
    for j in w.state["jobs"]:
        if j["status"] in ("pending", "running") or args.all:
            print("job %s %-7s %-6s %-8s due %s %s" % (j["id"], j["kind"], j["provider"], j["status"],
                                                   j["due_local"], j.get("log", "")))
    old = 0
    for g in w.state["goals"].values():
        if g.get("finished") and not args.all:
            old += 1
            continue
        print("goal %s %s from %s -> %s rounds %d %s" % (g["id"], g["repo"], g["from"], g.get("worker"),
                                                       g["rounds"], g.get("finished", "open")))
    if old:
        print("%d finished goal(s) hidden (status --all shows them)" % old)
    for e in w.state["events"][-args.events:]:
        print("  " + e)
    return 0


def cmd_parse(args):
    w = make(args)
    at = dt.datetime.fromisoformat(args.at) if args.at else dt.datetime.now().astimezone()
    reset = w.clock.parse(args.text, at)
    far = dt.timedelta(hours=w.cfg["handoff_if_reset_over_hours"])
    long = w.matcher.is_long(args.provider, args.text) or bool(reset and reset - at > far)
    print(json.dumps({"limit": w.matcher.is_limit(args.provider, args.text),
                      "reset": reset and reset.isoformat(), "long": long,
                      "action": "handoff" if long else
                      ("none (resumes itself)" if w.providers[args.provider].get("auto_resume")
                       else "resume at %s" % (reset + dt.timedelta(seconds=w.cfg["resume_delay_seconds"])
                                              ).isoformat() if reset else "retry later")}, indent=1))
    return 0


def console_python():
    """The python and the flags of a background watcher: a console python with a HIDDEN console (CREATE_NO_WINDOW),
    never pythonw or DETACHED: with no console, every git / gh / agy it runs opens its own window on the screen."""
    py = Path(sys.executable)
    if py.name.lower() == "pythonw.exe":
        py = py.with_name("python.exe")
    return str(py), 0x00000200 | 0x08000000 if os.name == "nt" else 0       # new process group, hidden console


def launch_spec(args, root=None):
    """How the background watcher starts."""
    py, flags = console_python()
    script = main_file(Path("tools") / "ai_watch.py", root=root, fallback=Path(__file__))
    return [str(py), str(script)] + _common(args) + ["run"], flags


def _pythonw():
    pw = Path(sys.executable).with_name("pythonw.exe")
    return str(pw if pw.exists() else sys.executable)


def roots(layout=LAYOUT):
    """Where the watcher may live, best first: the renamed repo, the old name,
    then this copy. The logon entry tries them in order at every start, so the
    code -> mice_system rename, the merge to main and a cleaned .staging need no
    second install (coordinator 2026-10-29)."""
    rename = layout.data.get("pc", {}).get("rename", {})
    parent = layout.real.parent
    bases = [parent / rename[k] for k in ("to", "from") if rename.get(k)] + [layout.real]
    try:  # the copy install ran from, also where it sits after the rename
        rel = Path(layout.work).relative_to(layout.real)
    except ValueError:
        rel = None
    found = bases + ([b / rel for b in bases] if rel and rel.parts else []) + [layout.work]
    return [str(p) for p in dict.fromkeys(found)]


LAUNCHER = '''import os, subprocess, sys
# Written by tools/ai_watch.py install. Runs the first watcher found with the
# shortcut's words (start / stop), so the rename and the merge need no reinstall.
roots = %r
scripts = [(root, os.path.join(root, "tools", "ai_watch.py")) for root in roots]
for root, script in scripts:
    if os.path.isfile(script):
        with open(script, encoding="utf-8") as f:
            supports_switches = "def cmd_provider(" in f.read()
        if supports_switches:
            sys.exit(subprocess.call([sys.executable, script] + sys.argv[1:], cwd=root))
for root, script in scripts:
    if os.path.isfile(script):
        sys.exit(subprocess.call([sys.executable, script] + sys.argv[1:], cwd=root))
'''
LAUNCH_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / TASK / "launch.py"


def desktop(cfg):
    """The real desktop (OneDrive moves it), unless config names one."""
    if control(cfg).get("desktop_dir"):
        return Path(os.path.expandvars(os.path.expanduser(control(cfg)["desktop_dir"])))
    if os.name == "nt":
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0:
            return Path(buf.value)
    return Path.home() / "Desktop"


def make_shortcut(folder, name, action):
    """A .lnk through PowerShell; where that is refused, a .vbs that runs hidden."""
    py, args = _pythonw(), '"%s" %s --popup' % (LAUNCH_FILE, action)
    lnk = folder / (name + ".lnk")
    q = lambda v: "'" + str(v).replace("'", "''") + "'"
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut(%s);$s.TargetPath=%s;$s.Arguments=%s;"
          "$s.WorkingDirectory=%s;$s.Description=%s;$s.Save()") % (q(lnk), q(py), q(args), q(LAUNCH_FILE.parent), q(name))
    try:
        ok = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                            capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 0 and lnk.exists()
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    if ok:
        return lnk
    vbs = folder / (name + ".vbs")
    vbs.write_text('CreateObject("WScript.Shell").Run "%s", 0, False\r\n'
                   % ('"%s" %s' % (py, args)).replace('"', '""'), encoding="utf-8")
    return vbs


def remove_logon():
    """The first version (PR #105) started at logon; take that away."""
    try:
        subprocess.run(["schtasks", "/Delete", "/TN", TASK, "/F"], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:  # no Task Scheduler (not Windows)
        pass
    STARTUP.unlink(missing_ok=True)


def cmd_install(args):
    cfg = load_cfg(args.config)
    remove_logon()
    LAUNCH_FILE.parent.mkdir(parents=True, exist_ok=True)
    LAUNCH_FILE.write_text(LAUNCHER % roots(), encoding="utf-8")
    folder = desktop(cfg)
    folder.mkdir(parents=True, exist_ok=True)
    for sc in control(cfg).get("shortcuts", []):
        print("shortcut: %s" % make_shortcut(folder, sc["name"], sc["action"]))
    print("no logon start: double-click a shortcut to turn AI Watch ON or OFF")
    print("tries, in order: " + " | ".join(roots()))
    return 0


def cmd_uninstall(args):
    cfg = load_cfg(args.config)
    args.popup = False
    cmd_stop(args)
    remove_logon()
    folder = desktop(cfg)
    for sc in control(cfg).get("shortcuts", []):
        for ext in (".lnk", ".vbs"):
            (folder / (sc["name"] + ext)).unlink(missing_ok=True)
    LAUNCH_FILE.unlink(missing_ok=True)
    print("removed the desktop shortcuts and the launcher")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config")
    ap.add_argument("--out")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "tick", "install", "uninstall", "start", "stop"):
        cp = sub.add_parser(name)
        cp.add_argument("--popup", action="store_true", help="show a box (desktop shortcut)")
        if name == "start":
            cp.add_argument("--if-work", action="store_true", help="start only when a lease, queued task or job exists")
    sub.add_parser("providers")
    provider = sub.add_parser("provider")
    provider.add_argument("agent")
    provider.add_argument("switch", choices=("on", "off"))
    tk = sub.add_parser("tokens", help="what every task used, its limit, and how far it is")
    tk.add_argument("task", nargs="?")
    st = sub.add_parser("status")
    st.add_argument("--all", action="store_true")
    st.add_argument("--events", type=int, default=15)
    pa = sub.add_parser("parse")
    pa.add_argument("text")
    pa.add_argument("--provider", default="codex")
    pa.add_argument("--at")
    args = ap.parse_args(argv)
    if args.cmd == "tick":
        args.all, args.events = False, 15
    return globals()["cmd_" + args.cmd](args) or 0


if __name__ == "__main__":
    sys.exit(main())
