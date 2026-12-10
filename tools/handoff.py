"""Open work for any AI: one file per task in handoff/tasks/ (see HANDOFF.md).

    python tools/handoff.py list                 open tasks, owner, last update
    python tools/handoff.py new <name> "<title>" make handoff/tasks/<name>.md from the template
    python tools/handoff.py take <name> <agent>  write your agent id as Owner, stamp Updated
    python tools/handoff.py done <name>          delete the file (do it in the merging PR)
    python tools/handoff.py queue <name> [simple|hard]   let the watchdog start it on a free AI by itself (Queue: auto, Tier:)
    python tools/handoff.py check <name> --agent A [--seen SHA]   RESUME RULE: STOP / HANDS_OFF / NEWER_HEAD / CONTINUE / CLAIM
    python tools/handoff.py claim <name> --agent A [--conversation ID] [--minutes N] [--push]   take a free or expired task
    python tools/handoff.py renew <name> --agent A [--minutes N]   extend your lease (every step)
    python tools/handoff.py release <name> --agent A [--done]      give it back; --done only after the commit is on origin
    python tools/handoff.py board [--all]         LIVE status of every repo, PR, CI and lease, read now (run before reporting or taking work)
    python tools/handoff.py board add|remove <owner/repo>   put a repo on the board or hide it (config/board_repos.json)
    Leases and the resume rule: tools/handoff_lease.py. Live board: tools/handoff_live.py.

WHY one file per task (user 2026-10-21): one shared handoff got conflicting
edits when several agents worked at once, and a new AI spent its first turns
working out which of five places was current. Plain Markdown, no task names or
AI names in here: the fields come from handoff/TEMPLATE.md, so adding a field
there needs no change to this script.
"""
import datetime
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TASKS = ROOT / "handoff" / "tasks"
TEMPLATE = ROOT / "handoff" / "TEMPLATE.md"
FIELD = re.compile(r"^([A-Z][A-Za-z ]*):[ \t]*(.*)$", re.M)



def _shown(path):
    """The path as printed: relative to the repo, or whole when it is on
    another drive (Windows: relpath C: -> E: raises; QC's temp dir is on C:)."""
    try:
        return os.path.relpath(path, ROOT)
    except ValueError:
        return str(path)

def fields(text):
    """Every 'Name: value' line before the first section heading."""
    return dict(FIELD.findall(text.split("\n## ", 1)[0]))


def now():
    return datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %z")


def set_field(text, name, value):
    # Edits only the header line, so the rest of the file stays as its owner wrote it.
    line = ("%s: %s" % (name, value)).rstrip()
    return re.sub(r"^%s:.*$" % re.escape(name), lambda m: line, text, count=1, flags=re.M)


def write(path, text):
    path.write_bytes(text.encode("utf-8"))   # LF on Windows too (CLAUDE.md)


def task_path(name):
    return TASKS / (name if name.endswith(".md") else name + ".md")


def cmd_list():
    files = sorted(TASKS.glob("*.md"))
    for f in files:
        text = f.read_text(encoding="utf-8")
        meta = fields(text)
        title = text.splitlines()[0].lstrip("# ").strip() if text else f.stem
        owner = meta.get("Owner", "").strip() or "free"
        print("%-24s %-22s %-24s %s" % (f.stem, owner, meta.get("Updated", "").strip(), title))
    if not files:
        print("no open task files in handoff/tasks/")
    # Branches carry their own task files until they merge; show them so nobody doubles up.
    out = subprocess.run(["git", "branch", "-r", "--no-merged", "origin/main"], cwd=ROOT,
                         capture_output=True, text=True)
    branches = [b.strip() for b in out.stdout.splitlines() if "->" not in b]
    if branches:
        print("\nunmerged branches (open PRs may own work too):")
        for b in branches:
            print("  " + b)


def cmd_new(name, title):
    path = task_path(name)
    if path.exists():
        sys.exit("%s already exists - take it or pick another name" % _shown(path))
    text = TEMPLATE.read_text(encoding="utf-8")
    text = re.sub(r"^# .*$", "# " + title, text, count=1, flags=re.M)
    text = set_field(text, "Owner", "")
    text = set_field(text, "Updated", now())
    TASKS.mkdir(parents=True, exist_ok=True)
    write(path, text)
    print("made", _shown(path))


def cmd_take(name, agent):
    path = task_path(name)
    text = path.read_text(encoding="utf-8")
    text = set_field(set_field(text, "Owner", agent), "Updated", now())
    write(path, text)
    print("%s owned by %s" % (_shown(path), agent))


def cmd_queue(name, tier="simple"):
    """Queue: auto = the watchdog (tools/ai_watch.py auto-dispatch) starts it on the next free AI.

    Explicit, because handoff/tasks/ holds ~90 old unfinished files (2026-12-03) that
    nobody wants restarted; only queued tasks are started without a person.
    """
    if tier not in ("simple", "hard"):
        sys.exit("tier must be simple or hard")
    path = task_path(name)
    text = path.read_text(encoding="utf-8")
    text = set_field(set_field(set_field(text, "Queue", "auto"), "Tier", tier), "Updated", now())
    write(path, text)
    print("%s queued (%s): the next free AI starts it" % (_shown(path), tier))


