"""Check that a pull request with code changes says what was NOT run.

Reads the PR body from the GitHub event JSON file (never from a shell argument)
so untrusted PR text cannot inject commands. Open branches created before this
file existed are skipped so other PRs do not turn red retroactively.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Same non-code prefixes as qc/checks/check_changelog.py.
EXEMPT = (
    "docs/changelog/",
    "docs/CHANGELOG.md",
    "docs/systems/",
    "docs/PLAN.html",
    "docs/BRIDGE.md",
    "handoff/",
    "qc/last_run.log",
    "promt.md",
    "PATCHES.md",
)

HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
NOT_RUN_LINE = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?Not run(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.*)$",
    re.I | re.M,
)
WORD_CHAR = re.compile(r"[\w\u0e00-\u0e7f]")
PLACEHOLDER_WORDS = frozenset({
    "tbd",
    "todo",
    "xxx",
    "wip",
    "fill in",
    "fill this in",
    "placeholder",
    "same",
})
WRAP_CHARS = " \t`'\"*_-"


def is_code_file(path):
    p = path.replace("\\", "/").lstrip("./")
    return bool(p) and not p.startswith(EXEMPT)


def is_placeholder(value):
    s = value.strip().strip("`'\"")
    if not s:
        return True
    if (s.startswith("<") and s.endswith(">")) or (s.startswith("[") and s.endswith("]")):
        return True
    if s.startswith("(") and s.endswith(")") and any(w in s.lower() for w in ("fill", "todo", "tbd", "optional", "what was")):
        return True
    low = s.strip(WRAP_CHARS).rstrip(".").lower()
    if low in PLACEHOLDER_WORDS:
        return True
    if not WORD_CHAR.search(s):
        return True
    return False


def gap(body, files):
    """Return a message naming the missing PR body line, or '' when ok."""
    code_files = [f for f in (files or []) if is_code_file(f)]
    if not code_files:
        return ""
    text = HTML_COMMENT.sub("", body or "")
    matches = NOT_RUN_LINE.findall(text)
    if not matches:
        return "PR body is missing a filled 'Not run:' line (required for code changes; write 'Not run: nothing, all of it was run' if everything ran)."
    for val in matches:
        if not is_placeholder(val):
            return ""
    return "PR body 'Not run:' line is empty or placeholder (replace it with what was not run, or 'Not run: nothing, all of it was run')."


def _git(*args):
    r = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return r.stdout.strip() if r.returncode == 0 else None


def branch_has_checker(head_sha, checker_path="tools/pr_body.py"):
    if not head_sha:
        return True
    return _git("cat-file", "-e", f"{head_sha}:{checker_path}") is not None


def changed_files(base_sha, head_sha):
    if not base_sha or not head_sha:
        return []
    mb = _git("merge-base", base_sha, head_sha) or base_sha
    out = _git("diff", "--name-only", mb, head_sha)
    if out is None:
        return []
    return [line for line in out.splitlines() if line]


def check_event(event_path, base_sha=None, head_sha=None, has_checker=branch_has_checker, files_fn=changed_files):
    """Check a GitHub pull_request event JSON file. Returns (ok, message)."""
    data = json.loads(Path(event_path).read_text(encoding="utf-8"))
    pr = data.get("pull_request")
    if not pr:
        return True, "skip: not a pull_request event"
    base = base_sha or (pr.get("base") or {}).get("sha")
    head = head_sha or (pr.get("head") or {}).get("sha")
    if head and not has_checker(head):
        return True, "skip: branch predates tools/pr_body.py"
    body = pr.get("body") or ""
    files = files_fn(base, head)
    msg = gap(body, files)
    if msg:
        return False, msg
    return True, "ok: PR body satisfies Not run check"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify PR body states what was not run.")
    ap.add_argument("--event", required=True, help="Path to GitHub event JSON file.")
    ap.add_argument("--base", default=None, help="Base commit SHA.")
    ap.add_argument("--head", default=None, help="Head commit SHA.")
    args = ap.parse_args(argv)
    ok, msg = check_event(args.event, base_sha=args.base, head_sha=args.head)
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
