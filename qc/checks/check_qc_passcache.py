"""An identical QC rerun is skipped; anything that changed is run again (qc/lib/passcache.py)."""
import subprocess
import tempfile
from pathlib import Path

import passcache

AREA = "tools"
TITLE = "an identical QC rerun is skipped, anything changed runs again"


def _git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.email=qc@local", "-c", "user.name=qc",
                    "-c", "core.autocrlf=false"] + list(args), capture_output=True, check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def run(t):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        _git(root, "init", "-q")
        (root / ".gitignore").write_bytes(b".local/\nsub/\n")
        (root / "a.py").write_bytes(b"x = 1\n")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "one")

        def passed_now():
            k = passcache.key(root)
            passcache.record(root, k, {"check_a": 3, "check_b": 2}, now=1000.0)
            return k

        def skips(stems=("check_a", "check_b"), now=1001.0):
            return passcache.covered(root, passcache.key(root), list(stems), now=now)

        passed_now()
        t.ok(skips() == (5, 1000.0), "the same files and checks are not run again", repr(skips()))
        (root / "a.py").write_bytes(b"x = 1\r\n")
        t.ok(skips() is not None, "a change of line ends only is not a change")
        (root / "promt.md").write_bytes(b"a prompt\n")
        t.ok(skips() is not None, "a file the running system writes is not a change")
        t.ok(skips(stems=("check_a", "check_new")) is None, "a check that never passed is run")
        t.ok(skips(stems=()) is None, "an empty selection is never a pass")
        t.ok(skips(now=1000.0 + passcache.MAX_AGE_S) is None, "an old pass expires")

        (root / "a.py").write_bytes(b"x = 2\n")
        t.ok(skips() is None, "an edit is run")
        passed_now()
        new = root / "ใหม่.py"
        new.write_bytes(b"y = 1\n")
        t.ok(skips() is None, "a new untracked file (Thai name) is run")
        passed_now()
        new.write_bytes(b"y = 2\n")
        t.ok(skips() is None, "an edit of an untracked file is run")
        passed_now()
        _git(root, "add", "-A")
        t.ok(skips() is None, "staging a new file changes what checks see")
        passed_now()
        _git(root, "commit", "-qm", "two")
        t.ok(skips() is None, "a commit is run")
        passed_now()
        _git(root, "update-ref", "refs/remotes/origin/main", "HEAD~1")
        t.ok(skips() is None, "origin/main moving is run")
        passed_now()
        (root / "a.py").unlink()
        t.ok(passcache.key(root) is not None and skips() is None, "a deleted tracked file is run")

        start = passed_now()
        (root / "a.py").write_bytes(b"x = 3\n")
        t.ok(not passcache.record(root, start, {"check_a": 1}), "files changed during the run: nothing stored")
        (root / "a.py").unlink()
        t.ok(skips() is None and passcache.covered(root, start, ["check_a"], now=1001.0) is not None,
             "a run that stores nothing keeps the earlier passes")

        sub = root / "sub"
        sub.mkdir()
        (sub / "b.py").write_bytes(b"z = 1\n")
        t.ok(passcache.key(sub) is None, "a plain copy inside another repo never skips")

    t.ok(passcache.eligible(["--changed", "--quiet"], env={}), "a normal --changed run may skip")
    for argv, env in ((["--again"], {}), (["-v"], {}), (["--verbose"], {}), (["--shard=1/8"], {}),
                      (["--rebuild-firmware"], {}), ([], {"CI": "1"}), ([], {"MICE_QC_REBUILD": "1"}),
                      ([], {"MICE_QC_ONLY": "a.py"})):
        t.ok(not passcache.eligible(argv, env=env), "asks for a real run: %s %s" % (argv, env))
