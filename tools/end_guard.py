"""Claude Stop hook: do not end with commits that exist only on this PC (user 2026-12-11).

Asks once per branch head, so a turn is never held in a loop. The main branch and detached heads are left alone."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

OURS_CHILD = re.compile(r"^(mice_system|final_proj_mice)$", re.I)


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else ""


def _is_tool_result(row):
    msg = row.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    return isinstance(content, list) and bool(content) and all(
        isinstance(item, dict) and item.get("type") == "tool_result" for item in content
    )


def _turn_text(path):
    """Text from the last user message onward in a Claude/Codex/Gemini JSONL transcript."""
    if not path:
        return ""
    p = Path(path)
    if not p.is_file():
        return ""
    data = p.read_bytes()
    if len(data) > 512 * 1024:
        data = data[-512 * 1024:]
    lines = re.split(r"\r\n|\n", data.decode("utf-8", errors="replace"))
    if lines and lines[-1] == "":
        lines.pop()
    start = 0
    for i, line in enumerate(lines):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        rtype = row.get("type")
        if rtype == "USER_INPUT":
            start = i
        elif rtype == "user" and not _is_tool_result(row):
            start = i
        elif rtype == "event_msg" and (row.get("payload") or {}).get("type") == "user_message":
            start = i
    return "\n".join(lines[start:])


def _used_staging(repo, text):
    """Linked worktrees under repo/.staging referenced in this turn's transcript text."""
    staging = repo / ".staging"
    if not text or not staging.is_dir():
        return []
    norm = text.replace("\\\\", "/").replace("\\", "/").lower()
    out = []
    for wt in sorted(staging.iterdir()):
        if not wt.is_dir() or not (wt / ".git").exists():
            continue
        needle = (".staging/" + wt.name).lower()
        if re.search(re.escape(needle) + r"(?:$|[/\s\"'`,;:)\]])", norm):
            out.append(wt)
    return out


def _parent_repos(cwd, data):
    """Main MICE checkout and any .staging worktree used this turn when cwd is the folder above the repo."""
    parent = Path(cwd)
    if not parent.is_dir():
        return []
    own_root = Path(__file__).resolve().parent.parent
    text = _turn_text(data.get("transcript_path") or data.get("transcriptPath"))
    repos, seen = [], set()
    for child in sorted(parent.iterdir()):
        if not child.is_dir() or not (child / ".git").exists():
            continue
        resolved = child.resolve()
        if not (OURS_CHILD.match(child.name) or resolved == own_root):
            continue
        for cand in [child] + _used_staging(child, text):
            key = str(cand.resolve()).lower()
            if key not in seen:
                seen.add(key)
                repos.append(cand)
    return repos


def _check_repo(repo):
    branch = git(repo, "symbolic-ref", "--short", "-q", "HEAD")
    if branch in ("", "main", "master"):
        return ""
    count = git(repo, "rev-list", "--count", "HEAD", "--not", "--remotes")
    if count in ("", "0"):
        return ""
    head = git(repo, "rev-parse", "HEAD")
    gitdir = git(repo, "rev-parse", "--absolute-git-dir")
    seen = Path(gitdir) / "end_guard_asked"
    if seen.is_file() and seen.read_text(encoding="utf-8") == head:
        return ""
    seen.write_text(head, encoding="utf-8")
    return ("%s commit(s) on %s exist only on this PC. Push them, and if the work is finished release your lease "
            "(python tools/handoff.py release <task> --agent <you>). Do not force or reset." % (count, branch))


def check(cwd, data):
    """The reason to keep working, or "" to let the turn end."""
    if data.get("stop_hook_active") or os.environ.get("MICE_ADVISOR"):   # a read-only advisor cannot push
        return ""
    repos = _parent_repos(cwd, data)
    if repos:
        return " ".join(msg for msg in (_check_repo(r) for r in repos) if msg)
    return _check_repo(cwd)


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        why = check(data.get("cwd") or ".", data)
    except Exception as e:                                   # noqa: BLE001 - a broken guard must not stop the AI
        print("end guard: %s" % e, file=sys.stderr)
        return
    if why:
        print(json.dumps({"decision": "block", "reason": why}))


if __name__ == "__main__":
    main()
