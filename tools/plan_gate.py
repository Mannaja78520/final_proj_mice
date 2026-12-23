"""Is there a written plan before the work? One answer for the task tools and for QC.

    python tools/plan_gate.py            what this branch still misses (nothing = fine)

WHY (user 2026-12-23): the rules asked for a plan first, but most branches of that day wrote the
task file together with the code or left the template text in it. `gap` reads one task file,
`branch_gap` reads the history of a branch: the plan must be committed before the first code commit.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = "tools/plan_gate.py"
LEAST = 40                     # characters of real plan text; "fix it" is not a plan
PLAN_SECTIONS = ("Plan", "Doing now", "Next", "Next step", "Next steps")
CODE = (".py", ".js", ".mjs", ".html", ".css", ".h", ".c", ".cpp", ".ino", ".ps1", ".bat", ".sh", ".vbs",
        ".json", ".yaml", ".yml", ".toml", ".ini")
NOT_CODE = ("docs/", "handoff/")
LATE = re.compile(r"^Late plan:[ \t]*(\S.{14,})$", re.M)
ENTRIES = "docs/changelog/entries/"
HOW = "write ## Goal and ## Doing now (what, which files, how it is checked) in the task file and commit it"


def _section(text, name):
    m = re.search(r"^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(name), text, re.M | re.S)
    return m.group(1) if m else ""


def _real(body):
    """The text a person or an AI wrote: no template placeholders, comments or list marks."""
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body = re.sub(r"<[^<>]*\s[^<>]*>", "", body)          # <the next concrete step ...>; <id> may be real text
    return " ".join(re.sub(r"^[\s\-*\d.)]+", "", line).strip() for line in body.splitlines()).strip()


def gap(text):
    """What a task file still misses before work may start; '' when it has a goal and a plan."""
    text = text.replace("\r\n", "\n")
    header = re.search(r"^Goal:[ \t]*(\S.*)$", text.split("\n## ", 1)[0], re.M)
    if not header and not _real(_section(text, "Goal")):
        return "no goal"
    if len(" ".join(_real(_section(text, s)) for s in PLAN_SECTIONS).strip()) < LEAST:
        return "no plan"
    return ""


def is_code(path):
    return path.endswith(CODE) and not path.startswith(NOT_CODE)


def _git(root, *args):
    p = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout if p.returncode == 0 else None


def branch_gap(root=ROOT, main="origin/main"):
    """Why this branch has no plan before its code; '' when it has one or is not judged."""
    base = (_git(root, "merge-base", main, "HEAD") or "").strip()
    if not base:
        return ""
    commits = (_git(root, "rev-list", "--reverse", "--topo-order", "--no-merges", base + "..HEAD") or "").split()
    if not commits or _git(root, "cat-file", "-e", commits[0] + "^:" + SELF) is None:
        return ""              # nothing committed, or the branch started before this gate existed
    planned = False
    for sha in commits:
        files = (_git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "--diff-filter=d", sha) or "").splitlines()
        code = [f for f in files if is_code(f)]
        if code and not planned:
            break
        planned = planned or any(not gap(_git(root, "show", "%s:%s" % (sha, f)) or "")
                                 for f in files if f.startswith("handoff/tasks/") and f.endswith(".md"))
    else:
        return ""
    changed = (_git(root, "diff", "--name-only", "--diff-filter=d", base, "HEAD") or "").splitlines()
    if any(LATE.search(_git(root, "show", "HEAD:" + f) or "") for f in changed if f.startswith(ENTRIES)):
        return ""
    return ("commit %s changes %s before any task file with a goal and a plan was committed. Next time %s first. "
            "Now: write the plan, and add 'Late plan: <why it came late>' to the change-log entry" % (sha[:8], code[0], HOW))


if __name__ == "__main__":
    said = branch_gap()
    print(said or "plan: ok")
    sys.exit(1 if said else 0)
