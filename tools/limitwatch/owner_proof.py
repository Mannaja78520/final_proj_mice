"""Which process holds a task, and proof that it stopped (user 2026-12-23).

A lease or a quota says nothing about the process that did the work. Each claim, renew and
launch on this PC therefore writes .local/ai_watch/owners/<task>.json with the AI processes
that hold the task. `stopped` is True only when every one of them is gone. Anything unclear
(no record, another PC, a newer lease, no psutil, a child still running) means "not proven".
"""
import json
import os
import socket
from pathlib import Path

DEFAULT_NAMES = ("claude", "codex", "agy", "antigravity")
SAME_START = 1.0            # seconds; Windows reuses pids, so the start time must match too
KEEPS_PARENT = os.name == "nt"   # Linux gives an orphan a new parent, so its tree must have been seen before


def _psutil():
    try:
        import psutil
        return psutil
    except ImportError:
        return None


def machine():
    return socket.gethostname().lower()


def process_names(root):
    """Program names of the AI apps, from config/ai_agents.json ("process_names" per agent)."""
    names = set(DEFAULT_NAMES)
    try:
        cfg = json.loads((Path(root) / "config" / "ai_agents.json").read_text(encoding="utf-8"))
        for spec in cfg.get("agents", {}).values():
            names.update(n.lower() for n in spec.get("process_names", ()))
    except (OSError, ValueError, AttributeError):
        pass
    return names


def record_path(root, task):
    return Path(root) / ".local" / "ai_watch" / "owners" / (task + ".json")


def read(root, task):
    try:
        rec = json.loads(record_path(root, task).read_text(encoding="utf-8"))
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def _write(root, task, rec):
    path = record_path(root, task)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("%s.%d.tmp" % (path.name, os.getpid()))
    tmp.write_text(json.dumps(rec), encoding="utf-8")
    os.replace(tmp, path)


def clear(root, task):
    record_path(root, task).unlink(missing_ok=True)
    _kids_path(root, task).unlink(missing_ok=True)


def _kids_path(root, task):
    return record_path(root, task).with_suffix(".kids")


def _kids(root, task, procs):
    """Descendants seen while the recorded processes still ran: [[pid, born], ...]; None when never looked at."""
    try:
        seen = json.loads(_kids_path(root, task).read_text(encoding="utf-8"))
        return list(seen["kids"]) if seen["of"] == [list(p) for p in procs] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _note_kids(ps, root, task, procs):
    """Remember the whole tree now: Windows keeps no link to a grandchild once its parent is gone."""
    kids = []
    for pid, born in procs:
        try:
            if _state(ps, pid, born) == "alive":
                kids += [[k.pid, k.create_time()] for k in ps.Process(int(pid)).children(recursive=True)]
        except (ps.Error, OSError):
            continue
    old = _kids(root, task, procs)
    known = {k[0] for k in kids}
    kids += [k for k in old or () if k[0] not in known and _state(ps, *k) != "gone"]
    if old is None or sorted(kids) != sorted(old):
        path = _kids_path(root, task)
        tmp = path.with_name("%s.%d.tmp" % (path.name, os.getpid()))
        tmp.write_text(json.dumps({"of": [list(p) for p in procs], "kids": kids}), encoding="utf-8")
        os.replace(tmp, path)


def _state(ps, pid, born):
    """'alive', 'gone' or 'unsure' for one recorded process."""
    try:
        started = ps.Process(int(pid)).create_time()
    except ps.NoSuchProcess:
        return "gone"
    except (ps.Error, OSError, TypeError, ValueError):
        return "unsure"
    if not born:
        return "unsure"
    return "alive" if abs(started - float(born)) <= SAME_START else "gone"


def holder(root, recorded=(), pid=None):
    """[pid, born] of the AI process this command runs under, or None when there is none."""
    ps = _psutil()
    if not ps:
        return None
    names, known = process_names(root), {(int(p), round(float(b))) for p, b in recorded if p and b}
    try:
        chain = ps.Process(pid or os.getpid()).parents()
    except (ps.Error, OSError):
        return None
    for proc in chain:
        try:
            born = proc.create_time()
            if (proc.pid, round(born)) in known or os.path.splitext(proc.name().lower())[0] in names:
                return [proc.pid, born]
        except (ps.Error, OSError):
            continue
    return None


