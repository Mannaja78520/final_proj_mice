"""Windows-specific paths: children.kill_tree on a real process + missing-pid guard, and installer dry-run."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tooling"
TITLE = "children.kill_tree kills real process trees safely without pid crashes, and installer --dry-run writes nothing"


class _DummyNoPid:
    """Fake process object without a pid attribute that stays alive."""

    def poll(self):
        return None

    def wait(self, timeout=None):
        return None


class _DummyKillableNoPid:
    """Fake process object without pid that stops when kill() or send_signal() is called."""

    def __init__(self):
        self._dead = False

    def poll(self):
        return 0 if self._dead else None

    def kill(self):
        self._dead = True

    def send_signal(self, _sig):
        self._dead = True

    def wait(self, timeout=None):
        return 0


def run(t):
    main_py = str(F.QC.parent / "main_python")
    if main_py not in sys.path:
        sys.path.insert(0, main_py)
    import children

    # 1. Real spawned subprocess killed via kill_tree (+ Windows job object when on Windows)
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        **children.session_flags(),
    )
    job = None
    try:
        job = children.job_for(proc)
        if os.name == "nt":
            t.ok(job is not None, "job_for returns a Windows job handle for a live process")
        t.ok(children.alive(proc, job), "spawned sleeper is alive before kill_tree")
        stopped = children.kill_tree(proc, grace=1.0, job=job)
        t.ok(stopped, "kill_tree returns True after stopping real process")
        t.ok(not children.alive(proc, job), "spawned sleeper is no longer alive after kill_tree")
        t.ok(proc.poll() is not None, "spawned sleeper has an exit code after kill_tree")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        if job and os.name == "nt":
            try:
                children._kernel32().CloseHandle(job)
            except OSError:
                pass

    # 2. Children.adopt + stop_all on a real subprocess
    proc2 = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        **children.session_flags(),
    )
    try:
        children.CHILDREN.adopt("qc_win_sleeper", proc2)
        stopped_names = children.CHILDREN.stop_all(grace=1.0, wanted=lambda n: n == "qc_win_sleeper")
        t.eq(stopped_names, ["qc_win_sleeper"], "CHILDREN.stop_all stops the adopted process")
        t.ok(proc2.poll() is not None, "adopted sleeper exited after stop_all")
    finally:
        if proc2.poll() is None:
            proc2.kill()
            proc2.wait(timeout=5)

    # 3. Missing-pid and None guards in kill_tree (no AttributeError)
    t.ok(children.kill_tree(None) is True, "kill_tree(None) returns True")
    t.ok(children.kill_tree(_DummyNoPid(), grace=0.1) is False,
         "kill_tree handles object without pid without raising AttributeError")
    t.ok(children.kill_tree(_DummyKillableNoPid(), grace=0.1) is True,
         "kill_tree stops a killable object without pid")

    # 4. Installer dry-run writes nothing and exits 0
    tmp_base = Path(tempfile.mkdtemp(prefix="qc_inst_dry_"))
    tmp_root = tmp_base / "mice_root"
    try:
        installer = str(F.QC.parent / "tools" / "install_MICE.py")
        res = subprocess.run(
            [sys.executable, installer, "--dry-run", "--lang", "en", "--root", str(tmp_root)],
            capture_output=True, text=True, timeout=30, check=False,
        )
        t.ok(res.returncode == 0, "install_MICE.py --dry-run exits 0", res.stderr)
        t.ok("Install plan" in res.stdout, "dry-run prints the install plan header", res.stdout[:200])
        t.ok("[1/" in res.stdout, "dry-run lists numbered steps", res.stdout[:200])
        t.ok(not tmp_root.exists(), "dry-run creates no root directory or log file")

        res_only = subprocess.run(
            [sys.executable, installer, "--dry-run", "--lang", "en", "--only", "preflight,python_env", "--root", str(tmp_root)],
            capture_output=True, text=True, timeout=30, check=False,
        )
        t.ok(res_only.returncode == 0, "install_MICE.py --dry-run --only exits 0", res_only.stderr)
        t.ok("[1/2]" in res_only.stdout and "[2/2]" in res_only.stdout,
             "dry-run --only filters to the requested steps", res_only.stdout)
        t.ok(not tmp_root.exists(), "dry-run --only creates no root directory")
    finally:
        shutil.rmtree(tmp_base, ignore_errors=True)
