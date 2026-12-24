"""Create the private GitHub repos of split apps and push their trees: run it on a PC where `gh` is signed in.

    python tools/publish_split.py [--apply] [--update] [--wave N] [app-id ...]

Default is a dry run (prints what it would do). With --apply, for each app of config/split_apps.json
(wave 1-2 unless --wave or ids are given; an app with a "todo" is skipped) it builds the tree with
tools/split_app.py in a temp folder, commits it, creates <owner>/<repo> PRIVATE if it does not exist
(the owner flips it public later) and pushes `main`. --update brings repos that already exist to the current
template/app files as a DRAFT pull request on a new branch (without --apply it only prints the plan); files the
repo added itself are never deleted and files edited in the repo are kept and listed (plan_update).
Nothing is deployed to any machine; installing the repos is the installer's job.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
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


def plan_update(repo, fresh):
    """What a sync does to an app repo that already exists: pure, no git (held by check_split_app).

    repo = the repo's checkout, fresh = a new build. The repo's .mice-split.json says which files an
    earlier build wrote and what they held. A file we wrote and nobody touched since is ours to change
    or delete; a file the repo added itself (its own rules, workflows, checks) is never deleted; a file
    we wrote that was then edited IN the repo is kept and reported, not overwritten (2026-12-11 the
    old update deleted every repo-own file: the user's full rule set in 5 repos).
    Returns {"add", "change", "delete", "keep_own", "keep_edited", "first"} as sorted path lists.
    """
    repo, fresh = Path(repo), Path(fresh)
    man = repo / split_app.SPLIT_MANIFEST
    old = json.loads(man.read_text(encoding="utf-8")).get("files", {}) if man.exists() else None
    # rules and skills belong to tools/share_rules.py once it has written there: this sync leaves those files alone
    shared = repo / split_app.SHARED_RECORD
    sent = json.loads(shared.read_text(encoding="utf-8")) if shared.exists() else {}
    # "kept" = edited in that repo before the first send: it must not be replaced here either
    theirs = set(sent.get("files", {})) | set(sent.get("kept", [])) | ({split_app.SHARED_RECORD} if sent else set())
    have = set(split_app.built_files(repo)) - theirs
    new = set(split_app.built_files(fresh)) - theirs
    out = {k: [] for k in ("add", "change", "delete", "keep_own", "keep_edited", "first")}
    for f in sorted(new):
        if f not in have:
            out["add"].append(f)
            continue
        now = split_app.sha(repo / f)
        if now == split_app.sha(fresh / f):
            continue
        if old is None:
            out["first"].append(f)                     # no record yet: changed, and listed for the reviewer
        elif f in old and old[f] == now:
            out["change"].append(f)
        else:
            out["keep_edited"].append(f)
    for f in sorted(have - new):
        (out["delete"] if old and old.get(f) == split_app.sha(repo / f) else out["keep_own"]).append(f)
    return out


def apply_plan(repo, fresh, plan):
    repo, fresh = Path(repo), Path(fresh)
    for f in plan["add"] + plan["change"] + plan["first"]:
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fresh / f, repo / f)
    for f in plan["delete"]:
        (repo / f).unlink()
    shutil.copy2(fresh / split_app.SPLIT_MANIFEST, repo / split_app.SPLIT_MANIFEST)


def describe(app_id, plan):
    names = {"add": "new from MICE", "change": "updated from MICE", "first": "replaced (first sync with a record: check)",
             "delete": "removed (MICE no longer makes it)", "keep_own": "kept: this repo's own file",
             "keep_edited": "kept: edited in this repo, MICE has a newer copy (merge by hand)"}
    lines = ["Sync of apps/%s from MICE (tools/publish_split.py --update). Files this repo added itself are never deleted." % app_id, ""]
    for k, label in names.items():
        if plan[k]:
            lines.append("**%s** (%d): %s" % (label, len(plan[k]), ", ".join("`%s`" % f for f in plan[k][:40])
                                                + (" ..." if len(plan[k]) > 40 else "")))
    return "\n".join(lines) + "\n"


def update(owner, app_id, repo, apply):
    """Bring an existing repo up to the current template and app files: a new branch and a DRAFT pull request
    (rule 11 of the repo's own rules: never push to main), nothing of the repo's own deleted."""
    full = "%s/%s" % (owner, repo)
    box = Path(tempfile.mkdtemp(prefix="split_up_"))
    sh("git", "clone", "-q", "--depth", "1", "https://github.com/%s.git" % full, str(box / "repo"))
    fresh = box / "fresh"
    split_app.build(app_id, fresh)
    plan = plan_update(box / "repo", fresh)
    print(full, {k: len(v) for k, v in plan.items()})
    if plan["keep_edited"]:
        print("  edited in the repo, kept:", ", ".join(plan["keep_edited"]))
    if not apply:
        return
    apply_plan(box / "repo", fresh, plan)
    sh("git", "add", "-A", cwd=box / "repo")
    if not sh("git", "status", "--porcelain", cwd=box / "repo").stdout.strip():
        print("up to date", full)
        return
    branch = "mice-sync/%s" % time.strftime("%Y%m%d-%H%M")
    sh("git", "checkout", "-q", "-b", branch, cwd=box / "repo")
    sh("git", "-c", "user.name=MICE split", "-c", "user.email=noreply@users.noreply.github.com",
       "commit", "-qm", "Sync apps/%s and the template from final_proj_mice" % app_id, cwd=box / "repo")
    sh("git", "push", "-q", "-u", "origin", branch, cwd=box / "repo")
    body = {"title": "Sync from MICE: apps/%s" % app_id, "head": branch, "base": "main", "draft": True,
            "body": describe(app_id, plan)}
    r = subprocess.run(["gh", "api", "repos/%s/pulls" % full, "--input", "-", "--jq", ".html_url"],
                       input=json.dumps(body), capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    print("draft PR", r.stdout.strip() if r.returncode == 0 else "not opened (%s); branch %s is pushed" % (r.stderr.strip()[:200], branch))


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
