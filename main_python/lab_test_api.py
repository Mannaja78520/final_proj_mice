"""Config-driven Lab Test catalog and runner for the Hub (apps/lab-test/).

Reads drop-in test lists from config/lab_tests.d/*.json so non-camera lab tests
and future camera lab tests appear automatically without editing Hub code.
Only commands declared in config/lab_tests.d/*.json may be executed.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
ALLOWED_MODES = ("ready", "dry_run", "real")


def _python_exe():
    """Return a Python interpreter path, avoiding MiceHub.exe when frozen."""
    if not getattr(sys, "frozen", False):
        return sys.executable
    return shutil.which("python") or shutil.which("python3") or shutil.which("py")


class LabTestCatalog:
    """Discover and execute allowlisted lab tests from config/lab_tests.d/*.json."""

    def __init__(self, root, timeout=180, asset_root=None, roots=None):
        self.root = Path(root)
        self.asset_root = Path(asset_root) if asset_root is not None else self.root
        seen = []
        for r in [self.root, self.asset_root, *(roots or ())]:
            p = Path(r)
            if p not in seen:
                seen.append(p)
        self.roots = seen
        self.drop_dirs = [r / "config" / "lab_tests.d" for r in self.roots]
        self.drop_dir = self.drop_dirs[0]
        self.timeout = int(timeout)

    def list_tests(self):
        tests = []
        seen_ids = set()
        for drop_dir in self.drop_dirs:
            if not drop_dir.is_dir():
                continue
            for path in sorted(drop_dir.glob("*.json")):
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                for item in data.get("tests") or []:
                    tid = str(item.get("id") or "").strip()
                    cmd = str(item.get("command") or "").strip()
                    if not tid or not cmd or tid in seen_ids:
                        continue
                    seen_ids.add(tid)
                    tests.append({
                        "id": tid,
                        "names": dict(item.get("names") or {"th": tid, "en": tid}),
                        "needs": list(item.get("needs") or []),
                        "command": cmd,
                        "source": path.name,
                    })
        return tests

    def build_argv(self, item, mode="dry_run"):
        if mode not in ALLOWED_MODES:
            raise ValueError("invalid lab test mode: %s" % mode)
        argv = shlex.split(item["command"])
        if not argv:
            raise ValueError("empty lab test command")
        if argv[0] in ("python", "python3", "py"):
            py = _python_exe()
            if not py:
                raise FileNotFoundError("python interpreter not found for lab test")
            argv[0] = py
        if mode == "dry_run" and "--dry-run" not in argv:
            argv.append("--dry-run")
        elif mode == "ready" and "--ready" not in argv:
            argv.append("--ready")
        return argv

    def _run_cwd(self, argv):
        if len(argv) > 1 and not Path(argv[1]).is_absolute():
            for r in self.roots:
                if (r / argv[1]).exists():
                    return r
        return self.root

    def run(self, test_id, mode="dry_run"):
        item = next((t for t in self.list_tests() if t["id"] == test_id), None)
        if not item:
            raise ValueError("unknown lab test: %s" % test_id)
        try:
            argv = self.build_argv(item, mode=mode)
            r = subprocess.run(
                argv, cwd=str(self._run_cwd(argv)), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=self.timeout,
                stdin=subprocess.DEVNULL, creationflags=NO_WINDOW,
            )
        except (OSError, subprocess.SubprocessError) as e:
            return {"ok": False, "id": test_id, "mode": mode, "code": -1, "output": str(e)}
        out = ((r.stdout or "") + (r.stderr or "")).strip()
        return {"ok": r.returncode == 0, "id": test_id, "mode": mode,
                "code": r.returncode, "output": out[-8000:]}
