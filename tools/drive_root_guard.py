"""Capture a managed worktree's drive-root baseline and route temporary files locally."""
import json
import os
from pathlib import Path

BASELINE = Path(".local/drive-root-baseline.json")
SCRATCH = Path(".local/ai-scratch")


def windows_roots():
    return [Path("C:/"), Path("E:/")] if os.name == "nt" else []


def worktree(cwd):
    if not cwd:
        return None
    path = Path(cwd).resolve()
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def inventory(roots):
    """Inspect names of immediate root entries; unavailable drives stay distinct from empty ones."""
    result = {}
    for root in roots:
        root = Path(root)
        try:
            result[str(root)] = sorted(p.name for p in root.iterdir())
        except OSError:
            result[str(root)] = None
    return result


def capture(cwd, roots=None):
    """Save a baseline once; later claims/resumes must not hide new files."""
    root = worktree(cwd)
    if root is None:
        return None
    path = root / BASELINE
    roots = windows_roots() if roots is None else roots
    if not roots:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        data = json.dumps(inventory(roots), ensure_ascii=False, indent=2)
        try:
            with path.open("x", encoding="utf-8") as handle:
                handle.write(data + "\n")
        except FileExistsError:
            pass
    return path


def unexpected(cwd):
    """Return newly present entries; a drive missing at either observation is not compared."""
    root = worktree(cwd)
    if root is None or not (root / BASELINE).is_file():
        return []
    baseline = json.loads((root / BASELINE).read_text(encoding="utf-8"))
    current = inventory(baseline)
    return sorted(str(Path(drive) / name)
                  for drive, previous in baseline.items()
                  if previous is not None and current[drive] is not None
                  for name in set(current[drive]) - set(previous))


def managed_env(cwd, env=None):
    """Return child process environment with temporary paths scoped to its worktree."""
    child = dict(os.environ if env is None else env)
    root = worktree(cwd)
    if root is None:
        return child
    capture(root)
    scratch = root / SCRATCH
    scratch.mkdir(parents=True, exist_ok=True)
    child.update({key: str(scratch) for key in ("TEMP", "TMP", "TMPDIR")})
    return child
