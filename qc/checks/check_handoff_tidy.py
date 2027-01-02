"""Finished tasks are closed with proof and never sent out again (user 2026-12-23).

Uses a temporary folder and a fake `gh`: no network and no real task file is touched.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "Merged tasks: listed with their next step, closed only with proof, never sent to an AI again"
SLOW = False

NOW = dt.datetime(2026, 12, 23, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
TASK = "# t\n\nOwner: %s\nLease-until: %s\nStatus: doing\nUpdated: %s\nBranch: b/%s\n\n## Next\n1. %s\n\n## Blocked\n- nothing\n"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import handoff_live as HL
    import handoff_tidy as tidy
    from limitwatch import brief

    prs = {"b/old": [{"number": 7, "state": "MERGED", "mergedAt": "2026-12-20T01:00:00Z"}],
           "b/again": [{"number": 8, "state": "MERGED", "mergedAt": "2026-12-20T01:00:00Z"}],
           "b/busy": [{"number": 9, "state": "MERGED", "mergedAt": "2026-12-22T01:00:00Z"}],
           "b/reopened": [{"number": 10, "state": "MERGED", "mergedAt": "2026-12-22T01:00:00Z"},
                          {"number": 11, "state": "OPEN", "mergedAt": None}]}
    for branch, entries in prs.items():
        for pr in entries:
            pr.update(headRefName=branch, headRefOid="head", baseRefName="main",
                      isCrossRepository=False, mergeCommit={"oid": "squash"})

    def gh(cmd, cwd):
        if cmd[:2] == ["git", "diff"]:
            return 0, "handoff/tasks/old.md\n", ""
        if cmd[:2] == ["git", "show"]:
            return 0, TASK % ("", "", "2026-12-19 10:00 +0700", "old", "test on the robot"), ""
        return 0, json.dumps(prs.get(cmd[cmd.index("--head") + 1], [])), ""

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        git0 = lambda *a: subprocess.run(["git"] + list(a), cwd=d, check=True, capture_output=True,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        git0("init", "-q", "-b", "main")
        git0("config", "user.email", "qc@example.invalid")
        git0("config", "user.name", "qc")
        folder = root / "handoff" / "tasks"
        folder.mkdir(parents=True)

        def put(name, updated, step="test on the robot", owner="", lease=""):
            (folder / (name + ".md")).write_text(TASK % (owner, lease, updated, name, step), encoding="utf-8")

        def commit_old():
            git0("add", "handoff/tasks/old.md")
            git0("commit", "--allow-empty", "-qm", "old")

        put("old", "2026-12-19 10:00 +0700")
        commit_old()
        put("again", "2026-12-21 10:00 +0700")                     # written after the merge: new work
        put("busy", "2026-12-21 10:00 +0700", owner="claude", lease="2026-12-23 12:30 +0700")
        put("reopened", "2026-12-21 10:00 +0700")
        put("fresh", "2026-12-21 10:00 +0700")

        def close(*argv):
            try:
                return tidy.main(list(argv), root, gh, NOW)
            except SystemExit as e:
                return str(e.code)

        for name, why in (("again", "updated after the merge"), ("reopened", "a second PR is open"), ("fresh", "no merged PR")):
            t.contains(str(close("--close", name)), "not closed", "tidy refuses a task: " + why)
        t.contains(str(close("--close", "busy", "--why", "x")), "live lease", "tidy never closes a task somebody works on")
        paused = folder / "paused.md"
        paused.write_text(TASK.replace("Status: doing", "Status: doing\nQueue: paused") %
                          ("", "", "2026-12-19 10:00 +0700", "paused", "nothing"), encoding="utf-8")
        t.contains(close("--close", "paused", "--why", "x"), "paused queue", "tidy honors a pause even with explicit proof")
        put("nostamp", "")
        t.ok(not tidy.finished(tidy.L.Task("nostamp", (folder / "nostamp.md").read_text(encoding="utf-8")),
                               (7, NOW), NOW), "a task without an Updated stamp is not finished", "")
        (folder / "nostamp.md").unlink()
        t.contains(str(close("--close", "old", "fresh")), "not closed", "one refused task stops the whole command")
        t.ok((folder / "old.md").is_file() and not (root / tidy.ARCHIVE).exists(), "a refused command changes nothing")

        t.contains(close("--close", "old"), "has next steps", "ancillary delivery must have a next owner")
        import contextlib, io
        buf = io.StringIO()
        with patch.object(HL, "origin_slug", return_value="o/r"), patch.object(HL, "fetch", return_value="") as fetched, \
             contextlib.redirect_stdout(buf):
            t.eq(close(), 0, "tidy listing runs cleanly")
        t.ok(fetched.called and "old | PR 7" in buf.getvalue() and "again | PR" not in buf.getvalue(),
             "tidy listing fetches first and shows only exact merged tasks", buf.getvalue())
        put("old", "2026-12-19 10:00 +0700", step="new work with same Updated stamp")
        commit_old()
        t.contains(close("--close", "old", "--left", "robot queue"), "no exact merged copy", "a matching timestamp cannot replace file proof")
        put("old", "2026-12-19 10:00 +0700")
        commit_old()
        newer = {"text": TASK % ("", "", "2026-12-21 10:00 +0700", "old", "new work")}
        with patch.object(HL, "task_copies", return_value={"old": [newer]}):
            t.contains(close("--close", "old", "--left", "robot queue"), "another copy", "tidy retains a newer checkout copy")
        t.eq(close("--close", "old", "--left", "robot queue"), 0, "tidy closes a merged task with an explicit continuation")
        book = (root / tidy.ARCHIVE).read_text(encoding="utf-8")
        t.ok(not (folder / "old.md").exists() and "| `old` | PR 7 head head merged as squash | robot queue |" in book,
             "the archive keeps the proof and the step that was still written down", book[-200:])
        t.eq(close("--close", "gone", "--why", "delivered by PR 12", "--left", "nothing"), 0,
             "a task that lives only on another branch can be closed with a named proof")
        t.eq(close("--close", "gone", "--why", "delivered by PR 12"), 0, "repeated close is idempotent")
        t.eq((root / tidy.ARCHIVE).read_text(encoding="utf-8").count("| `gone` |"), 1, "one archive row per close")
        t.eq(sorted(tidy.closed((root / tidy.ARCHIVE).read_text(encoding="utf-8"))), ["gone", "old"], "closed() reads both rows back")

        t.eq(tidy.steps(TASK % ("", "", "", "x", "<the next concrete step>")), [], "the template's placeholder is not a step")

        put("old", "2026-12-19 10:00 +0700")
        files = [str(folder / (n + ".md")) for n in ("old", "again", "fresh")]
        info = {"merged": {"nodes": [p[0] for p in prs.values()]}}
        with (patch.object(HL, "merged_task_paths", return_value={"handoff/tasks/old.md"}),
              patch.object(HL, "_blobs", return_value={"squash:handoff/tasks/old.md": (folder / "old.md").read_text()})):
            t.eq(len(brief.open_tasks(files, (root, info))), 3, "the brief retains an exact merged copy with next steps")
        put("old", "2026-12-19 10:00 +0700", step="nothing")
        with (patch.object(HL, "merged_task_paths", return_value={"handoff/tasks/old.md"}),
              patch.object(HL, "_blobs", return_value={"squash:handoff/tasks/old.md": (folder / "old.md").read_text()})):
            t.eq([Path(p).stem for p in brief.open_tasks(files, (root, info))], ["again", "fresh"],
                 "the brief drops only a proven merged copy without follow-up steps")
        t.eq(len(brief.open_tasks(files)), 3, "without GitHub evidence no task is hidden")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        git = lambda *a: subprocess.run(["git"] + list(a), cwd=d, check=True, capture_output=True,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        git("init", "-q", "-b", "main")
        git("config", "user.email", "qc@example.invalid")
        git("config", "user.name", "qc")
        book = root / tidy.ARCHIVE
        book.parent.mkdir(parents=True)
        later = (dt.datetime.now().astimezone() + dt.timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M %z")
        book.write_text(tidy.HEAD + "| %s | `lost` | x | y |\n" % later, encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "a")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        git("checkout", "-qb", "side")
        (root / "handoff" / "tasks").mkdir(parents=True)
        for name in ("lost", "kept"):
            (root / "handoff" / "tasks" / (name + ".md")).write_text(TASK % ("", "", "2026-12-01 10:00 +0700", name, "s"), encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "b")
        now = dt.datetime.now().astimezone()
        copies = HL.task_copies(root, now, HL.refs(root, now))
        names = {n for n, c in copies.items() if any(not x["source"].startswith("checkout") for x in c)}
        t.eq(names, {"kept"}, "a branch-only task closed in the archive does not come back on the board")

        # Held on a branch only: this checkout has no file, so only the other copies can tell.
        soon = (now + dt.timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M %z")
        kept = root / "handoff" / "tasks" / "kept.md"
        kept.write_text(TASK % ("codex", soon, now.strftime("%Y-%m-%d %H:%M %z"), "kept", "s"), encoding="utf-8")
        git("commit", "-qam", "c")
        git("checkout", "-q", "main")
        try:
            tidy.main(["--close", "kept", "--why", "x"], root, gh, now)
            got = "closed"
        except SystemExit as e:
            got = str(e.code)
        t.contains(got, "live lease (codex)", "a task held on another branch is not closed")

        # Made again on main after it was closed: open work, so the board shows it.
        kept.parent.mkdir(parents=True, exist_ok=True)
        (kept.parent / "lost.md").write_text(TASK % ("", "", "2026-12-01 10:00 +0700", "lost", "s"), encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "d")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        copies = HL.task_copies(root, now, HL.refs(root, now))
        t.ok(any(c["source"] == "main" for c in copies.get("lost", [])), "a task made again on main shows on the board", "")

        lost = kept.parent / "lost.md"
        task = tidy.L.Task("lost", lost.read_text(encoding="utf-8"))
        changed_head = git("rev-parse", "HEAD").stdout.decode().strip()
        t.ok(tidy.delivered_file(root, task, (7, NOW, "head", changed_head), HL.run),
             "a matching task changed by the delivered commit passes closeout proof")
        (root / "unrelated.txt").write_text("different project\n")
        git("add", "unrelated.txt")
        git("commit", "-qm", "unrelated")
        inherited_head = git("rev-parse", "HEAD").stdout.decode().strip()
        t.ok(not tidy.delivered_file(root, task, (7, NOW, "head", inherited_head), HL.run),
             "a matching task inherited by an unrelated commit fails closeout proof")

        checkout = root / "older-copy"
        git("worktree", "add", "-qb", "older-copy", str(checkout))
        other = checkout / lost.relative_to(root)
        other.write_text(task.text + "\nUncommitted owner evidence.\n", encoding="utf-8")
        aged = now.timestamp() - 2 * 86400
        os.utime(other, (aged, aged))
        copies = HL.task_copies(root, now, [])
        t.ok(all(c.get("worktree") != str(checkout) for c in copies.get("lost", [])),
             "the live board still uses its age cutoff")
        with patch.object(HL, "refs", return_value=[]):
            try:
                tidy.main(["--close", "lost", "--why", "x"], root, gh, now)
                got = "closed"
            except SystemExit as e:
                got = str(e.code)
            t.contains(got, "uncommitted changes in another checkout", "tidy refuses an aged checkout edit")
            t.ok(lost.is_file() and "Uncommitted owner evidence." in other.read_text(encoding="utf-8"),
                 "refused closeout preserves both task files")
            git("-C", str(checkout), "add", "handoff/tasks/lost.md")
            other.write_text(task.text, encoding="utf-8")
            t.contains(tidy.held_elsewhere(root, ["lost"], now).get("lost", ""), "uncommitted changes",
                       "tidy preserves staged changes even when the file on disk matches HEAD")
            git("-C", str(checkout), "reset", "-q", "HEAD", "--", "handoff/tasks/lost.md")
            other.unlink()
            t.contains(tidy.held_elsewhere(root, ["lost"], now).get("lost", ""), "uncommitted changes in another checkout",
                       "tidy preserves unstaged deletions in another checkout")
            git("-C", str(checkout), "checkout", "-q", "--", "handoff/tasks/lost.md")
            lost.write_text(task.text + "\nStaged in invoking checkout.\n", encoding="utf-8")
            git("add", "handoff/tasks/lost.md")
            lost.write_text(task.text, encoding="utf-8")
            t.contains(tidy.held_elsewhere(root, ["lost"], now).get("lost", ""), "uncommitted changes",
                       "tidy preserves staged changes in the invoking checkout even when disk matches HEAD")
