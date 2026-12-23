"""Test tools/drive_root_guard.py task-start detection and isolated managed temporary directories."""
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "managed AI scratch remains in the worktree and new root entries are reported"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    from drive_root_guard import BASELINE, SCRATCH, capture, managed_env, unexpected

    with tempfile.TemporaryDirectory(prefix="mice_drive_guard_") as temp:
        sandbox = Path(temp)
        work = sandbox / "work"
        work.mkdir()
        (work / ".git").mkdir()
        drive = sandbox / "drive"
        drive.mkdir()
        old = drive / "old.txt"
        old.write_text("untouched", encoding="utf-8")
        missing = sandbox / "absent"
        baseline = capture(work, [drive, missing])
        t.eq(baseline, work / BASELINE, "baseline lives in the worktree")
        t.eq(unexpected(work), [], "pre-existing entries do not fail")
        new = drive / "new.txt"
        new.write_text("keep", encoding="utf-8")
        capture(work, [drive, missing])
        t.eq(unexpected(work), [str(new)], "resume retains original baseline and detects addition")
        missing.mkdir()
        (missing / "external.txt").touch()
        t.eq(unexpected(work), [str(new)], "a drive missing at startup is not blamed")
        t.eq(old.read_text(encoding="utf-8"), "untouched", "existing file is preserved")
        t.eq(new.read_text(encoding="utf-8"), "keep", "new file is reported, not deleted")
        env = {"TEMP": "external", "KEEP": "yes"}
        routed = managed_env(work, env)
        t.eq([routed[k] for k in ("TEMP", "TMP", "TMPDIR")], [str(work / SCRATCH)] * 3, "managed temp paths are under .local")
        t.ok((work / SCRATCH).is_dir(), "scratch directory exists")
        t.eq(env, {"TEMP": "external", "KEEP": "yes"}, "the caller environment is unchanged")
        t.eq(routed["KEEP"], "yes", "unrelated environment is retained")
        # The drive root, not the temp folder: AI Watch puts a worker's TEMP inside its worktree.
        t.eq(managed_env(Path(F.CODE.anchor), env), env, "unmanaged directory is untouched")

    baseline = F.CODE / BASELINE
    if baseline.is_file():
        try:
            additions = unexpected(F.CODE)
        except (OSError, ValueError) as error:
            t.ok(False, "drive-root baseline is readable", str(error))
        else:
            t.ok(not additions, "no unexpected drive-root additions since task capture",
                 "New entries (ownership unknown; no files were deleted): " + ", ".join(additions))
