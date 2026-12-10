"""Small, safe QC runs do not wait for someone else's full run.

2026-12-03: every run, even one 1-second check, waited for the machine-wide lock
(qc/lib/runlock.py) behind a full QC. One AI "solved" that with --no-lock, for browser
and port checks too. Most checks never needed the lock: they open no browser, use no
fixed port and write only in their own tree. A run made of ONLY such checks takes one of
a few light slots instead. Anything else, and any run in a tree that is already being
tested, waits as before. Limits are data: "lightLane" in qc/data/qc_speed.json.
"""
import os
import tempfile
from pathlib import Path

import runlock

SLOT_DIR = Path(tempfile.gettempdir())


def _norm(path):
    return os.path.normcase(os.path.realpath(str(path)))


def why_not(stems, sources, slow, solo, durations, rules):
    """None when this set of checks may use a light slot, else the plain reason."""
    if not rules or not rules.get("slots"):
        return "the light lane is switched off"
    if not stems:
        return "no check selected"
    never = set(rules.get("never") or [])
    tree_only = set(rules.get("soloInOwnTree") or [])
    total = 0.0
    for s in stems:
        if s in never or (s in solo and s not in tree_only):
            return "%s needs the machine to itself" % s
        if s in slow or any(m in sources.get(s, "") for m in rules.get("heavyMarks") or []):
            return "%s is a browser or slow check" % s
        secs = durations.get(s, float(rules.get("unknownSecs") or 5))
        if secs > float(rules.get("maxCheckSecs") or 10):
            return "%s takes %.0f s" % (s, secs)
        total += secs
    if total > float(rules.get("maxTotalSecs") or 90):
        return "the checks add up to %.0f s" % total
    return None


def _live(path):
    cur = runlock.holder(path)
    return cur if cur and runlock.pid_alive(cur.get("pid")) else None


def slot_paths(slots, base=None):
    return [Path(base or SLOT_DIR) / ("mice_qc_light_%d.lock" % i) for i in range(int(slots))]


def tree_busy(tree, paths):
    """The live run that is testing this same tree, or None."""
    for p in paths:
        cur = _live(p)
        if cur and cur.get("pid") != os.getpid() and _norm(cur.get("tree") or cur.get("cwd") or "") == _norm(tree):
            return cur
    return None


def take(tree, slots, base=None, main_lock=runlock.LOCK_FILE, say=None):
    """A held lock on a free light slot, or None when this tree is busy or every slot is taken."""
    paths = slot_paths(slots, base)
    if tree_busy(tree, [main_lock] + paths):
        return None
    for p in paths:
        lock = runlock.RunLock(p, say=say, tree=tree, own_env=False)
        if lock.try_once():
            # two runs of one tree may have looked at the same moment: the later slot gives way
            if tree_busy(tree, paths):
                lock.release()
                return None
            return lock
    return None
