#!/usr/bin/env python3
"""Remind a direct chat to ask a stronger AI when the same QC check fails twice.

AI Watch moves a stuck managed task to a stronger AI, but a direct chat gets no
such push. `qc/run_qc.py` calls `report()` after a run:
- Stores per-branch failure counts in the worktree's git folder (never the repo).
- Ignores reruns with the same code state.
- Clears the branch count on a green run.
- Returns at most 3 lines of advice once per check on its second failure after a
  code change, picking an enabled provider with quota left (another vendor first).
- Writes every failure from the second on as one failed try into the task of this
  branch (tools/escalate.py), so that the next start is a stronger one.
- Never writes state or prints anything in GitHub CI.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE_NAME = "mice_stuck_qc.json"
CI_VARS = ("CI", "GITHUB_ACTIONS")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PAPER = ("check_changelog", "check_systems", "check_plan_first", "check_escalate", "check_read_rules", "check_docs",
         "check_pr_body")          # red here is paperwork, not a fix that failed
TASK_NOTE = "First write the wrong idea and the real error into the task file."


def in_ci(env=None):
    """True when running inside GitHub Actions or another CI environment."""
    src = os.environ if env is None else env
    for key in CI_VARS:
        val = str(src.get(key) or "").strip().lower()
        if val and val not in ("0", "false", "no"):
            return True
    return False


def _git(args, root):
    try:
        r = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            stdin=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
        )
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def git_dir(root=None):
    """Return this worktree's git folder (outside the repo), or None."""
    base = Path(root) if root is not None else HERE.parent
    rc, out = _git(["rev-parse", "--git-dir"], base)
    if rc != 0:
        return None
    raw = out.strip()
    if not raw:
        return None
    p = Path(raw)
    return p if p.is_absolute() else (base / p).resolve()


def state_path(root=None):
    """Path to the per-worktree stuck-check state JSON inside the git folder."""
    gd = git_dir(root)
    return (gd / STATE_NAME) if gd is not None else None


def current_branch(root=None):
    """Current git branch name, or empty string on detached HEAD / non-git dir."""
    base = Path(root) if root is not None else HERE.parent
    rc, out = _git(["rev-parse", "--abbrev-ref", "HEAD"], base)
    name = out.strip() if rc == 0 else ""
    return "" if name == "HEAD" else name


def code_state(root=None):
    """Fingerprint of the file contents, committed or not. Task files, the plan page and the change log are left out: a lease
    renewal, a commit or a changelog line is no new try."""
    base = Path(root) if root is not None else HERE.parent
    blobs = {}
    for line in _git(["-c", "core.quotepath=off", "ls-tree", "-r", "HEAD"], base)[1].splitlines():
        head, _, name = line.partition("\t")
        blobs[name] = head.split()[-1]
    changed = _git(["-c", "core.quotepath=off", "diff", "--no-ext-diff", "--no-renames", "--name-only", "HEAD"], base)[1].splitlines()
    changed += _git(["-c", "core.quotepath=off", "ls-files", "--others", "--exclude-standard"], base)[1].splitlines()
    small = []
    for name in changed:
        blobs.pop(name, None)
        fp = base / name
        try:
            st = fp.stat()
            if not fp.is_file():
                continue
            if st.st_size <= 1_000_000:
                small.append(name)
            else:
                blobs[name] = f"{st.st_size}:{st.st_mtime_ns}"
        except OSError:
            continue
    for i in range(0, len(small), 100):                    # git applies the line-end rules, so a commit keeps the id
        part = small[i:i + 100]
        ids = _git(["hash-object", "--", *part], base)[1].split()
        blobs.update(zip(part, ids if len(ids) == len(part) else ["?"] * len(part)))
    skip = ("handoff/", "docs/changelog/", "docs/CHANGELOG.md", "docs/PLAN.html", "docs/plan_state.js",
            "docs/system_integral.html", "docs/system_integral_state.js")
    kept = sorted((k, v) for k, v in blobs.items() if not k.startswith(skip))
    return hashlib.sha256(repr(kept).encode("utf-8", errors="replace")).hexdigest()[:16]


