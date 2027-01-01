"""An app can leave this repo as its own repo and still pass its own QC (split-apps-repos-1210).

User 2026-12-10: every app in its own repo with AI rules, code map, lang, Help, lock file and QC.
tools/split_app.py writes that tree from config/split_apps.json. This check builds the pilot app into a
throwaway folder and runs the NEW repo's own qc/run_qc.py; it also holds that every app named in the
config exists here, so the list cannot rot. Break it by deleting mice-core.lock.json writing or the
rules copies in split_app.build: the check goes red.
2026-12-14: the repo carries the FULL shared rule set (user 2026-12-10, PR #1 of each split repo), and a sync
(publish_split.plan_update) never deletes a file the repo added itself nor overwrites one edited there: the
2026-12-11 sync wiped the rule set from 5 repos. Break plan_update's own-file rule: the check goes red.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "split_app builds a standalone repo tree that passes its own QC"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import split_app

    cfg = split_app.load_json(F.CODE / "config" / "split_apps.json")
    for app_id, e in cfg["apps"].items():
        for src in e["from"]:
            t.ok(bool(split_app.tracked(src)), "split list: %s source %s exists" % (app_id, src))
    out = Path(tempfile.mkdtemp(prefix="qc_split_")) / "ai-status"
    split_app.build("ai-status", out)
    for name in ("mice-app.json", "mice-core.lock.json", "run_alone.py", "CODE_MAP.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "qc/run_qc.py", "lang/th.json", "help/th.html", "help/ja.html", "help/img"):
        t.ok((out / name).exists(), "new repo has " + name)
    staged = subprocess.run(["git", "ls-files"], cwd=out, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split()
    t.ok("CODE_MAP.md" in staged, "the code map goes into the new repo's first commit")
    r = subprocess.run([sys.executable, str(out / "qc" / "run_qc.py")], capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode == 0, "the new repo's own QC passes", (r.stdout + r.stderr)[-300:])
    t.ok((out / "docs" / "APP_RULES.md").exists() and (out / ".github" / "workflows" / "qc.yml").exists(), "new repo has its app rules and CI")
    wf = out / ".github" / "workflows" / "auto-merge.yml"
    t.ok(wf.exists() and "workflows: [qc]" in wf.read_text(encoding="utf-8"), "new repo merges its own PRs after qc")
    claude = (out / "CLAUDE.md").read_text(encoding="utf-8")
    t.ok(split_app.RULE_SPLIT in claude and "# MICE" in claude.split(split_app.RULE_SPLIT, 1)[1],
         "the new repo's CLAUDE.md carries the full shared MICE rules under the app rules")
    t.ok(all((out / f).exists() for f in split_app.SHARED_RULES) and (out / split_app.SPLIT_MANIFEST).exists(),
         "the new repo has AI_RULES.md, the task rules it points to, and the record of what the build wrote")
    sync(t, split_app, out)
    (out / "faces.db").write_bytes(b"x")          # protected data (registered faces) must stop the repo's QC
    r = subprocess.run([sys.executable, str(out / "qc" / "run_qc.py")], capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode != 0 and "protected" in r.stdout, "a database file in the repo fails its QC", r.stdout[-200:])


def sync(t, split_app, built):
    """A second build is synced into a copy of the first: ours changes, the repo's own and edited files stay."""
    import publish_split
    box = Path(tempfile.mkdtemp(prefix="qc_sync_"))
    repo = box / "repo"
    shutil.copytree(built, repo, ignore=shutil.ignore_patterns(".git"))
    (repo / "docs" / "ai_rules").mkdir(parents=True, exist_ok=True)
    (repo / "docs" / "ai_rules" / "local.md").write_text("repo's own rule\n", encoding="utf-8")
    (repo / "README.md").write_text("edited in the repo\n", encoding="utf-8")
    for crlf_name in ("index.html", "CLAUDE.md"):          # Windows autocrlf checkout must hash equal to LF manifest
        raw = (repo / crlf_name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        (repo / crlf_name).write_bytes(raw)
    fresh = box / "fresh"
    shutil.copytree(built, fresh, ignore=shutil.ignore_patterns(".git"))
    (fresh / "index.html").write_text("new app page from MICE\n", encoding="utf-8")
    (fresh / "README.md").write_text("new readme from MICE\n", encoding="utf-8")
    (fresh / "CHANGELOG.md").unlink()                      # MICE no longer makes it
    plan = publish_split.plan_update(repo, fresh)
    t.ok("docs/ai_rules/local.md" in plan["keep_own"], "sync keeps a file the repo added itself", str(plan["keep_own"]))
    t.ok(plan["keep_edited"] == ["README.md"], "sync keeps a file edited in the repo and lists it", str(plan["keep_edited"]))
    t.ok(plan["change"] == ["index.html"] and plan["delete"] == ["CHANGELOG.md"], "sync changes and removes only its own untouched files", str(plan))
    t.ok("CLAUDE.md" not in plan["change"] and "CLAUDE.md" not in plan["keep_edited"], "CRLF checkout of unchanged text file stays untouched", str(plan))
    publish_split.apply_plan(repo, fresh, plan)
    t.ok((repo / "docs" / "ai_rules" / "local.md").exists() and (repo / "README.md").read_text(encoding="utf-8") == "edited in the repo\n"
         and not (repo / "CHANGELOG.md").exists(), "after the sync the repo's own work is still there")
    record = repo / split_app.SHARED_RECORD
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text('{"files": {"index.html": "x"}, "kept": ["CLAUDE.md"]}', encoding="utf-8")
    (repo / "index.html").write_text("newer, from share_rules", encoding="utf-8")
    (repo / "CLAUDE.md").write_text("their own rules", encoding="utf-8")
    man = repo / split_app.SPLIT_MANIFEST
    old = man.read_bytes()
    man.unlink()                                           # the live app repos have no such record yet
    t.ok("CLAUDE.md" not in sum((v for v in publish_split.plan_update(repo, fresh).values() if isinstance(v, list)), []),
         "a rule file edited there before the first send is not replaced by the sync either")
    man.write_bytes(old)
    t.ok("index.html" not in sum((v for v in publish_split.plan_update(repo, fresh).values() if isinstance(v, list)), []),
         "sync leaves the files tools/share_rules.py sends alone, so the two never undo each other")
    shutil.rmtree(box, ignore_errors=True)
