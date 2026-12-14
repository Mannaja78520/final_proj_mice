"""Create the private GitHub repos of split apps and push their trees: run it on a PC where `gh` is signed in.

    python tools/publish_split.py [--apply] [--update] [--wave N] [app-id ...]

Default is a dry run (prints what it would do). With --apply, for each app of config/split_apps.json
(wave 1-2 unless --wave or ids are given; an app with a "todo" is skipped) it builds the tree with
tools/split_app.py in a temp folder, commits it, creates <owner>/<repo> PRIVATE if it does not exist
(the owner flips it public later) and pushes `main`. Safe to re-run: an existing repo only gets a push of
a changed tree. --update brings repos that already exist to the current template/app files (one new commit each).
Nothing is deployed to any machine; installing the repos is the installer's job.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import split_app  # noqa: E402


def sh(*cmd, cwd=None, check=True):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def exists(full):
    return sh("gh", "repo", "view", full, check=False).returncode == 0


def publish(owner, app_id, repo, apply):
    full = "%s/%s" % (owner, repo)
    if not apply:
        print("would build %s and push to %s (%s)" % (app_id, full, "exists" if exists(full) else "new, private"))
        return
    out = Path(tempfile.mkdtemp(prefix="split_")) / repo
    split_app.build(app_id, out)
    sh("git", "-c", "user.name=MICE split", "-c", "user.email=noreply@users.noreply.github.com",
       "commit", "-qm", "Split from final_proj_mice: apps/%s" % app_id, cwd=out)
    if not exists(full):
        sh("gh", "repo", "create", full, "--private", "--description", "MICE app: %s (standalone)" % app_id)
    sh("git", "remote", "add", "origin", "https://github.com/%s.git" % full, cwd=out)
    sh("git", "push", "-q", "-u", "origin", "main", cwd=out)
    print("pushed", full)


def update(owner, app_id, repo, apply):
    """Bring an existing repo up to the current template and app files (new commit on main, no history rewrite)."""
    full = "%s/%s" % (owner, repo)
    if not apply:
        print("would update", full)
        return
    box = Path(tempfile.mkdtemp(prefix="split_up_"))
    sh("git", "clone", "-q", "--depth", "1", "https://github.com/%s.git" % full, str(box / "repo"))
    fresh = box / "fresh"
    split_app.build(app_id, fresh)
    for p in (box / "repo").iterdir():
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    for p in fresh.iterdir():
        if p.name != ".git":
            (shutil.copytree if p.is_dir() else shutil.copy2)(p, box / "repo" / p.name)
    sh("git", "add", "-A", cwd=box / "repo")
    if not sh("git", "status", "--porcelain", cwd=box / "repo").stdout.strip():
        print("up to date", full)
        return
    sh("git", "-c", "user.name=MICE split", "-c", "user.email=noreply@users.noreply.github.com",
       "commit", "-qm", "Update from final_proj_mice template and apps/%s" % app_id, cwd=box / "repo")
    sh("git", "push", "-q", "origin", "main", cwd=box / "repo")
    print("updated", full)


def main(argv):
    apply = "--apply" in argv
    wave = int(argv[argv.index("--wave") + 1]) if "--wave" in argv else None
    ids = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--wave")]
    cfg = split_app.load_json(split_app.CODE / "config" / "split_apps.json")
    for app_id, e in sorted(cfg["apps"].items(), key=lambda kv: kv[1]["wave"]):
        if ids and app_id not in ids:
            continue
        if not ids and (e.get("todo") or e["wave"] > (wave or 2) or (wave and e["wave"] != wave)):
            continue
        (update if "--update" in argv else publish)(cfg["owner"], app_id, e["repo"], apply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
