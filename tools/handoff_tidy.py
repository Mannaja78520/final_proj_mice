"""Close finished task files with proof: list tasks whose PR merged, and move the outcome to one archive line.

    python tools/handoff.py tidy                          list merged tasks that still have an open file
    python tools/handoff.py tidy --close a b --left "x"   archive and remove these files (commit it on your branch)

WHY (user 2026-12-23): 27 merged tasks still had an open file. AI Watch sent six of them out again and a
worker spent its turn finding out that nothing was left. A merged PR does not prove that every step was done,
so the list shows the next step that was written down, and a person or an AI decides. --close refuses a task
without a merged PR, unless --why names the reason.
"""
import argparse
import datetime
import json
import pathlib
import re

import handoff_lease as L

ARCHIVE = "docs/archive/tasks_done.md"
HEAD = """# Closed tasks

One line for each task file that was closed. Written by `python tools/handoff.py tidy --close`. The full task
file stays in the git history: `git log --diff-filter=D -- handoff/tasks/<task>.md`.

| Closed | Task | Proof | Left over |
|---|---|---|---|
"""
ROW = re.compile(r"^\| (\d{4}-\d\d-\d\d \d\d:\d\d [+-]\d{4}) \| `([^`]+)` \|", re.M)
EMPTY_STEP = re.compile(r"^(?:\d+\.|-)?\s*(?:<.*>|none\b.*|nothing\b.*)?$", re.I)


def closed(text):
    """{task: time it was closed, in seconds} from the archive text."""
    out = {}
    for stamp, name in ROW.findall(text or ""):
        out[name] = max(out.get(name, 0), int(L.parse_stamp(stamp).timestamp()))
    return out


def steps(text):
    """The written next steps, without the template's placeholder and "nothing"."""
    part = re.search(r"^## Next[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    lines = [x.strip() for x in (part.group(1) if part else "").splitlines()]
    return [x for x in lines if not EMPTY_STEP.match(x)]


def merged_pr(root, branch, run):
    """(number, merge time) of the newest merged PR of a branch, or None. An open PR means live work."""
    if not branch or branch in ("main", "master"):
        return None
    rc, out, err = run(["gh", "pr", "list", "--state", "all", "--head", branch, "--json", "number,state,mergedAt"], root)
    if rc:
        raise RuntimeError("GitHub not read: %s" % (err or out)[-200:])
    prs = json.loads(out or "[]")
    done = [p for p in prs if p["state"] == "MERGED"]
    if not done or any(p["state"] == "OPEN" for p in prs):
        return None
    best = max(done, key=lambda p: p["mergedAt"])
    return best["number"], datetime.datetime.fromisoformat(best["mergedAt"].replace("Z", "+00:00"))


def finished(task, pr, now):
    """True when the file was not touched after the merge and nobody holds it."""
    updated = L.parse_stamp(task.f.get("Updated", ""))
    return bool(pr) and not task.live(now) and updated is not None and updated <= pr[1]


def held_elsewhere(root, names, now):
    """{task: who holds it} from every branch and checkout, not only the file in this one."""
    import handoff_live as live                              # it imports this module
    from limitwatch import owner_proof
    copies, main, held = live.task_copies(root, now, live.refs(root, now)), live.main_worktree(root), {}
    for name in names:
        task = L.Task(name, live.newest(copies[name])["text"]) if copies.get(name) else None
        if task and task.live(now):
            held[name] = "a live lease (%s)" % task.owner
        elif owner_proof.running(main, name):
            held[name] = "a worker that still runs"
    return held


def cell(text):
    return " ".join(str(text).replace("|", "/").split())


def main(argv, root, run, now=None):
    root = pathlib.Path(root)
    now = now or datetime.datetime.now().astimezone()
    p = argparse.ArgumentParser(prog="handoff.py tidy")
    p.add_argument("--close", nargs="+", default=[])
    p.add_argument("--left", default="", help="what is still open and where it continues")
    p.add_argument("--why", default="", help="proof for a task without a merged PR of its own")
    a = p.parse_args(argv)
    folder = root / "handoff" / "tasks"
    if not a.close:
        for f in sorted(folder.glob("*.md")):
            task = L.Task(f.stem, f.read_text(encoding="utf-8"))
            pr = merged_pr(root, task.branch, run)
            if finished(task, pr, now):
                print("%s | PR %d | next: %s" % (task.name, pr[0], "; ".join(steps(task.text))[:160] or "nothing written"))
        return 0
    rows, files, held = [], [], held_elsewhere(root, a.close, now)
    for name in a.close:                                    # check them all before the first change
        f = folder / (name + ".md")
        task = L.Task(name, f.read_text(encoding="utf-8")) if f.is_file() else None
        pr = merged_pr(root, task.branch, run) if task and not a.why else None
        if name in held or (task and task.live(now)):
            raise SystemExit("not closed: %s has %s" % (name, held.get(name) or "a live lease (%s)" % task.owner))
        if not a.why and not (task and finished(task, pr, now)):
            raise SystemExit("not closed: %s has no merged PR after its last update; name the proof with --why" % name)
        proof = a.why or "PR %d merged %s" % (pr[0], pr[1].astimezone(now.tzinfo).strftime("%Y-%m-%d"))
        left = a.left or (task and "; ".join(steps(task.text))) or "nothing"
        rows.append("| %s | `%s` | %s | %s |\n" % (now.strftime("%Y-%m-%d %H:%M %z"), name, cell(proof), cell(left)))
        files += [f] if task else []
    book = root / ARCHIVE
    book.parent.mkdir(parents=True, exist_ok=True)
    old = book.read_text(encoding="utf-8") if book.is_file() else HEAD
    book.write_bytes((old + "".join(rows)).encode("utf-8"))
    for f in files:
        f.unlink()
    print("closed %d task(s); commit %s with the removed files" % (len(rows), ARCHIVE))
    return 0
