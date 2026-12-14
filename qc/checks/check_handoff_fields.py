"""Task files are written by the program: no hand-made header field or status gets through (user 2026-12-11).

AIs rewrote generated lines and added fields of their own, and the next AI misread them. This plays, on a temporary
git repo with a fake origin/main, what `handoff.py sync` writes (header, File status rows from git, the AI's own
words kept), what the validator refuses (unknown, duplicated, malformed field or status), that untouched old files
never fail, and that `board --brief` stays within 5 lines on fake board data (no network). It then validates the
task files this real branch changed.
"""
import datetime
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Task files: program writes header and file table; a bad field or status on this branch is refused"
SLOW = False

OLD = "# old\n\nOwner: x\nStatus: working on it\nTree: somewhere\n"
TASK = ("# t\n\nOwner: claude:A\nStatus: doing\nUpdated: 2026-12-11 00:00 +0700\nBranch: \nLast commit: \n\n"
        "## File status\nBaseline: <sha>\n\n| File | Change | State | Verification | Commit |\n"
        "| --- | --- | --- | --- | --- |\n| `kept.py` | my words, a \\| b | pending | check_x ok | uncommitted |\n"
        "| `ghost.py` | never made | pending | not run | uncommitted |\nnote under the table\n\n## Next\n1. step\n")


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import handoff
    import handoff_fields as HF
    _validator(t, HF, handoff)
    with tempfile.TemporaryDirectory(prefix="qc_fields_") as tmp:
        _sync(t, HF, handoff, Path(tmp))
    _brief(t)
    bad = HF.branch_problems(F.CODE)
    t.ok(not bad, "task files changed on this branch have a clean header", "; ".join(bad or []))


def _validator(t, HF, handoff):
    good = "# t\n\n<!-- note -->\nOwner: a\nStatus: done\nUpdated: 2026-12-11 00:00 +0700\nLast commit: abcdef12\n\n## Goal\nMood: free text\n"
    t.eq(HF.problems(good), [], "a correct header passes; text under a section is free")
    t.eq(HF.problems(good.replace("2026-12-11 00:00 +0700", "-").replace("abcdef12", "-")), [], '"-" means none')
    for label, old, new, want in (
            ("unknown field", "Owner: a", "Owner: a\nMood: fine", "unknown header field"),
            ("duplicated field", "Owner: a", "Owner: a\nOwner: b", "duplicated header field"),
            ("malformed line", "Owner: a", "**Owner:** a", "malformed header line"),
            ("unknown status", "Status: done", "Status: complete", "bad Status value"),
            ("status with a remark", "Status: done", "Status: done (pilot)", "bad Status value"),
            ("dash as status", "Status: done", "Status: -", "bad Status value"),
            ("made-up time", "2026-12-11 00:00 +0700", "just now", "bad Updated value"),
            ("words as a commit", "abcdef12", "this checkpoint", "bad Last commit value")):
        got = HF.problems(good.replace(old, new))
        t.ok(any(want in g for g in got), "refused: %s" % label, repr(got))
    keep = (handoff.TASKS,)
    with tempfile.TemporaryDirectory() as tmp:
        handoff.TASKS = Path(tmp)
        handoff.cmd_new("probe", "Probe")
        made = (Path(tmp) / "probe.md").read_text(encoding="utf-8")
        handoff.TASKS = keep[0]
    t.eq(HF.problems(made), [], "a new task file is valid as the program makes it")


