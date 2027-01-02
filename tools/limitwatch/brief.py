"""What a handed-off worker must finish: the repo, its task files, and when it is done.

The handoff contract is the repo's own (HANDOFF.md + one file per task in
handoff/tasks/), so this only has to name WHICH task files: the ones the stopped
session mentioned, else the ones that AI owns and worked on recently (by the
times in the file header). Nothing else: a guess here starts another AI on
somebody's old work.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import time

from pathlib import Path

TASK_REF = re.compile(r"handoff[/\\]+tasks[/\\]+([\w.\-]+\.md)")
STOPPED = re.compile(r"(?im)^(?:Status|State):[ \t]*(?:done|blocked)\b|^Waiting-for:[ \t]*person\b")
EXEC = re.compile(r'"originator":\s*"codex_exec"')
SANDBOX = re.compile(r'"sandbox_policy":\s*\{\s*"type":\s*"([\w-]+)"')
TAIL = 400_000  # bytes of a transcript read for task names / last words
DEFAULT_REVIEW_MAX_CHARS = 24_000
RULES_POINTERS = ("AI_RULES.md", "HANDOFF.md")


def repo_of(cwd, fallback):
    if cwd and os.path.isdir(cwd):
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0 and r.stdout.strip():
            return os.path.normpath(r.stdout.strip())
    return str(fallback)


def only_asked(source):
    """True for a Codex exec session in a read-only sandbox: a question or a review, which leaves no work behind."""
    text = _tail(source)
    try:
        with open(source, "rb") as f:
            head = f.read(4000).decode("utf-8", "replace")
    except OSError:
        return False
    sandbox = SANDBOX.findall(text)
    return bool(EXEC.search(head)) and bool(sandbox) and sandbox[-1] == "read-only"


def _tail(path):
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - TAIL))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def last_words(source):
    """The stopped AI's last real sentence, so the next one knows the context."""
    for line in reversed(_tail(source).splitlines()):
        if '"assistant"' not in line or "<synthetic>" in line:
            continue
        try:
            msg = json.loads(line).get("message") or {}
        except ValueError:
            continue
        for c in reversed(msg.get("content") or []):
            if isinstance(c, dict) and c.get("type") == "text" and c.get("text", "").strip():
                return " ".join(c["text"].split())[:600]
    return "(not found)"


def find_tasks(repo, task_glob, source, provider, scope_hours, merged=None):
    files = sorted(glob.glob(os.path.join(repo, task_glob)))
    by_name = {os.path.basename(f): f for f in files}
    named = [by_name[n] for n in dict.fromkeys(TASK_REF.findall(_tail(source))) if n in by_name]
    if named:
        return open_tasks(named, merged)
    oldest = dt.datetime.now().astimezone() - dt.timedelta(hours=scope_hours)
    owned = [f for f in files if re.search(r"(?im)^Owner:.*%s" % re.escape(provider), _read(f))]
    return open_tasks([f for f in owned if (_worked_at(_read(f)) or oldest) > oldest], merged)


def _worked_at(text):
    """The newest time in a task's header, or None. Not the file's own time: a new worktree writes every
    file again, so 17 tasks from October looked new and went to Gemini (2026-12-23)."""
    import handoff_lease as L
    head, found = L.fields(text), []
    for name in ("Updated", "Lease-until"):
        value = head.get(name, "")
        when = L.parse_stamp(value)
        hand = re.match(r"(20\d\d-\d\d-\d\d)(?:[ T](\d\d:\d\d))?", value)
        if when is None and hand:      # written by hand: "2026-10-28 19:40 (Bangkok)", "... UTC", a date only
            try:
                when = dt.datetime.fromisoformat(value)
            except ValueError:
                when = None
            try:
                when = when if when and when.tzinfo else dt.datetime.fromisoformat(
                    "%s %s" % (hand[1], hand[2] or "23:59")).replace(
                        tzinfo=dt.timezone.utc if "UTC" in value else dt.timezone(dt.timedelta(hours=7)))
            except ValueError:
                continue
        if when:
            found.append(when if when.tzinfo else when.astimezone())
    return max(found, default=None)


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


_MERGES = {}  # repo -> (time read, GitHub PR data); GitHub is asked at most once in ten minutes


def merges(repo):
    """Repository and GitHub PR data for proving a task copy's delivery."""
    read, found = _MERGES.get(str(repo), (0, {}))
    if read and time.time() - read < 600:
        return found
    import handoff_live as HL
    slug = HL.origin_slug(str(repo))
    data = HL.github(str(repo), [slug])[0].get(slug) if slug else None
    found = (repo, data) if data else None
    _MERGES[str(repo)] = (time.time(), found)
    return found


