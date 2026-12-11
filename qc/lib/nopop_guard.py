"""Arm a QC run against opening browser tabs or files, and report what tried to."""
import os
import tempfile
from pathlib import Path

NOPOP = Path(__file__).resolve().parent / "nopop"


def arm(env=os.environ):
    """Set `env` so every child stays quiet; returns the file that collects attempts."""
    fd, log = tempfile.mkstemp(prefix="mice_qc_opened_", suffix=".log")
    os.close(fd)
    env["MICE_QC_OPENED"] = log
    env["MICE_NO_BROWSER"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(NOPOP)] + [p for p in env.get("PYTHONPATH", "").split(os.pathsep)
                                                        if p and p != str(NOPOP)])
    return log


def opened(log):
    """What tried to open during the run (one line each)."""
    try:
        return [x for x in Path(log).read_text(encoding="utf-8", errors="replace").splitlines() if x]
    except OSError:
        return []
