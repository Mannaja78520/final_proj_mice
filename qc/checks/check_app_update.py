"""Use local Git repos to exercise dependency setup and rollback."""
import os
import subprocess as sp
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "Update on a friend's app brings the version and its packages, or says why not"


def git(cwd, *a):
    return sp.run(["git", "-c", "user.name=qc", "-c", "user.email=qc@x", "-c", "core.autocrlf=false", *a], cwd=cwd, check=True,
                  capture_output=True, text=True).stdout.strip()


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    sys.path.insert(0, str(F.CODE / "tools"))
    from extensions import Extensions
    with tempfile.TemporaryDirectory(prefix="mice_qc_update_") as tmp:
        scenario(t, Extensions, Path(tmp))


def scenario(t, Extensions, box):
    src, app, log = box / "src", box / "app", box / "log.txt"
    src.mkdir()
    git(src, "init", "-q", "-b", "main")
    (src / "game.js").write_text("one\n", newline="\n")
    (src / "package-lock.json").write_text("1\n", newline="\n")
    git(src, "add", ".")
    git(src, "commit", "-qm", "one")
    sp.run(["git", "clone", "-q", "-c", "core.autocrlf=false", str(src), str(app)], check=True, capture_output=True)
    py = sys.executable.replace("\\", "/")
    step = box / "step.py"
    step.write_text("import sys,pathlib\nl=pathlib.Path(sys.argv[1]); l.write_text((l.read_text() if l.exists() else '')+'x')\n"
                    "sys.exit(1 if pathlib.Path('package-lock.json').read_text().strip()=='bad' else 0)\n")
    entry = {"folder": str(app), "afterUpdate": [{"name": "packages", "when": ["package-lock.json"], "run": [py, str(step), str(log)]}]}

    extensions = Extensions(box / "extensions.json", box / "data")

    def press():
        return extensions.update("all-jao", entry)

    def theirs(name, text):
        (src / name).write_text(text, newline="\n")
        git(src, "commit", "-qam", text.strip())

    got = press()
    t.ok(got["ok"] and not got["changed"] and not log.exists(), "nothing new: nothing is installed", got)
    theirs("game.js", "two\n")
    got = press()
    t.ok(got["ok"] and got["changed"] and (app / "game.js").read_text() == "two\n" and not log.exists(),
         "a new version arrives, no package step runs for a file that needs none", got)
    theirs("package-lock.json", "2\n")
    got = press()
    t.ok(got["ok"] and got["setup"] == ["packages"] and log.exists() and log.read_text() == "x", "new packages in their list are installed", got)

    (app / "game.js").write_text("mine\n", newline="\n")
    theirs("game.js", "three\n")
    got = press()
    t.ok(not got["ok"] and "game.js" in got["error"] and (app / "game.js").read_text() == "mine\n",
         "a file changed on this PC is kept and named", got)
    git(app, "checkout", "--", "game.js")
    theirs("package-lock.json", "bad\n")
    before = git(app, "rev-parse", "HEAD")
    got = press()
    t.ok(not got["ok"] and "previous app version and dependencies were restored" in got["error"] and git(app, "rev-parse", "HEAD") == before,
         "when the new version cannot be set up the old one is back", got)

    if os.name == "nt":
        from app_update import AppUpdate
        venv = box / "Python with spaces"
        sp.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True, timeout=30)
        python = venv / "Scripts" / "python.exe"
        script = box / "Setup script.py"
        script.write_text("from pathlib import Path\nPath('setup outcome.txt').write_text('windows-path-ok')\n")
        ok, output = AppUpdate(app).step({"run": [str(python), str(script)]})
        result = app / "setup outcome.txt"
        t.ok(ok and result.exists() and result.read_text() == "windows-path-ok",
             "Windows setup runs an absolute executable whose path contains spaces", output)
