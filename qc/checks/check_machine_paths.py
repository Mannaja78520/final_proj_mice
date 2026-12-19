"""No tracked code or config may hardcode one PC's drive, folder, user or machine name (user 2026-12-19).

Why: files installed on the NUC pointed at laptop paths (E:\\final_proj\\..., a .staging worktree, a D: models
folder) and were reported wrong. Every PC pulls the repo, installs and runs from wherever it is: the repo root
comes from the script's own place (Path(__file__), $PSScriptRoot, tools/layout.py), per-PC values come from env
vars or git-ignored .local/ files. The forbidden shapes and the few harmless examples are DATA in
qc/data/machine_paths.json; this file only reads it.
"""
import json
import re
import subprocess
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "no tracked code or config hardcodes a PC-specific path, user or machine name"


def _load():
    text = (F.CODE / "qc" / "data" / "machine_paths.json").read_text(encoding="utf-8")
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", text))


def scan(files, read, cfg):
    """-> list of 'file:line [pattern] text' for every forbidden hit that is not allowed."""
    pats = {k: re.compile(v, re.I) for k, v in cfg["patterns"].items()}
    exts = tuple(cfg["extensions"])
    hits = []
    for f in files:
        norm = f.replace("\\", "/")
        if not norm.lower().endswith(exts) or norm.startswith(tuple(cfg["skipPrefixes"])):
            continue
        if any(s in norm for s in cfg.get("skipContains", [])):
            continue
        allowed = [a for k, v in cfg["allow"].items() if norm == k or norm.startswith(k) for a in v]
        for n, line in enumerate(read(f).splitlines(), 1):
            for pid, rx in pats.items():
                if norm.startswith(tuple(cfg.get("patternSkip", {}).get(pid, ()))):
                    continue
                if rx.search(line) and not any(a.lower() in line.lower() for a in allowed):
                    hits.append("%s:%d [%s] %s" % (norm, n, pid, line.strip()[:110]))
    return hits


def _tracked():
    r = subprocess.run(["git", "ls-files"], cwd=str(F.CODE), capture_output=True, text=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return [l for l in r.stdout.splitlines() if l]


def run(t):
    cfg = _load()

    def read(f):
        try:
            return (F.CODE / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    hits = scan(_tracked(), read, cfg)
    t.ok(not hits, "no hardcoded PC path, user or machine name in tracked code/config",
         "use Path(__file__)/$PSScriptRoot/tools/layout.py, an env var or .local/ instead: " + " | ".join(hits[:8]))

    # the scanner itself must catch what it is for (and let the allowed examples through)
    fake = {"a.py": 'p = "E:/final_proj/MICE/x"', "b.ps1": 'cd C:\\Users\\manma\\x', "c.json": '{"h": "WIN-RO2UQQ0R3FN"}',
            "d.py": 'm = "D:\\local-ai\\models"', "e.py": 'ok = Path(__file__).parent / "x"', "docs/f.py": 'x = "E:/final_proj"',
            "install.ps1": "# $env:MICE_ROOT = 'D:\\MICE'"}
    got = scan(list(fake), fake.__getitem__, cfg)
    t.eq(sorted(set(h.split(":")[0] for h in got)), ["a.py", "b.ps1", "c.json", "d.py"], "the scanner flags real machine paths only")