def _load_state(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("branches"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"branches": {}}


def _save_state(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, target)


def note(branch, failed, state, path=None):
    """Record failed check names for `branch` and return newly stuck names.

    - Empty `failed` (green run) clears the branch's counts.
    - Same `state` as the previous failure of a check does not increment count.
    - Returns each check name once when its distinct-code failure count hits 2.
    """
    return _note(branch, failed, state, path)[0]


def _note(branch, failed, state, path=None):
    """note(), and beside it every check that failed again with new code, from the second time on."""
    if not branch:
        return [], []
    target = Path(path) if path is not None else state_path()
    if target is None:
        return [], []
    data = _load_state(target)
    branches = data["branches"]
    unique_failed = list(dict.fromkeys(str(n).strip() for n in (failed or ()) if str(n).strip()))
    if not unique_failed:
        if branch in branches:
            branches.pop(branch, None)
            _save_state(target, data)
        return [], []
    bucket = branches.setdefault(branch, {})
    stuck, again = [], []
    changed = False
    for name in unique_failed:
        entry = bucket.get(name)
        if not isinstance(entry, dict):
            bucket[name] = {"count": 1, "last_code": str(state), "advised": False}
            changed = True
        elif entry.get("last_code") == str(state):
            continue
        else:
            entry["count"] = int(entry.get("count", 1)) + 1
            entry["last_code"] = str(state)
            changed = True
            again.append(name)
            if entry["count"] >= 2 and not entry.get("advised"):
                entry["advised"] = True
                stuck.append(name)
    if changed:
        _save_state(target, data)
    return stuck, again


def write_try(names, branch, root=None, ai="", now=None):
    """One failed try in the task file of this branch. A branch without exactly one task file writes nothing."""
    names = [n for n in names if n not in PAPER]
    if not names:
        return None
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import escalate
    path = escalate.task_of(branch, Path(root) if root is not None else HERE.parent)
    if path is None:
        return None
    text = path.read_bytes().decode("utf-8")
    text = escalate.fail(text, ai or escalate.L.fields(text).get("Owner") or "ai", "a code change",
                         "still red: " + ", ".join(names[:5]), now or datetime.datetime.now().astimezone())
    path.write_bytes(text.encode("utf-8"))
    return path


def running_ai(env=None):
    """Best-effort detection of the running AI agent id from environment."""
    src = os.environ if env is None else env
    mice_agent = str(src.get("MICE_AGENT") or "").strip().lower()
    if mice_agent:
        return mice_agent.split(":", 1)[0]
    if src.get("CLAUDECODE") or src.get("CLAUDE_CODE_SESSION"):
        return "claude"
    if src.get("CODEX_THREAD_ID") or src.get("CODEX_SANDBOX"):
        return "codex"
    if src.get("ANTIGRAVITY_AGENT") or src.get("GEMINI_CLI"):
        return "gemini"
    return ""


def _load_limitwatch():
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from limitwatch.agents import AgentRegistry
    from limitwatch.quota import QuotaReader
    from limitwatch.worktrees import main_worktree
    return AgentRegistry, QuotaReader, main_worktree


def pick_provider(root=None, current=None, registry=None, quotas=None, now=None):
    """Pick an enabled AI with quota left, preferring another vendor than `current`."""
    base = Path(root) if root is not None else HERE.parent
    if registry is None or quotas is None:
        AgentRegistry, QuotaReader, main_worktree = _load_limitwatch()
        if registry is None:
            control_dir = main_worktree(base) / "_out" / "ai_watch" / "provider_disabled"
            registry = AgentRegistry.load(base / "config" / "ai_agents.json", control_dir)
        if quotas is None:
            quotas = QuotaReader(registry).read_all(now=now)
    me = running_ai() if current is None else str(current).strip().lower()
    min_left = registry.min_left_percent
    candidates = []
    for aid in registry.prefer_order("hard"):
        if not registry.enabled(aid):
            continue
        q = (quotas or {}).get(aid)
        if q is not None and q.is_low(min_left, now=now):
            continue
        candidates.append(aid)
    if not candidates:
        return None
    if me:
        other = [aid for aid in candidates if not registry.same_vendor(aid, me)]
        if other:
            return other[0]
    return candidates[0]


def advice(names, provider=None, root=None, registry=None, quotas=None, current=None, now=None):
    """Return at most 3 lines advising a direct chat to ask a stronger AI."""
    items = [str(n).strip() for n in (names or ()) if str(n).strip()]
    if not items:
        return ""
    if provider is None and registry is None and quotas is None:
        try:
            chosen = pick_provider(root=root, current=current)
        except Exception:
            chosen = None
    elif provider is None:
        chosen = pick_provider(root=root, current=current, registry=registry, quotas=quotas, now=now)
    else:
        chosen = provider
    joined = ", ".join(items[:5])
    if len(items) > 5:
        joined += f" (+{len(items) - 5} more)"
    line1 = f"STUCK: {joined} failed twice after a code change; change approach before a third try."
    if chosen:
        line2 = (
            f'Ask a stronger AI: python tools/ai_advisor.py --provider {chosen} '
            f'--ask "{joined} failed twice; <what you tried and exact error>"'
        )
    else:
        line2 = "No AI advisor is enabled with quota left (check: python tools/ai_watch.py providers)."
    return "\n".join((line1, line2, TASK_NOTE))


def report(failed, root=None, env=None, branch=None, code=None, path=None):
    """Entry point for qc/run_qc.py: never writes or prints inside CI."""
    if in_ci(env):
        return ""
    base = Path(root) if root is not None else HERE.parent
    br = current_branch(base) if branch is None else branch
    st = code_state(base) if code is None else code
    target = state_path(base) if path is None else Path(path)
    stuck, again = _note(br, failed, st, path=target)
    write_try(again, br, base, running_ai(env))
    if not stuck:
        return ""
    return advice(stuck, root=base)
