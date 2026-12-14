"""An app can leave this repo as its own repo and still pass its own QC (split-apps-repos-1210).

User 2026-12-10: every app in its own repo with AI rules, code map, lang, Help, lock file and QC.
tools/split_app.py writes that tree from config/split_apps.json. This check builds the pilot app into a
throwaway folder and runs the NEW repo's own qc/run_qc.py; it also holds that every app named in the
config exists here, so the list cannot rot. Break it by deleting mice-core.lock.json writing or the
rules copies in split_app.build: the check goes red.
"""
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
    (out / "faces.db").write_bytes(b"x")          # protected data (registered faces) must stop the repo's QC
    r = subprocess.run([sys.executable, str(out / "qc" / "run_qc.py")], capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode != 0 and "protected" in r.stdout, "a database file in the repo fails its QC", r.stdout[-200:])
