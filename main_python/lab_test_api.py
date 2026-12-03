"""Config-driven Lab Test catalog and runner for the Hub (apps/lab-test/).

Reads drop-in test lists from config/lab_tests.d/*.json so non-camera lab tests
and future camera lab tests appear automatically without editing Hub code.
Only commands declared in config/lab_tests.d/*.json may be executed.
"""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
ALLOWED_MODES = ("ready", "dry_run", "real")


class LabTestCatalog:
    """Discover and execute allowlisted lab tests from config/lab_tests.d/*.json."""

    def __init__(self, root, timeout=180):
        self.root = Path(root)
        self.drop_dir = self.root / "config" / "lab_tests.d"
        self.timeout = int(timeout)

    def list_tests(self):
        tests = []
        if not self.drop_dir.is_dir():
            return tests
        for path in sorted(self.drop_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for item in data.get("tests") or []:
                tid = str(item.get("id") or "").strip()
                cmd = str(item.get("command") or "").strip()
                if not tid or not cmd:
                    continue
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
            argv[0] = sys.executable
        if mode == "dry_run" and "--dry-run" not in argv:
            argv.append("--dry-run")
        elif mode == "ready" and "--ready" not in argv:
            argv.append("--ready")
        return argv

    def run(self, test_id, mode="dry_run"):
        item = next((t for t in self.list_tests() if t["id"] == test_id), None)
        if not item:
            raise ValueError("unknown lab test: %s" % test_id)
        argv = self.build_argv(item, mode=mode)
        try:
            r = subprocess.run(
                argv, cwd=str(self.root), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=self.timeout,
                stdin=subprocess.DEVNULL, creationflags=NO_WINDOW,
            )
        except (OSError, subprocess.SubprocessError) as e:
            return {"ok": False, "id": test_id, "mode": mode, "code": -1, "output": str(e)}
        out = ((r.stdout or "") + (r.stderr or "")).strip()
        return {"ok": r.returncode == 0, "id": test_id, "mode": mode,
                "code": r.returncode, "output": out[-8000:]}
