"""Run this app by itself: `python run_alone.py` (or `--update-core` to move the pinned runtime).

The runtime (hub program, shared web files) is the core repo at the commit in mice-core.lock.json.
It is fetched once into .core/ (sparse, only the folders listed there), this app's files are laid
over the stock copy, and the same program the hub is runs with `--alone <id>`: one code base, so a
fix is made once. Under the full hub the hub clones THIS repo instead and serves it from there.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE / "mice-core.lock.json"
CORE = HERE / ".core"
SKIP = {".git", ".core", "__pycache__", "qc", "docs", "node_modules"}


def run(*cmd, cwd=None):
    subprocess.run(cmd, cwd=cwd, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def fetch_core(lock):
    """Sparse, shallow clone of the core at the pinned commit (once)."""
    if (CORE / ".git").exists():
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=CORE, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        if head == lock["ref"]:
            return
        shutil.rmtree(CORE, ignore_errors=True)
    run("git", "clone", "--filter=blob:none", "--no-checkout", "https://github.com/%s.git" % lock["repo"], str(CORE))
    run("git", "sparse-checkout", "set", *lock["paths"], cwd=CORE)
    run("git", "checkout", lock["ref"], cwd=CORE)


def lay_app(app_id):
    """Put this folder over the core's stock apps/<id> so the pinned runtime serves THIS code."""
    dest = CORE / "apps" / app_id
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(HERE, dest, ignore=lambda d, names: [n for n in names if n in SKIP or n.endswith(".lock.json")])


    if not (dest / "app.json").exists():       # the stock registry reads app.json; mice-app.json is the same fields
        shutil.copyfile(dest / "mice-app.json", dest / "app.json")


def main(argv):
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    if "--update-core" in argv:
        out = subprocess.run(["git", "ls-remote", "https://github.com/%s.git" % lock["repo"], "refs/heads/main"],
                             capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split()
        lock["ref"] = out[0]
        LOCK.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        print("core pinned to", lock["ref"])
        return 0
    app_id = json.loads((HERE / "mice-app.json").read_text(encoding="utf-8"))["id"]
    fetch_core(lock)
    lay_app(app_id)
    return subprocess.call([sys.executable, str(CORE / "main_python" / "main.py"), "--alone", app_id] + argv,
                           cwd=CORE / "main_python", env=dict(os.environ, MICE_APP_FOLDER=str(HERE)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