def cmd_done(name):
    path = task_path(name)
    path.unlink()
    print("removed", _shown(path), "- commit it with the work that finished it")




def _lease():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import handoff_lease
    return handoff_lease


def _live():
    _lease()                                                          # puts tools/ on the path
    import handoff_live
    return handoff_live


def _truth(path, agent, now):
    """The task as it stands NOW anywhere (other branches and checkouts too), not only in this checkout."""
    L = _lease()
    local = path.read_text(encoding="utf-8")
    return L.Task(path.stem, _live().truth(ROOT, path.stem, agent, now) or local)


def board_cmd(argv):
    live = _live()
    now = datetime.datetime.now().astimezone()
    if argv[:1] in (["add"], ["remove"]) and len(argv) == 2:
        name = live.edit_repos(ROOT, argv[1], remove=argv[0] == "remove")
        print("%s %s - commit %s" % (name, "hidden from the board" if argv[0] == "remove" else "added to the board", live.CONFIG))
    elif argv in ([], ["--all"]):
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")                   # a Thai title on an old console must not crash it
        print(live.render(live.collect(ROOT, now), show_all=bool(argv)))
    else:
        sys.exit("board [--all] | board add <owner/repo> | board remove <owner/repo>")


def _git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True)


def _branch_head(branch):
    return _git("rev-parse", "origin/" + branch).stdout.strip() or None


def task_lease(path):
    return fields(path.read_text(encoding="utf-8")).get("Lease-until", "")


def lease_cmd(argv):
    """check | claim | renew | release: thin shell over tools/handoff_lease.py (the logic lives there)."""
    import argparse
    L = _lease()
    ap = argparse.ArgumentParser(prog="handoff.py")
    ap.add_argument("act", choices=["check", "claim", "renew", "release"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--agent", default=os.environ.get("MICE_AGENT", ""))
    ap.add_argument("--seen", default="")
    ap.add_argument("--conversation", default="")
    ap.add_argument("--minutes", type=int, default=L.LEASE_MIN)
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--done", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.datetime.now().astimezone()
    if not a.name or not a.agent:
        sys.exit("needs <name> and --agent (or MICE_AGENT)")
    path = task_path(a.name)
    task = _truth(path, a.agent, now)
    done = L.on_origin(task.last_commit, task.branch) if task.status == "done" else None
    if a.act == "check":
        code, why = task.verdict(a.agent, now, a.seen, _branch_head(task.branch), done)
        print(code, "-", why)
        sys.exit(0 if code in ("CONTINUE", "CLAIM") else 3)
    if a.act == "claim":
        code, why = task.verdict(a.agent, now, a.seen, _branch_head(task.branch), done)
        if code not in ("CLAIM", "CONTINUE"):
            sys.exit("not claimed: %s - %s" % (code, why))
        lock = ROOT / ".local" / "handoff_locks" / (path.stem + ".lock")        # one claimer at a time on this PC
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            sys.exit("not claimed: another claim of %s is in progress right now" % path.stem)
        try:
            old = path.read_text(encoding="utf-8")
            write(path, L.claim(task.text, a.agent, now, a.conversation, a.minutes))
            if a.push:
                _git("add", str(path))
                _git("commit", "-m", "claim %s for %s" % (path.stem, a.agent))
                if _git("push").returncode != 0:                              # lost the race on the remote: undo, back off
                    _git("reset", "--soft", "HEAD~1")
                    write(path, old)
                    sys.exit("not claimed: the push was refused (someone else wrote first); git fetch and run check again")
        finally:
            os.close(fd)
            lock.unlink()
        print("%s claimed by %s until %s" % (path.stem, a.agent, task_lease(path)))
        return
    if task.owner and task.owner != a.agent:
        sys.exit("%s is owned by %s, not %s" % (path.stem, task.owner, a.agent))
    local = L.Task(path.stem, path.read_text(encoding="utf-8"))
    if local.owner and local.owner != a.agent:
        sys.exit("%s is owned by %s, not %s" % (path.stem, local.owner, a.agent))
    if a.act == "renew":
        write(path, L.claim(local.text, a.agent, now, local.f.get("Conversation", ""), a.minutes))
        print("%s renewed until %s" % (path.stem, task_lease(path)))
    else:
        write(path, L.release(local.text, now, a.done))
        print("%s released%s" % (path.stem, " (done)" if a.done else ""))


def main(argv):
    usage = __doc__.split("\n\n", 2)[1]
    if not argv:
        sys.exit(usage)
    if argv[0] == "board":
        return board_cmd(argv[1:])
    if argv[0] in ("check", "claim", "renew", "release"):
        return lease_cmd(argv)
    act, rest = argv[0], argv[1:]
    if act == "list" and not rest:
        cmd_list()
    elif act == "new" and len(rest) == 2:
        cmd_new(*rest)
    elif act == "take" and len(rest) == 2:
        cmd_take(*rest)
    elif act == "queue" and len(rest) in (1, 2):
        cmd_queue(*rest)
    elif act == "done" and len(rest) == 1:
        cmd_done(*rest)
    else:
        sys.exit(usage)


if __name__ == "__main__":
    main(sys.argv[1:])
