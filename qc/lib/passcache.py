"""Remember which checks passed on exactly these files, so an identical rerun is not repeated.

The key covers HEAD, origin/main and the bytes of every tracked and untracked (not ignored)
file. Only green runs are stored, per check, and a pass expires after MAX_AGE_S seconds.
Anything unsure (no .git here, git error, unreadable store) means "run the checks".
"""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

MAX_AGE_S = 6 * 3600
# never part of the key or of the full-run receipt: the running system writes them
VOLATILE = frozenset((
    ".qc-receipt.json", "last_timing.json", "last_progress.json", "promt.md", "PLAN.html",
    "settings_shared.json", "hub_auth.json", "hub_password.txt", "faces_login.json",
    "faces_keep.json", "BRIDGE.md", "HANDOVER.md", "plan_state.js", "system_integral.html",
    "system_integral_state.js", "PATCHES.md",
))
# flags that ask for a real run
ALWAYS_RUN = ("--again", "--rebuild-firmware", "--shard", "--windows-only", "--pc-only",
              "-v", "--verbose")
ALWAYS_RUN_ENV = ("CI", "MICE_QC_ONLY", "MICE_QC_REBUILD")


def eligible(argv, env=None):
    """May this command line reuse an earlier pass?"""
    env = os.environ if env is None else env
    if any(a == f or a.startswith(f + "=") for a in argv for f in ALWAYS_RUN):
        return False
    return not any(env.get(name) for name in ALWAYS_RUN_ENV)


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, check=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout


def key(root):
    """The hash of what the checks can see, or None when it cannot be known."""
    root = Path(root)
    if not (root / ".git").exists():       # a plain copy: git would answer for a parent repo
        return None
    h = hashlib.sha256()
    try:
        h.update(_git(root, "rev-parse", "HEAD"))
        try:
            h.update(_git(root, "rev-parse", "origin/main"))
        except subprocess.CalledProcessError:
            h.update(b"no origin/main")
        for kind in (("-c",), ("-o", "--exclude-standard")):   # apart: staging a file changes the key
            h.update(b"\0list " + kind[0].encode())
            for raw in sorted(set(_git(root, "ls-files", "-z", *kind).split(b"\0"))):
                rel = raw.decode("utf-8", "surrogateescape")
                if not rel or rel.rsplit("/", 1)[-1] in VOLATILE:
                    continue
                try:
                    data = (root / rel).read_bytes().replace(b"\r\n", b"\n")
                except (FileNotFoundError, IsADirectoryError):
                    data = b"\0gone"
                h.update(b"\0%s\0%d\0" % (raw, len(data)))
                h.update(data)
    except (OSError, subprocess.CalledProcessError):
        return None
    return h.hexdigest()


def _store(root):
    return Path(root) / ".local" / "qc_pass.json"


def _load(root, k):
    try:
        got = json.loads(_store(root).read_text(encoding="utf-8"))
        return dict(got["checks"]) if got["key"] == k else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def covered(root, k, stems, now=None):
    """(passed count, oldest pass time) when every one of `stems` is still good, else None."""
    if not k or not stems:
        return None
    now = time.time() if now is None else now
    have = _load(root, k)
    total, oldest = 0, now
    for stem in stems:
        got = have.get(stem)
        if not got or not 0 <= now - got["at"] < MAX_AGE_S:
            return None
        total, oldest = total + got["passed"], min(oldest, got["at"])
    return total, oldest


def record(root, start_key, passed, now=None):
    """After a GREEN run: {stem: passed count}. Nothing is stored if the files moved meanwhile."""
    if not start_key or not passed or key(root) != start_key:
        return False
    now = time.time() if now is None else now
    checks = _load(root, start_key)
    checks.update({stem: {"at": now, "passed": n} for stem, n in passed.items()})
    try:
        path = _store(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"key": start_key, "checks": checks}), encoding="utf-8")
    except OSError:
        return False                # a cache is never required
    return True
