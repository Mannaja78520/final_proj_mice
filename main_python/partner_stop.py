"""The Stop button: end the apps this hub did not start itself, or that cut loose from it.

children.py ends what THIS hub run started. That is not everything the person
sees (user 2026-12-10, NUC: Stop left Photobooth running): the installer or
their own shortcut may have started an app, an earlier hub may have, or their
start script launched the real servers and exited. So a person's Stop also:

1. runs the app's OWN stop script (`stop` in config/partners.json), if any;
2. ends the runtime processes whose command line sits in the app's folder;
3. ends whoever listens on the app's ports, when it is that app (its folder in
   the command line, or its health address answers there).

Nothing in a partner's folder is changed. A restart of the hub does not come
here, so apps stay up through the supervisor's daily restart.
"""
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import children
import partner_launch
from supervisor import ProcessTree

# Only these are ended by "command line names the folder": an editor or a file
# window opened on the same folder is not the app.
RUNTIMES = ("python", "pythonw", "python3", "node", "uvicorn")
LOCAL = ("localhost", "127.0.0.1", "::1", "0.0.0.0")
STOP_SCRIPT_S = 45
HELPERS = "helpers"                      # our own programs under <repo>/apps


def _norm(text):
    return str(text).replace("\\", "/").lower()


def inside(cmdline, folder):
    """Does this command line name something inside the folder?"""
    f = _norm(folder).rstrip("/")
    return bool(f) and re.search(re.escape(f) + r"(?=[/\"' ]|$)", _norm(cmdline)) is not None


def ports_of(entry, urls=()):
    """The app's ports on THIS PC: where it is opened, its API, its TV page."""
    seen = [entry.get("open"), entry.get("api"), entry.get("screen")]
    seen += [p.get("check") for p in entry.get("launch") or []]
    ports = set()
    for url in list(seen) + list(urls):
        try:
            u = urlsplit(str(url or ""))
            if (u.hostname or "").lower() in LOCAL and u.port:
                ports.add(u.port)
        except ValueError:
            pass
    return ports


def _run(args, timeout=30):
    return subprocess.run(args, capture_output=True, text=True, errors="replace",
                          timeout=timeout, creationflags=children.NO_WINDOW).stdout


def processes():
    """{pid: (parent pid, program name without .exe, command line)}."""
    out = {}
    if os.name == "nt":
        raw = _run(["powershell", "-NoProfile", "-Command",
                    "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process | "
                    "Select-Object ProcessId,ParentProcessId,Name,CommandLine | ConvertTo-Json -Compress"])
        for p in json.loads(out_or(raw, "[]")):
            name = _norm(p.get("Name") or "")
            out[int(p["ProcessId"])] = (int(p.get("ParentProcessId") or 0),
                                        name[:-4] if name.endswith(".exe") else name,
                                        p.get("CommandLine") or "")
        return out
    for d in Path("/proc").iterdir() if Path("/proc").is_dir() else []:
        if d.name.isdigit():
            try:
                cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
                parent = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
                name = Path(cmd.split(" ")[0]).name.lower() if cmd.strip() else ""
                out[int(d.name)] = (parent, name, cmd)
            except (OSError, ValueError, IndexError):
                pass
    return out


def out_or(text, default):
    return text.strip() or default


def listeners():
    """{port: {pid}} of every listening TCP socket on this PC."""
    got = {}
    if os.name == "nt":
        for line in _run(["netstat", "-ano"]).splitlines():
            f = line.split()
            # A listener's far end is all zeros; the state word is translated on some Windows.
            if len(f) >= 5 and f[0] == "TCP" and f[2] in ("0.0.0.0:0", "[::]:0") and f[-1].isdigit():
                got.setdefault(int(f[1].rsplit(":", 1)[1]), set()).add(int(f[-1]))
        return got
    for line in _run(["ss", "-ltnpH"]).splitlines():
        f = line.split()
        if len(f) > 3:
            for pid in re.findall(r"pid=(\d+)", line):
                got.setdefault(int(f[3].rsplit(":", 1)[1]), set()).add(int(pid))
    return got