def me():
    """[pid, born] of this process."""
    ps = _psutil()
    return [os.getpid(), ps.Process().create_time()] if ps else None


def running(root, task):
    """True when a recorded holder on this PC is alive and is not an ancestor of this command.

    Leftover children do not count here: a server the AI started may run for days, and the end of
    the lease must free the task. `stopped` does count them, because it frees a task early.
    """
    ps, rec = _psutil(), read(root, task)
    if not ps or not rec or rec.get("machine") != machine():
        return False
    try:
        mine = {p.pid for p in ps.Process().parents()} | {os.getpid()}
        return any(int(pid) not in mine and _state(ps, pid, born) == "alive" for pid, born in rec.get("procs", []))
    except (ps.Error, OSError, TypeError, ValueError):
        return True              # unclear: assume it runs


def save(root, task, owner, lease_until, procs):
    """Record the processes behind this lease. Earlier ones of the same owner stay until they are gone."""
    ps = _psutil()
    old = read(root, task) or {}
    keep = []
    if ps and old.get("owner") == owner and old.get("machine") == machine():
        keep = [p for p in old.get("procs", []) if _state(ps, *p) != "gone" or _orphans(ps, [p])]
    procs = [list(p) for p in procs if p and p[0] and p[1]]
    known = {int(p[0]) for p in procs}
    if not procs and not keep:            # an unknown holder can never be proven stopped
        clear(root, task)
        return None
    rec = {"task": task, "owner": owner, "lease_until": lease_until, "machine": machine(),
           "procs": [p for p in keep if int(p[0]) not in known] + procs}
    if not procs:
        rec["unknown"] = True             # renewed by someone we cannot see: a worker, but no proof until the next renew
    _write(root, task, rec)
    if ps:
        _note_kids(ps, root, task, rec["procs"])
    return rec


def note_lease(root, task, owner, lease_until):
    """Called by handoff.py claim / renew: the AI that runs the command holds the task."""
    old = read(root, task) or {}
    same = old.get("machine") == machine() and old.get("owner") == owner
    return save(root, task, owner, lease_until, [holder(root, old.get("procs", []) if same else ())])


def _orphans(ps, procs):
    """True when a child of a recorded process may still run (Windows keeps the dead parent's pid)."""
    born, reused = {int(p): float(b or 0) for p, b in procs}, {}
    for pid in born:
        try:
            started = ps.Process(pid).create_time()
            if started > born[pid] + SAME_START:
                reused[pid] = started          # later children belong to the unrelated new process
        except (ps.Error, OSError):
            pass
    for proc in ps.process_iter(["ppid", "create_time"]):
        parent, started = proc.info.get("ppid"), proc.info.get("create_time")
        if parent not in born or proc.pid in born:
            continue
        if started is None:
            return True                        # unreadable is not gone
        if born[parent] - SAME_START <= started < reused.get(parent, float("inf")):
            return True
    return False


def stopped(root, task, owner, lease_until):
    """(True, why) only when every process behind this exact lease is gone on this PC."""
    ps, rec = _psutil(), read(root, task)
    if not ps:
        return False, "psutil is missing"
    if not rec or not rec.get("procs"):
        return False, "no process record"
    if rec.get("machine") != machine():
        return False, "held on another PC"
    if rec.get("owner") != owner or rec.get("lease_until") != lease_until:
        return False, "the lease changed after the record"
    if rec.get("unknown"):
        return False, "an unknown process also held it"
    try:
        states = [_state(ps, pid, born) for pid, born in rec["procs"]]
        if any(s != "gone" for s in states):
            _note_kids(ps, root, task, rec["procs"])
            return False, "its process still runs"
        kids = _kids(root, task, rec["procs"])
        if kids is None and not KEEPS_PARENT:
            return False, "nobody saw its child processes"
        if _orphans(ps, rec["procs"]) or any(_state(ps, *k) != "gone" for k in kids or ()):
            return False, "a child process still runs"
    except Exception as e:                                   # noqa: BLE001 - unclear is never proof
        return False, "unclear: %s" % e
    return True, "its process ended"