def _git(root, *args):
    subprocess.run(["git", "-c", "user.name=qc", "-c", "user.email=qc@localhost", "-c", "core.autocrlf=false"] + list(args),
                   cwd=str(root), capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _put(root, name, text):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def _sync(t, HF, handoff, root):
    _git(root, "init", "-q", "-b", "main")
    for name, text in (("kept.py", "1\n"), ("gone.py", "2\n"), ("handoff/tasks/old.md", OLD)):
        _put(root, name, text)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "base")
    _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(root, "checkout", "-qb", "claude/t")
    _put(root, "kept.py", "changed\n")
    (root / "gone.py").unlink()
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "work")
    sha = subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], cwd=str(root), capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
    _put(root, "new.py", "3\n")
    _put(root, "reports/x.json", "{}\n")
    _put(root, "handoff/tasks/t.md", TASK)

    now = datetime.datetime(2026, 12, 11, 9, 30).astimezone()
    path = root / "handoff" / "tasks" / "t.md"
    text, gone = HF.sync(root, path, now)
    head = HF.L.fields(text)
    t.eq((head.get("Branch"), head.get("Last commit"), head.get("Updated")), ("claude/t", sha, HF.L.stamp(now)),
         "sync writes Branch, Last commit and Updated from git and the clock")
    t.eq((head.get("Owner"), head.get("Status"), head.get("Lease-until")), ("claude:A", "doing", ""),
         "sync keeps Owner and Status and adds the missing lines")
    t.contains(text, "| `kept.py` | my words, a \\| b | modified | check_x ok | %s |" % sha, "the AI's two cells survive; State and Commit come from git")
    t.contains(text, "| `gone.py` | - | deleted | not run | %s |" % sha, "a deletion gets its own row")
    t.contains(text, "| `new.py` | - | added | not run | uncommitted |", "an untracked file is added and uncommitted")
    t.ok("reports/x.json" not in text and "| `handoff/tasks/t.md`" not in text, "QC reports and the task file itself get no row", text)
    t.ok("ghost.py` |" not in text and gone == ["ghost.py"], "a hand-made row git does not know is dropped and reported", repr(gone))
    t.contains(text, "note under the table", "other lines the AI wrote in the section stay")
    t.ok(text.endswith("## Next\n1. step\n"), "the following sections are untouched", text[-80:])
    path.write_bytes(text.encode("utf-8"))
    t.eq(HF.sync(root, path, now)[0], text, "running sync twice changes nothing")

    got = HF.branch_problems(root)
    t.eq(got, [], "an old file with a bad header that the branch did not touch does not fail")
    _put(root, "handoff/tasks/old.md", OLD + "\n")
    _put(root, "handoff/tasks/old.md", OLD + "more\n")
    got = HF.branch_problems(root)
    t.ok(any(g.startswith("old.md: unknown header field 'Tree'") for g in got), "once the branch changes it, it fails", repr(got))

    keep = (handoff.ROOT, handoff.TASKS, handoff._truth)
    handoff.ROOT, handoff.TASKS = root, root / "handoff" / "tasks"
    handoff._truth = lambda task_path, agent, at: HF.L.Task(task_path.stem, task_path.read_text(encoding="utf-8"))
    try:
        _put(root, "later.py", "4\n")
        handoff.main(["renew", "t", "--agent", "claude:A"])
        t.contains(path.read_text(encoding="utf-8"), "| `later.py` | - | added |", "renew (every step) refreshes the table by itself")
        _git(root, "checkout", "-qb", "claude/other")
        before = path.read_bytes()
        try:
            handoff.main(["sync", "t"])
            code = ""
        except SystemExit as e:
            code = str(e.code)
        t.ok("not synced" in code and path.read_bytes() == before, "sync on another branch's checkout writes nothing", code)
    finally:
        handoff.ROOT, handoff.TASKS, handoff._truth = keep


def _brief(t):
    import handoff_live as HL
    now = datetime.datetime(2026, 12, 11, 9, 30).astimezone()
    pr = lambda n: {"number": n, "title": "x" * 300, "headRefName": "b%d" % n, "headRefOid": "a" * 40,     # noqa: E731
                    "commits": {"nodes": [{"commit": {"statusCheckRollup": {"contexts": {"nodes": [
                        {"name": "full-qc", "conclusion": "FAILURE"}]}}}}]}}
    lease = "# t\n\nOwner: claude:A\nLease-until: %s\nStatus: doing\n" % HL.L.stamp(now + datetime.timedelta(minutes=30))
    data = {"now": now, "repos": ["o/main-repo"], "fetch_error": "offline", "github_error": "",
            "github": {"o/main-repo": {"open": {"nodes": [pr(n) for n in range(40)]}}},
            "copies": {"task-%02d" % n: [{"text": lease, "source": "main", "branch": ""}] for n in range(30)},
            "unpushed": [], "ais": ["claude | unknown | quota unknown",
                                    "codex | limited until 2026-12-11 19:09 +0700 | 5h 94% (reset 04:01), week 1% (reset 19:09), age 1h [LOW <3%]",
                                    "agy:x | pool | week 50%"]}
    out = HL.brief(data).splitlines()
    t.ok(len(out) <= 5 and max(map(len, out)) <= 200, "40 red PRs, 30 tasks and a warning still fit 5 short lines", repr(out))
    text = "\n".join(out)
    for need in ("running 30: task-00 (claude)", "+27 more", "red: PR 0", "codex 5h 94% week 1% LOW limited", "claude quota ?", "git fetch failed"):
        t.contains(text, need, "brief says %r" % need)
    data["github_error"], data["fetch_error"] = "no network", ""
    t.contains(HL.brief(data), "red: unknown", "GitHub not read: red is unknown, never 'nothing'")
