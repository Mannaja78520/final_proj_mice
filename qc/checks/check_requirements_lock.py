"""Every PC gets the package versions we tested (requirements.lock).

User 2026-12-10: requirements.txt says ">=", so a new PC could get a newer package than the
one we tested and break only there. The lock pins each requirement; the installer applies the
pins; `lockfile.py check` tells whether a PC matches. This check holds:
  * every requirement not skipped by config/install.json is pinned in the lock;
  * pins replace loose lines and nothing else changes (extras, comments, unknown names);
  * a version that differs from the lock is reported, a matching one is not.
"""
import importlib.util
import tempfile
from pathlib import Path
from unittest import mock

import qc as F

AREA = "tooling"
TITLE = "requirements.lock pins every requirement and the installer applies it"


def run(t):
    spec = importlib.util.spec_from_file_location("lockfile", F.CODE / "tools" / "installer" / "lockfile.py")
    lf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lf)

    bad = lf.verify(F.CODE)
    t.ok(not bad, "the lock pins every requirement", "; ".join(bad[:6]))

    lock = "# c\nPyAV==18.0.1\nrequests==2.32.3  # note\nnot a pin\n"
    t.eq(sorted(lf.parse(lock)), ["pyav", "requests"], "only name==version lines count, names are normalised")
    t.eq(lf.apply(["av>=11,<19", "requests>=2.28.0", "numpy>=1.24.0", "nvidia-x==1"], lock.replace("PyAV", "av")),
         ["av==18.0.1", "requests==2.32.3", "numpy>=1.24.0", "nvidia-x==1"],
         "a pin replaces its loose line; other lines stay")
    t.eq(lf.names("a>=1  # c\n\n# x\nb_c==2\n"), ["a", "b_c"], "requirement names skip comments and blanks")

    tmp = Path(tempfile.mkdtemp(prefix="mice_lock_qc_"))
    (tmp / lf.LOCK).write_text("requests==2.32.3\nnumpy==2.0.0\n", encoding="utf-8")
    with mock.patch.object(lf, "installed", lambda py: {"requests": "2.32.3", "numpy": "2.1.0"}):
        got = lf.check("python", tmp)
    t.ok(len(got) == 1 and "numpy" in got[0] and "2.0.0" in got[0], "a package that differs is named, a match is not", str(got))