def _spared(procs):
    """Ourselves and everything above us (the hub, its supervisor, the console)."""
    pid, safe = os.getpid(), {0, 4}
    while pid and pid not in safe:
        safe.add(pid)
        pid = procs.get(pid, (0, "", ""))[0]
    return safe


def _api_up(entry):
    api = str(entry.get("api") or entry.get("open") or "").rstrip("/")
    return partner_launch.answers(api + (entry.get("health") or "/"), 1.0) if api else False


def stop_script(entry, ports, listening):
    """Their own stop, only when something of theirs is up (it costs seconds)."""
    cmd, folder = entry.get("stop"), Path(entry.get("folder") or "")
    if not cmd or not folder.is_dir() or not (ports & set(listening)):
        return False
    try:
        return subprocess.run(cmd, cwd=str(folder), capture_output=True, timeout=STOP_SCRIPT_S,
                              stdin=subprocess.DEVNULL, creationflags=children.NO_WINDOW).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _apps(entries, memo):
    """{id: (name, entry, ports)} of the partners installed on this PC."""
    return {pid: (e.get("name") or pid, e, ports_of(e, (memo(pid).get("urls") or {}).values()))
            for pid, e in entries.items()
            if isinstance(e, dict) and e.get("folder") and Path(e["folder"]).is_dir()}


def child_key(name, entries):
    """children.py names a partner's part "<id> <label>"; anything else is a helper of the hub."""
    pid = name.split(" ")[0]
    return pid if pid in entries else "child:" + name


def _doomed(apps, ours, procs, now, up):
    """{process id: key} of everything a Stop would end."""
    doomed = {}
    for key, (_name, e, ports) in apps.items():
        for p, (_parent, program, cmd) in procs.items():
            if program in RUNTIMES and inside(cmd, e["folder"]):
                doomed[p] = key
        main_ports = ports_of({"open": e.get("open"), "api": e.get("api")})
        for port in ports & set(now):
            for p in now[port]:
                if inside(procs.get(p, (0, "", ""))[2], e["folder"]) or (port in main_ports and up.get(key)):
                    doomed[p] = key
    for folder in ours:
        for p, (_parent, program, cmd) in procs.items():
            if program in RUNTIMES and inside(cmd, folder):
                doomed.setdefault(p, HELPERS)
    spared = _spared(procs)
    return {p: key for p, key in doomed.items() if p not in spared}


def _label(key, apps):
    if key in apps:
        return apps[key][0]
    if key == HELPERS:
        return "MICE helper programs"
    name = key[len("child:"):]
    return name[:1].upper() + name[1:]


def _sweep_off():
    return os.environ.get("MICE_STOP_SWEEP") == "0"  # a test hub must never end this PC's real apps


def running(entries, ours=(), started=(), memo=partner_launch._memo):
    """What is running now, as {key: name}. started: children.CHILDREN.names()."""
    apps, keys = _apps(entries, memo), {child_key(n, entries) for n in started}
    if not _sweep_off():
        now = listeners()
        up = {k: _api_up(e) for k, (_n, e, ports) in apps.items() if ports & set(now)}
        keys |= set(_doomed(apps, ours, processes(), now, up).values())
    return {k: _label(k, apps) for k in sorted(keys)}


def stop_all(entries, ours=(), memo=partner_launch._memo, only=None, keep=()):
    """entries: {id: partner entry}; ours: folders of our own helpers; only/keep: keys to end / to spare.
    -> sorted names of the apps something was stopped for."""
    if _sweep_off():
        return []

    def wanted(key):
        return (only is None or key in only) and key not in keep

    done = set()
    apps = _apps(entries, memo)
    before = listeners()
    up = {k: _api_up(e) for k, (_n, e, ports) in apps.items() if wanted(k) and ports & set(before)}
    for key, (_name, e, ports) in apps.items():
        if wanted(key) and stop_script(e, ports, before):
            done.add(key)
    for p, key in _doomed(apps, ours, processes(), listeners(), up).items():
        if wanted(key):
            ProcessTree.kill(p)
            done.add(key)
    return sorted(_label(k, apps) for k in done)
