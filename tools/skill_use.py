"""Check which skills a branch's AI chats actually opened on this PC.

Reads only tool names and paths from Claude (~/.claude/projects/*/*.jsonl) and
Codex (~/.codex/sessions/**/*.jsonl) logs modified since the branch started.
Never prints, saves, or returns chat text. Gemini logs do not record skill
opens, so Gemini and GitHub Actions (no local logs) are reported as
unprovable, never as a failure or a silent pass.
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

SKILL_RE = re.compile(
    r"(?:\.agents[/\\]+)?skills[/\\]+([a-zA-Z0-9][a-zA-Z0-9_-]*)[/\\]+SKILL\.md",
    re.IGNORECASE,
)
SAFE_SKILL = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")
READ_TOOLS = {"Read", "Bash", "PowerShell", "Shell", "Grep"}


def _norm(path):
    """Normalized absolute-style path string for cross-slash/case comparison."""
    return os.path.normcase(os.path.normpath(str(path)))


def _match_worktree(text, wt_norm, wt_name_re):
    """True if text refers to this worktree path or folder name."""
    if not text:
        return False
    low = text.replace("/", os.sep).replace("\\", os.sep)
    if wt_norm and wt_norm in os.path.normcase(low):
        return True
    return bool(wt_name_re and wt_name_re.search(text))


def _name_re(wt_name):
    if not wt_name or len(wt_name) < 4 or wt_name in (".", "..", "main", "mice_system"):
        return None
    return re.compile(r"(?:^|[/\\\s'\"=])" + re.escape(wt_name) + r"(?:$|[/\\\s'\"])", re.IGNORECASE)


# A command that changes a branch. A chat that only reads or names a branch did not work on it: its
# skills counted for every branch it mentioned, so a claim passed without one skill opened (2027-01-01).
WORK_RE = re.compile(r"\bgit\b[^\n;|&]*?\s(?:add|commit|push)\b|apply_patch")


def _works_on(command, wt_norm, wt_name_re):
    return bool(WORK_RE.search(command)) and _match_worktree(command, wt_norm, wt_name_re)


def _inside(path, wt_norm):
    return _norm(path).startswith(wt_norm + os.sep)


def _skill_names_from_text(text):
    if not text or "SKILL.md" not in text:
        return ()
    return [m.group(1) for m in SKILL_RE.finditer(text)]


def _git(worktree, *args):
    r = subprocess.run(
        ["git", *args],
        cwd=str(worktree),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return r.stdout.strip() if r.returncode == 0 else None


def branch_since(worktree, buffer_s=3600):
    """Epoch seconds for when the branch started (minus a small buffer)."""
    base = _git(worktree, "merge-base", "origin/main", "HEAD")
    if not base:
        return time.time() - 86400 * 3
    first = _git(worktree, "log", "--reverse", "--format=%ct", f"{base}..HEAD")
    ts = first.splitlines()[0] if first else _git(worktree, "log", "-1", "--format=%ct", base)
    try:
        return max(0, int(ts) - buffer_s)
    except (TypeError, ValueError):
        return time.time() - 86400 * 3


def _scan_claude_file(path, wt_norm, wt_name_re):
    """Return (belongs_to_branch, set_of_opened_skills) for one Claude JSONL log."""
    belongs = False
    skills = set()
    try:
        with path.open("rb") as fh:
            for raw in fh:
                has_cwd = not belongs and b'"cwd"' in raw
                has_tool = b'"tool_use"' in raw and (b'"Skill"' in raw or b"SKILL.md" in raw or (not belongs and wt_name_re is not None))
                if not (has_cwd or has_tool):
                    continue
                try:
                    d = json.loads(raw)
                except (ValueError, TypeError):
                    continue
                if has_cwd:
                    cwd = d.get("cwd")
                    if isinstance(cwd, str):
                        cn = _norm(cwd)
                        if cn == wt_norm or cn.startswith(wt_norm + os.sep):
                            belongs = True
                if has_tool:
                    c = (d.get("message") or {}).get("content")
                    if not isinstance(c, list):
                        continue
                    for b in c:
                        if not isinstance(b, dict) or b.get("type") != "tool_use":
                            continue
                        name = b.get("name")
                        inp = b.get("input") or {}
                        if not isinstance(inp, dict):
                            continue
                        if name == "Skill":
                            sk = str(inp.get("skill") or "").split(":")[-1].strip()
                            if SAFE_SKILL.match(sk):
                                skills.add(sk)
                        elif name in ("Edit", "Write", "NotebookEdit"):
                            val = inp.get("file_path") or inp.get("notebook_path")
                            if isinstance(val, str) and _inside(val, wt_norm):
                                belongs = True
                        elif name in READ_TOOLS:
                            for key in ("file_path", "path", "command"):
                                val = inp.get(key)
                                if isinstance(val, str):
                                    skills.update(_skill_names_from_text(val))
                                    if not belongs and key == "command" and _works_on(val, wt_norm, wt_name_re):
                                        belongs = True
    except OSError:
        return False, set()
    return belongs, skills


def _scan_codex_file(path, wt_norm, wt_name_re):
    """Return (belongs_to_branch, set_of_opened_skills) for one Codex JSONL log."""
    belongs = False
    skills = set()
    try:
        with path.open("rb") as fh:
            for raw in fh:
                has_meta = b"session_meta" in raw
                has_skill = b"SKILL.md" in raw
                has_call = not belongs and wt_name_re is not None and (b"function_call" in raw or b"custom_tool_call" in raw)
                if not (has_meta or has_skill or has_call):
                    continue
                try:
                    d = json.loads(raw)
                except (ValueError, TypeError):
                    continue
                p = d.get("payload")
                if not isinstance(p, dict):
                    continue
                if d.get("type") == "session_meta":
                    cwd = p.get("cwd")
                    if isinstance(cwd, str):
                        cn = _norm(cwd)
                        if cn == wt_norm or cn.startswith(wt_norm + os.sep):
                            belongs = True
                    continue
                pt = p.get("type")
                if pt in ("function_call", "custom_tool_call"):
                    text = p.get("input") if pt == "custom_tool_call" else p.get("arguments")
                    s = str(text or "")
                    if not belongs and _works_on(s, wt_norm, wt_name_re):
                        belongs = True
                    skills.update(_skill_names_from_text(s))
    except OSError:
        return False, set()
    return belongs, skills


def _iter_logs(root, pattern, since):
    if not root or not root.is_dir():
        return
    for p in root.glob(pattern):
        try:
            if p.stat().st_mtime >= since:
                yield p
        except OSError:
            continue


def opened(branch, worktree, *, claude_dir=None, codex_dir=None, since=None):
    """Return {ai: set(skill_names)} for logs of this branch, or None if no log found.

    `claude_dir` defaults to ~/.claude/projects, `codex_dir` to ~/.codex/sessions.
    `since` defaults to the branch start epoch minus 1 hour.
    """
    wt = Path(worktree)
    wt_norm = _norm(wt)
    wt_name = wt.name
    wt_name_re = _name_re(wt_name)
    if since is None:
        since = branch_since(wt)
    home = Path.home()
    c_root = Path(claude_dir) if claude_dir is not None else home / ".claude" / "projects"
    x_root = Path(codex_dir) if codex_dir is not None else home / ".codex" / "sessions"
    found = {}
    for p in _iter_logs(c_root, "*/*.jsonl", since):
        ok, sk = _scan_claude_file(p, wt_norm, wt_name_re)
        if ok:
            found.setdefault("claude", set()).update(sk)
    for p in _iter_logs(x_root, "**/*.jsonl", since):
        ok, sk = _scan_codex_file(p, wt_norm, wt_name_re)
        if ok:
            found.setdefault("codex", set()).update(sk)
    return found or None


def unopened(named, found, *, owner=""):
    """Compare named skills with opened(branch, worktree).

    Returns (missing_list, note). `missing_list` is empty whenever the claim
    cannot be proven (no local logs, GitHub, or Gemini-owned task).
    """
    if (owner or "").split(":", 1)[0].strip().lower() in ("gemini", "claude_agy", "agy"):
        return [], "cannot be proven here (Gemini/agy logs do not record skill opens)"
    if found is None:
        return [], "cannot be proven here (no Claude/Codex chat log for this branch)"
    seen = set().union(*found.values()) if found else set()
    missing = [s for s in named if s not in seen]
    if not missing:
        return [], ""
    how = "; ".join(f".agents/skills/{s}/SKILL.md" for s in missing)
    return missing, f"named but never opened in this branch's chat logs: {', '.join(missing)} (open {how} or call the Skill tool)"
