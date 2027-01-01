#!/usr/bin/env python3
"""Was the ask questioned before the code? The task file's `## Objections` says what was checked and what is wrong.

Used twice: tools/plan_gate.py fails QC without it, and tools/hooks.py `guard` refuses the first code edit without it.
Asked 2026-01-02: "disagree before you start" was only text, and text is forgotten. The hook is an early notice (an edit
made through a shell skips it); the QC check is the gate. QC proves a record exists, not that it came first, and
neither can judge whether the words are honest.
"""
import re
import subprocess
from pathlib import Path

import plan_gate as P

SELF = "tools/objection.py"          # branches that started before this file existed are not asked
LEAST = 40
# For task texts a program writes; the <...> placeholder does not count as a record.
SECTION = "## Objections\n<before any code: what is wrong, unclear or missing in the goal, and what you checked, with a `file`, `command` or PR #>\n\n"
EVIDENCE = re.compile(r"`[^`\n]+`|\bPR ?#\d+")
CITED = re.compile(r"`([\w.\-]+(?:/[\w.\-]+)+\.[A-Za-z0-9]+)(?::\d+)?`")
HOW = ("write `## Objections` in %s: what is wrong, unclear or missing in the ask, and what you checked (a file, command "
       "or PR, in backticks). Nothing found: say what you checked, then 'no objection'")


def gap(text):
    """'' when the record has real words and names what was looked at."""
    body = P._real(P._section(text.replace("\r\n", "\n"), "Objections"))
    return "" if len(body) >= LEAST and EVIDENCE.search(body) else "no objection record"


def missing(text, root, base):
    """Cited repo paths that are not here, were not at the base, and are not part of the plan."""
    planned = P.plan_text(text)
    return [p for p in CITED.findall(P._section(text.replace("\r\n", "\n"), "Objections"))
            if not (Path(root) / p).exists() and p not in planned and P._git(root, "cat-file", "-e", "%s:%s" % (base, p)) is None]


def applies(root, main="origin/main"):
    base = (P._git(root, "merge-base", main, "HEAD") or "").strip()
    if not base:
        return False
    own = (P._git(root, "rev-list", "--reverse", "--topo-order", "--no-merges", base + "..HEAD") or "").split()
    return P._git(root, "cat-file", "-e", "%s:%s" % (own[0] + "^" if own else base, SELF)) is not None


def edit_refusal(path):
    """Why this file may not be changed yet; '' for notes, other folders, main, no task and older branches."""
    folder = Path(path).parent
    while not folder.is_dir() and folder != folder.parent:
        folder = folder.parent
    top = (P._git(folder, "rev-parse", "--show-toplevel") or "").strip()
    if not top:
        return ""
    root = Path(top).resolve()
    try:
        rel = Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return ""
    branch = (P._git(root, "symbolic-ref", "--short", "-q", "HEAD") or "").strip()
    if (not P.is_code(rel) or branch in ("", "main", "master") or not applies(root)
            or P._git(root, "check-ignore", "-q", rel) is not None):    # a scratch file git ignores is not the change
        return ""
    open_tasks = []
    for f in sorted((root / "handoff" / "tasks").glob("*.md")):
        text = f.read_text(encoding="utf-8", errors="replace")
        head = text.replace("\r\n", "\n").split("\n## ", 1)[0]
        if re.search(r"^Branch:[ \t]*%s[ \t]*$" % re.escape(branch), head, re.M) and not re.search(r"^Status:[ \t]*done\b", head, re.M):
            open_tasks.append((f, text))
    if not open_tasks or any(not gap(text) for _, text in open_tasks):
        return ""
    return HOW % open_tasks[0][0].relative_to(root).as_posix()
