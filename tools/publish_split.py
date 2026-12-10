"""Create the private GitHub repos of split apps and push their trees: run it on a PC where `gh` is signed in.

    python tools/publish_split.py [--apply] [--wave N] [app-id ...]

Default is a dry run (prints what it would do). With --apply, for each app of config/split_apps.json
(wave 1-2 unless --wave or ids are given; an app with a "todo" is skipped) it builds the tree with
tools/split_app.py in a temp folder, commits it, creates <owner>/<repo> PRIVATE if it does not exist
(the owner flips it public later) and pushes `main`. Safe to re-run: an existing repo only gets a push of
a changed tree. Nothing is deployed to any machine; installing the repos is the installer's job.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import split_app  # noqa: E402


def sh(*cmd, cwd=None, check=True):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check)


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
        publish(cfg["owner"], app_id, e["repo"], apply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
