#!/usr/bin/env python3
"""Run the FULL test of this PC with one command: quality checks, every app on every chip, the face pack, a few event videos.

    python tools/full_test.py                          asks nothing but the face zip (a file window), if a person is there
    python tools/full_test.py --zip D:\\mice_nuc_all.zip      the secret face pack by path (or env MICE_FACETEST_ZIP)
    python tools/full_test.py --zip PACK --sha256 1f97b994    also check the zip is the one you meant
    python tools/full_test.py --qc changed|none  --no-videos  --label mypc  --no-ask  --no-wait

Without the face zip everything else still runs and the summary says plainly what was left out.
One command on a new PC (installs MICE first when needed): irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/test.ps1 | iex
Results: <MICE>/.local/full_test/<label>-<date>/ (SUMMARY.md, experiments/report.md with charts). Never committed: it holds
speed numbers only, the face pictures stay in the pack folder. Design: docs/FULL_TEST.md."""
import argparse
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE / "tools"))
sys.path.insert(0, str(CODE / "main_python"))
import registry                                                       # noqa: E402
from fulltest.guard import BusyGuard                                  # noqa: E402
from fulltest.pack import FacePack                                    # noqa: E402
from fulltest.runner import FullTest                                  # noqa: E402
from fulltest.videos import DriveVideos                               # noqa: E402


def parse(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zip", default="", help="the face test pack (zip); also env MICE_FACETEST_ZIP")
    ap.add_argument("--sha256", default="", help="start (or all) of the zip's sha256: refuse the zip when it differs")
    ap.add_argument("--qc", choices=("full", "changed", "none"), default="full")
    ap.add_argument("--no-videos", action="store_true", help="do not download the event videos")
    ap.add_argument("--label", default="", help="name of this PC in the results (default: its computer name)")
    ap.add_argument("--no-ask", action="store_true", help="never open a window to choose the zip")
    ap.add_argument("--no-wait", action="store_true", help="do not wait for the graphics chip to calm down")
    return ap.parse_args(argv)


def mice_python(root):
    """The python of the MICE install (it has onnxruntime, openvino, faster-whisper ...); this one when there is none."""
    for rel in (".local/venv/Scripts/python.exe", ".local/venv/bin/python"):
        if (Path(root) / rel).is_file():
            return str(Path(root) / rel)
    return sys.executable


def shell(cmd, log, env=None, cwd=None, timeout=None):
    """Run a command, everything it prints goes to `log`; the exit code (or -1 when it could not start or ran out of time)."""
    with open(log, "a", encoding="utf-8") as f:
        try:
            return subprocess.run([str(c) for c in cmd], stdout=f, stderr=f, cwd=cwd, timeout=timeout,
                                  env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **(env or {})), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
        except (OSError, subprocess.SubprocessError) as exc:
            f.write("%s\n" % exc)
            return -1


def build(argv=None):
    a = parse(argv)
    a.zip = a.zip or os.environ.get("MICE_FACETEST_ZIP", "")
    cfg = registry.load(CODE / "config" / "full_test.json")
    a.label = re.sub(r"[^a-z0-9_-]+", "-", (a.label or platform.node() or "pc").lower()).strip("-") or "pc"
    a.can_ask = not a.no_ask and sys.stdin is not None and sys.stdin.isatty()
    out = CODE / ".local" / "full_test" / ("%s-%s" % (a.label, time.strftime("%Y%m%d-%H%M")))
    from installer.system import Hardware
    hw = Hardware()

    def probe():
        info = hw.probe()
        info["nvidiaVramGB"] = hw.vram_nvidia() if any(g["vendor"] == "nvidia" for g in info["gpus"]) else 0.0
        return info
    b = cfg["bench"]
    guard = BusyGuard(b["gpuBusyPercent"], 0 if a.no_wait else b["gpuWaitSeconds"])
    return FullTest(CODE, out, cfg, a, lambda t: print(t, flush=True), shell, guard, FacePack(cfg["pack"]["known"]),
                    DriveVideos(cfg["videos"]), probe, mice_python(CODE))


def main(argv=None):
    test = build(argv)
    print("MICE full test: results in %s" % test.out, flush=True)
    code = test.go()
    print("\nSummary: %s" % (test.out / "SUMMARY.md"), flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