def open_tasks(tasks, merged=None):
    """Task files with work left. A task whose PR merged after its last update is finished: sending it out
    again costs a worker turn that finds nothing (2026-12-23: six tasks). `merged` is what merges() returns."""
    import handoff_lease as L
    import handoff_live as HL
    from handoff_tidy import steps
    copies = {}
    paths = {}
    for path in tasks:
        text = _read(path) if os.path.isfile(path) else ""
        if not text or STOPPED.search(text.split("\n## ", 1)[0]):
            continue
        name = Path(path).stem
        copies[name] = [{"text": text}]
        paths[name] = path
    if not merged:
        return list(paths.values())
    root, info = merged
    when, files = HL._merged_at(info), HL.merged_files(root, copies, info)
    return [paths[name] for name, (copy,) in copies.items()
            if steps(copy["text"]) or not HL.merged_task(L.Task(name, copy["text"]), copy, when, files)]


def snapshot(repo, tasks):
    """Changes when the worker did anything: task files or the repo's HEAD."""
    h = hashlib.sha1()
    for t in tasks:
        h.update(_read(t).encode("utf-8", "replace"))
    for args in (["rev-parse", "HEAD"], ["status", "--porcelain"]):  # Codex cannot commit
        r = subprocess.run(["git", "-C", repo] + args, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        h.update(r.stdout.encode())
    return h.hexdigest()


def _git_output(repo, *args):
    r = subprocess.run(
        ["git", "-C", str(repo)] + list(args),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return r.stdout if r.returncode == 0 else ""


def _truncate_lines(text, budget, label):
    """Clip text at a line boundary so it fits inside `budget` characters."""
    if budget <= 0:
        return "", bool(text)
    if len(text) <= budget:
        return text, False
    marker = "\n[%s truncated: %d chars omitted]" % (label, max(0, len(text) - budget))
    keep = max(0, budget - len(marker))
    if keep <= 0:
        return marker[:budget], True
    cut = text[:keep]
    nl = cut.rfind("\n")
    if nl > keep // 2:
        cut = cut[:nl]
    return cut + "\n[%s truncated: %d chars omitted]" % (label, len(text) - len(cut)), True


def _diff_files_from_text(diff_text):
    files = []
    for line in (diff_text or "").splitlines():
        if line.startswith("+++ b/"):
            name = line[6:].strip()
            if name and name != "/dev/null" and name not in files:
                files.append(name)
    return files


def build_review_brief(repo, task_file, base_ref="origin/main", max_chars=DEFAULT_REVIEW_MAX_CHARS,
                       diff_text=None, changed_files=None):
    """Build a bounded reviewer brief: rules pointers, task file, changed-file list, and diff only."""
    repo_path = Path(repo)
    rel_task = str(task_file).replace("\\", "/")
    task_path = repo_path / task_file if not os.path.isabs(str(task_file)) else Path(task_file)
    task_body = _read(str(task_path)).strip()

    if diff_text is None:
        diff_range = "%s...HEAD" % base_ref
        diff_text = _git_output(repo_path, "diff", diff_range)
        if not diff_text.strip():
            diff_text = _git_output(repo_path, "diff", "HEAD~1..HEAD")
        if changed_files is None:
            names_out = _git_output(repo_path, "diff", "--name-only", diff_range)
            if not names_out.strip():
                names_out = _git_output(repo_path, "diff", "--name-only", "HEAD~1..HEAD")
            changed_files = [ln.strip() for ln in names_out.splitlines() if ln.strip()]
    elif changed_files is None:
        changed_files = _diff_files_from_text(diff_text)

    files_list = list(dict.fromkeys(str(f).replace("\\", "/") for f in (changed_files or []) if str(f).strip()))
    files_block = "\n".join("- %s" % f for f in files_list) if files_list else "- (none)"
    header = (
        "Rules pointers: %s\n"
        "Task file: %s\n"
        "Changed files (%d):\n%s\n"
    ) % (", ".join(RULES_POINTERS), rel_task, len(files_list), files_block)

    cap = max(200, int(max_chars))
    remaining = max(0, cap - len(header) - 48)
    task_budget = min(len(task_body), max(400, remaining // 3))
    clipped_task, task_cut = _truncate_lines(task_body, task_budget, "task")
    task_section = "\n## Task\n%s\n" % (clipped_task or "(missing)")

    diff_budget = max(0, cap - len(header) - len(task_section) - len("\n## Diff\n"))
    clipped_diff, diff_cut = _truncate_lines((diff_text or "").strip(), diff_budget, "diff")
    diff_section = "\n## Diff\n%s" % (clipped_diff or "(empty)")

    text = (header + task_section + diff_section)[:cap]
    return {
        "text": text,
        "chars": len(text),
        "max_chars": cap,
        "truncated": bool(task_cut or diff_cut),
        "files": files_list,
        "task_file": rel_task,
    }
