"""A branch that changes a web screen says which web skills the AI ran (user 2026-12-18).

The rule to use them existed since 2026-12-10, but it was only text: logs showed agent-browser,
break-ui and fix-layout-shift called 0 times. This makes a silent skip turn QC red. It proves
that the AI wrote the line down, not that the work was good.
"""
import re
import subprocess

import qc as F

AREA = "tools"
TITLE = "a web screen change names the web skills that were run"
SLOW = False

SCREEN = re.compile(r"^(?!qc/|docs/|tools/|\.)(.*/)?web/.+\.(html|css|js)$|^apps/.+\.(html|css)$")
NOTES = ("docs/changelog/entries/", "handoff/tasks/")
LINE = re.compile(r"^Web skills:[ \t]*(.+)$", re.M)
KNOWN = ("agent-browser", "break-ui", "fix-layout-shift", "webapp-design", "impeccable", "animate",
         "review-animations", "animation-performance", "mice-web-check")


def stated(text):
    for m in LINE.finditer(text):
        said = m.group(1).strip()
        if any(k in said for k in KNOWN) or re.match(r"none\s*-\s*\S.{9,}", said):
            return True
    return False


def missing(files, read):
    """The changed screen files, when no changed note states the skills; else []."""
    screens = [f for f in files if SCREEN.match(f)]
    if not screens or any(stated(read(f)) for f in files if f.startswith(NOTES) and f.endswith(".md")):
        return []
    return screens


def git(*args):
    r = subprocess.run(["git", *args], cwd=str(F.CODE), capture_output=True, text=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.strip() if r.returncode == 0 else None


def read(rel):
    p = F.CODE / rel
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def run(t):
    note = "docs/changelog/entries/x.md"
    page = "main_python/web/hub/parts/a.html"
    for label, files, text, red in (
            ("a screen change with no line is refused", [page], "", True),
            ("an empty claim is refused", [page, note], "Web skills: yes\n", True),
            ("named skills pass", [page, note], "Web skills: agent-browser, break-ui\n", False),
            ("none with a reason passes", [page, note], "Web skills: none - only a comment changed\n", False),
            ("none without a reason is refused", [page, note], "Web skills: none\n", True),
            ("a backend change needs no line", ["tools/plan.py"], "", False),
            ("an app page counts as a screen", ["apps/voice/parts/x.css"], "", True)):
        t.ok(bool(missing(files, lambda f, x=text: x)) == red, label)
    base = git("merge-base", "origin/main", "HEAD")
    if not base:
        return
    # committed changes only: a QC run rebuilds some web pages in the working tree
    files = (git("diff", "--name-only", base, "HEAD") or "").splitlines()
    bad = missing(files, read)
    t.ok(not bad, "this branch's web screen changes name the web skills that were run",
         "run the skills in docs/ai_rules/packs/ui_design.md, then add a line 'Web skills: agent-browser, break-ui, ...' "
         "(or 'Web skills: none - <reason>') to your change-log entry; changed: " + ", ".join(bad[:5]))
