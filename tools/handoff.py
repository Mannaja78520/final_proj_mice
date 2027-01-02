"""Open work for any AI: one file per task in handoff/tasks/ (see HANDOFF.md).

    python tools/handoff.py list                 open tasks, owner, last update
    python tools/handoff.py new <name> "<title>" make handoff/tasks/<name>.md from the template (also takes --part-of / --after)
    python tools/handoff.py link <name> [--part-of TASK] [--after TASK,TASK]   record what it belongs to / waits for (the board draws the lines)
    python tools/handoff.py take <name> <agent>  write your agent id as Owner, stamp Updated
    python tools/handoff.py eta <name> "<YYYY-MM-DD HH:MM[-HH:MM] | unknown>" --left "<what is left>" --why "<why it is left>"   finish time on the board; a missed one is challenged by another AI
    python tools/handoff.py sync <name>          program writes the header fields and File status rows from git
    python tools/handoff.py done <name>          delete the file (do it in the merging PR)
    python tools/handoff.py tidy [--close <name>... --left "..."]   list merged tasks with an open file; archive and remove them
    python tools/handoff.py queue <name> [simple|normal|hard|architect]   let the watchdog start it on a free AI by itself (Queue: auto, Tier:)
    python tools/handoff.py pause <name>        explicitly pause the task in its own worktree
    python tools/handoff.py check <name> --agent A [--seen SHA]   RESUME RULE: STOP / HANDS_OFF / NEWER_HEAD / CONTINUE / CLAIM
    python tools/handoff.py claim <name> --agent A [--conversation ID] [--minutes N] [--push]   take a free or expired task
    python tools/handoff.py renew <name> --agent A [--minutes N]   extend your lease (every step)
    python tools/handoff.py release <name> --agent A [--done [--way W]]   give it back; --done only after the commit is on origin
    python tools/handoff.py yield <name> --agent A [--reason R] [--failed-way W] [--tier T]   release the lease and queue for another AI; W = what did not work
    python tools/handoff.py fail <name> --agent A --way W --why Y   a try failed: write it down, raise the Tier (tools/escalate.py)
    python tools/handoff.py stronger <name> --agent A --by B --how H   another AI looked at it and found H; two failed tries without it block done and QC
    python tools/handoff.py split <task>           long work: plan once, then each part runs in its own session
    python tools/handoff.py board --brief         at most 5 lines: running, red, quota (for session start)
    python tools/handoff.py board [--all]         LIVE status of every repo, PR, CI and lease, read now (run before reporting or taking work)
    python tools/handoff.py board add|remove <owner/repo>   put a repo on the board or hide it (config/board_repos.json)
    python tools/handoff.py send <task> [--tier simple|normal|hard] [--agent ID] [--dry-run]   start the task on the first free AI
    python tools/handoff.py brief <task> [--max-chars N]   compact task + memory + subsystem checks brief
    Leases and the resume rule: tools/handoff_lease.py. Live board: tools/handoff_live.py.

WHY one file per task (user 2026-10-21): one shared handoff got conflicting
edits when several agents worked at once, and a new AI spent its first turns
working out which of five places was current. Plain Markdown, no task names or
AI names in here: the fields come from handoff/TEMPLATE.md, so adding a field
there needs no change to this script.
"""
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TASKS = ROOT / "handoff" / "tasks"
TEMPLATE = ROOT / "handoff" / "TEMPLATE.md"
FIELD = re.compile(r"^([A-Z][A-Za-z -]*):[ \t]*(.*)$", re.M)
_ensure_watcher = None  # test hook; None -> tools/ai_watch.ensure_running(root=ROOT)


def _maybe_start_watcher():
    """Ensure tools/ai_watch.py is running when AI work starts (idempotent, config-controlled)."""
    if os.environ.get("MICE_NO_AUTO_WATCH") == "1":
        return False
    if _ensure_watcher is not None:
        return bool(_ensure_watcher(ROOT))
    if not (ROOT / "config" / "ai_watch.json").is_file():
        return False
    _lease()
    import ai_watch
    return bool(ai_watch.ensure_running(root=ROOT))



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
                         capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    branches = [b.strip() for b in out.stdout.splitlines() if "->" not in b]
    if branches:
        print("\nunmerged branches (open PRs may own work too):")
        for b in branches:
            print("  " + b)


def _join_after(text, more):
    have = [a.strip() for a in fields(text).get("After", "").split(",") if a.strip()]
    return ", ".join(dict.fromkeys(have + list(more)))


def _waits_on(start, goal):
    """True when `start` already waits, directly or not, for `goal` (read from the task files here)."""
    todo, seen = [start], set()
    while todo:
        one = todo.pop()
        if one == goal:
            return True
        if one not in seen and task_path(one).is_file():
            todo += [a.strip() for a in fields(task_path(one).read_text(encoding="utf-8")).get("After", "").split(",") if a.strip()]
        seen.add(one)
    return False


def _link(text, name, part_of=None, after=None):
    """Write the two links the board draws: "Part of `x`." under Goal and the After: header."""
    wanted = [a.strip() for a in (after or "").split(",") if a.strip()]
    for other in wanted + ([part_of] if part_of else []):
        if other == name or not re.fullmatch(r"[\w.-]+", other):
            sys.exit("not a task name to link to: %r" % other)
        if other != part_of and _waits_on(other, name):           # a loop would stop both from ever being started
            sys.exit("refused: %s already waits for %s, so this link would make a circle" % (other, name))
        if not task_path(other).is_file():
            print("note: %s has no task file here (on another branch, or finished): linked by name" % other)
    if wanted:                                                  # added to what it already waits for, never instead
        text = _lease().set_field(text, "After", _join_after(text, wanted))
    if part_of:
        line = "Part of `%s`." % part_of                       # only the Goal section: history elsewhere stays
        text, done = re.subn(r"^(## Goal[ \t]*\r?\n)(.*?)(?=^## |\Z)",
                             lambda m: m.group(1) + line + "\n" + re.sub(r"^Part of `[\w.-]+`\.(?: |\r?\n)", "", m.group(2), flags=re.M),
                             text, count=1, flags=re.M | re.S)
        if not done:
            text = text.rstrip("\n") + "\n\n## Goal\n" + line + "\n"
    return text


def cmd_link(name, part_of=None, after=None):
    path = task_path(name)
    if not re.fullmatch(r"[\w.-]+", name) or not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    if not (part_of or after):
        sys.exit("say --part-of TASK and/or --after TASK,TASK")
    text = _link(path.read_text(encoding="utf-8"), path.stem, part_of, after)
    write(path, text)          # Updated stays: a link must not make an old copy look newer than a live lease
    print("linked", _shown(path))


def cmd_new(name, title, kind="project", tier=None, part_of=None, after=None):
    path = task_path(name)
    if path.exists():
        sys.exit("%s already exists - take it or pick another name" % _shown(path))
    text = TEMPLATE.read_text(encoding="utf-8")
    text = re.sub(r"^# .*$", lambda m: "# " + title, text, count=1, flags=re.M)
    L = _lease()
    import handoff_fields
    for key, value in (("Owner", ""), ("Conversation", ""), ("Lease-until", ""), ("Status", "doing"),
                       ("Waiting-for", ""), ("Updated", now()),
                       ("Branch", handoff_fields.current_branch(ROOT) or "main"), ("Last commit", "-"), ("Plan", "-")):
        text = L.set_field(text, key, value)
    from limitwatch.agents import AgentRegistry
    if kind not in ("project", "rules"):
        sys.exit("kind must be project or rules")
    if tier and tier not in AgentRegistry.load(_live().agents_config_path(ROOT)).tiers:
        sys.exit("assess the task using a configured tier")
    text = L.set_field(text, "Kind", kind)
    if tier:
        text = L.set_field(text, "Tier", tier)
    text = _link(text, path.stem, part_of, after)
    TASKS.mkdir(parents=True, exist_ok=True)
    write(path, text)
    print("made", _shown(path))
    if not (part_of or after):
        print("Part of a bigger task, or must wait for one? Record it: python tools/handoff.py link %s --part-of X --after Y" % path.stem)


def cmd_take(name, agent):
    path = task_path(name)
    if not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    text = path.read_text(encoding="utf-8")
    task = _lease().Task(name, text)
    if task.f.get("Queue") == "paused" or (task.owner and task.owner != agent):
        sys.exit("refused: task paused or owned; use check/claim")
    text = set_field(set_field(text, "Owner", agent), "Updated", now())
    write(path, text)
    print("%s owned by %s" % (_shown(path), agent))


ETA_RANGE_MINUTES = 30          # "far too wide" was two hours (user 2026-12-27)


def _show_challenge(name, text):
    """Print what another AI said about the missed finish time (tools/limitwatch/late_challenge.py)."""
    try:
        from limitwatch.late_challenge import answer_for
        from limitwatch.worktrees import main_worktree
        header = fields(text)
        answer = answer_for(main_worktree(ROOT), name, header.get("ETA", "").strip(), header.get("Late", ""))
        if answer:
            print("CHALLENGE from %s about the missed time %s. Follow it, or write in the task file why it is wrong:\n%s"
                  % (answer["agent"], answer["eta"], answer["text"]))
    except Exception as e:                                                       # noqa: BLE001 - advice never blocks
        _stderr("challenge not read: %s" % e)


def eta_command(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="handoff.py eta")
    ap.add_argument("name")
    ap.add_argument("when")
    ap.add_argument("--left", default="", help="what is still left to do")
    ap.add_argument("--why", default="", help="why that is left; after a missed time also why it was missed")
    a = ap.parse_args(argv)
    return cmd_eta(a.name, a.when, a.why, a.left)


def cmd_eta(name, when, why="", left=""):
    """Write what is left, why, and the expected finish time. A passed time keeps its reason in `Late:`."""
    path = task_path(name)
    if not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    L = _lease()
    sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent / "main_python"))
    import ai_status
    text = path.read_text(encoding="utf-8")
    old, was_left = (fields(text).get(key, "").strip() for key in ("ETA", "Left"))
    when = " ".join(when.split())
    due = ai_status.eta_end(when)
    if when != "unknown" and not due:
        sys.exit('refused: write "YYYY-MM-DD HH:MM", "YYYY-MM-DD HH:MM-HH:MM" or unknown')
    was_due = ai_status.eta_end(old)
    moment = datetime.datetime.now().astimezone().timestamp()
    why, left = " ".join(why.split()), " ".join(left.split())
    if due:
        if len(left) < 10 or len(why) < 10:
            sys.exit("refused: a finish time also says what is left and why: --left \"<what is left>\" --why \"<why it is left>\"")
        if due - ai_status.eta_times(when)[0] > ETA_RANGE_MINUTES * 60:
            sys.exit("refused: the range is wider than %d minutes; give one time, or unknown" % ETA_RANGE_MINUTES)
        if due <= moment:
            sys.exit("refused: %s has already passed" % when)
    if was_due and moment > was_due:
        if not why:
            sys.exit("refused: the ETA %s has passed; add --why \"<why it is not finished>\"" % old)
        reasons = [r for r in (fields(text).get("Late", "").strip(), "missed %s: %s%s" % (
            old, why, " (was left: %s)" % was_left if was_left else "")) if r]
        text = L.set_field(text, "Late", " / ".join(reasons))
    for field, value in (("ETA-why", why), ("Left", left), ("ETA", when), ("Updated", now())):
        if value or field in fields(text):
            text = L.set_field(text, field, value)
    write(path, text)
    print("%s ETA %s" % (_shown(path), when))
    _show_challenge(name, text)


def cmd_queue(name, tier=None):
    """Queue: auto = the watchdog (tools/ai_watch.py auto-dispatch) starts it on the next free AI.

    Explicit, because handoff/tasks/ holds ~90 old unfinished files (2026-12-03) that
    nobody wants restarted; only queued tasks are started without a person.
    """
    L = _lease()
    path = task_path(name)
    if not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    text = path.read_text(encoding="utf-8")
    from limitwatch.agents import AgentRegistry
    from limitwatch.roles import Roles
    tiers = AgentRegistry.load(_live().agents_config_path(ROOT)).tiers
    task = L.Task(name, text)
    if task.waiting:
        sys.exit("not queued: BLOCKED - task is waiting: %s" % (task.waiting_for or "Status blocked"))
    tier = tier or task.f.get("Tier") or Roles().tier(task)
    if tier not in tiers:
        sys.exit("assess this task first: specify an eligible tier: " + ", ".join(tiers))
    import escalate
    tier = escalate.keep_tier(text, tier)
    _need_plan(path.stem, text)
    text = L.set_field(L.set_field(L.set_field(text, "Queue", "auto"), "Tier", tier), "Updated", now())
    # Explicit new work/resume is urgent; automatic handovers retain their priority.
    text = L.set_field(text, "Priority", task.f.get("Priority") or "urgent")
    text = L.set_field(text, "Queue-reason", "explicit queue")
    text = L.set_field(text, "Kind", task.f.get("Kind") or "project")
    text = L.set_field(text, "Branch", _own_branch(path.stem, text))
    write(path, text)
    _maybe_start_watcher()
    print("%s queued (%s): the next free AI starts it" % (_shown(path), tier))


def _named_branch(task):
    """What the file really says; `Task.branch` reads an empty line as main."""
    raw = task.f.get("Branch", "").strip()
    return "" if raw == "-" or raw.startswith("<") else raw


def _own_branch(name, text):
    """The branch of work that is going into the queue. A task written in the main folder says `Branch: main`, and no
    AI may work there: it gets a branch of its own, which AI Watch makes when the work starts."""
    import handoff_fields
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.worktrees import _default_run, branch_known, is_git_repo, is_protected_branch
    L = _lease()
    task = L.Task(name, L.set_field(text, "Queue", "auto"))
    named = _named_branch(task)
    if named and not is_protected_branch(named):
        return named
    git = is_git_repo(ROOT)
    here = handoff_fields.current_branch(ROOT) if git else ""
    if not named and not is_protected_branch(here):
        return here                          # no name in a task folder: the folder's branch holds the work
    if not LeaseDispatcher._never_started(task):
        if not git:
            return named
        sys.exit("refused: %s says Branch: %s, but its work has started and no AI may work on main. "
                 "Write the branch that holds the work in the file" % (name, named or "(nothing)"))
    branch = "claude/" + name
    # another PC may have pushed that branch since the last fetch; without a network the local copy decides
    if git and (branch_known(ROOT, branch)
                or _default_run(["git", "ls-remote", "--exit-code", "--heads", "origin", "refs/heads/" + branch], ROOT)[0] == 0):
        sys.exit("refused: %s has no branch of its own, and %s already exists. Write the right branch in the file" % (name, branch))
    return branch


def _need_plan(name, text):
    """An AI that starts by itself must find a goal and a plan (user 2026-12-23)."""
    import plan_gate
    missing = plan_gate.gap(text)
    if missing:
        sys.exit("refused: %s has %s. First %s" % (name, missing, plan_gate.HOW))


def _warn_plan(text):
    import plan_gate
    missing = plan_gate.gap(text)
    if missing:
        print("PLAN FIRST: this task has %s. Before any code: %s" % (missing, plan_gate.HOW))


def cmd_pause(name):
    """Pause in the task's authoritative worktree, not a stale main copy."""
    path = task_path(name)
    from limitwatch.worktrees import branch_known, is_git_repo
    if is_git_repo(ROOT) and TASKS.resolve() == (ROOT / "handoff/tasks").resolve():
        from limitwatch.agents import AgentRegistry
        from limitwatch.lease_dispatch import LeaseDispatcher
        live = _live()
        now_t = datetime.datetime.now().astimezone()
        registry = AgentRegistry.load(live.agents_config_path(ROOT))
        finder = LeaseDispatcher(registry, None, ROOT, live.load_watch_state(ROOT))
        entries = finder.discover_tasks(now_t, do_fetch=True)
        if finder._unsure_reason:
            sys.exit("pause refused: " + finder._unsure_reason)
        for key, task, copy in entries:
            if key != name:
                continue
            if copy.get("unsure"):
                sys.exit("pause refused: " + copy["unsure"])
            if finder._never_started(task) and not branch_known(ROOT, task.branch) and copy.get("path"):
                target = pathlib.Path(copy["path"])          # queued, no branch yet: pause the queued file itself
            else:
                _, target, _ = finder._resolve_task_target(task, copy)
            if not target:
                sys.exit("pause refused: task worktree unavailable")
            path = target
            break
    if not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    L = _lease()
    text = L.set_field(path.read_text(encoding="utf-8"), "Queue", "paused")
    text = L.set_field(L.set_field(text, "Queue-reason", "explicit user pause"), "Updated", now())
    write(path, text)
    print("paused", name)


def cmd_done(name):
    path = task_path(name)
    if not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    _refuse_failed(path, path.read_text(encoding="utf-8"))
    path.unlink()
    print("removed", _shown(path), "- commit it with the work that finished it")




def _refuse_failed(path, text):
    _lease()
    import escalate
    why = escalate.blocked(text)
    if why:
        sys.exit("not done: %s: %s" % (path.stem, why))


def _credit(text, agent, now):
    """The working AI's own renew or release is the proof that a stronger one took a failed task over."""
    import escalate
    if not escalate.open_tries(text):
        return text
    return escalate.credit(text, agent, _registry(), now)


def _registry():
    from limitwatch.agents import AgentRegistry
    return AgentRegistry.load(_live().agents_config_path(ROOT))


def _lease():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import handoff_lease
    return handoff_lease


def _live():
    _lease()                                                          # puts tools/ on the path
    import handoff_live
    return handoff_live


def _sync(path, now):
    """Rewrite one task's program-owned parts from git (tools/handoff_fields.py)."""
    _lease()
    import handoff_fields
    text, gone = handoff_fields.sync(ROOT, path, now)
    write(path, text)
    return gone, handoff_fields.problems(text)


def cmd_sync(name):
    path = task_path(name)
    if not path.is_file():
        sys.exit("no such task: %s" % _shown(path))
    try:
        gone, bad = _sync(path, datetime.datetime.now().astimezone())
    except ValueError as e:
        sys.exit("not synced: %s" % e)
    print("synced", _shown(path))
    if gone:
        print("dropped rows git no longer shows as changed: %s" % ", ".join(gone))
    if bad:
        sys.exit("fix by hand:\n  " + "\n  ".join(bad))


def _truth(path, agent, now):
    """The task as it stands NOW anywhere (other branches and checkouts too), not only in this checkout."""
    L = _lease()
    local = path.read_text(encoding="utf-8") if path.is_file() else ""
    try:
        current = _live().truth(ROOT, path.stem, agent, now)
    except RuntimeError as e:
        sys.exit("UNSURE - %s" % e)
    text = current or local
    if not text:
        sys.exit("no such task: %s" % _shown(path))
    return L.Task(path.stem, text)


def board_cmd(argv):
    live = _live()
    now = datetime.datetime.now().astimezone()
    if argv[:1] in (["add"], ["remove"]) and len(argv) == 2:
        name = live.edit_repos(ROOT, argv[1], remove=argv[0] == "remove")
        print("%s %s - commit %s" % (name, "hidden from the board" if argv[0] == "remove" else "added to the board", live.CONFIG))
    elif argv in ([], ["--all"], ["--brief"], ["--json"]):
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")                   # a Thai title on an old console must not crash it
        if argv == ["--json"]:
            import local_ai
            board = live.board_json(live.collect(ROOT, now))
            board["tasks"] += local_ai.rows()
            print(json.dumps(board))                                            # ASCII: safe on any console
        elif argv == ["--brief"]:
            print(live.brief(live.collect(ROOT, now, brief=True)))
        else:
            print(live.render(live.collect(ROOT, now), show_all=bool(argv)))
            import local_ai
            for line in local_ai.summary():
                print(line)
    else:
        sys.exit("board [--all | --brief | --json] | board add <owner/repo> | board remove <owner/repo>")


def _git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _branch_head(branch):
    # --verify: a branch that is not on origin prints nothing; plain rev-parse echoes its input, which read as a "newer head"
    return _git("rev-parse", "--verify", "--quiet", "origin/" + branch).stdout.strip() or None


def task_lease(path):
    return fields(path.read_text(encoding="utf-8")).get("Lease-until", "")


def _note_holder(path, agent, end=False):
    """Local record of the AI process that holds this lease (tools/limitwatch/owner_proof.py)."""
    try:
        _lease()
        from limitwatch import owner_proof
        from limitwatch.worktrees import main_worktree
        root = main_worktree(ROOT) if (ROOT / ".git").exists() else ROOT
        if end:
            owner_proof.clear(root, path.stem)
        else:
            owner_proof.note_lease(root, path.stem, agent, task_lease(path))
    except (ImportError, OSError, ValueError) as e:
        print("owner process not recorded:", e)


def _stderr(msg):
    """Write one message to stderr without crashing on non-codepage characters (e.g. Thai on piped cp1252)."""
    try:
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(errors="replace")
        print(msg, file=sys.stderr)
    except UnicodeEncodeError:
        enc = getattr(sys.stderr, "encoding", None) or "ascii"
        print(msg.encode(enc, "replace").decode(enc, "replace"), file=sys.stderr)
    except Exception:                                                            # noqa: BLE001 - never block the command
        pass


def _capture(path, text, agent, outcome, way, why, evidence=""):
    """Write one worked-memory record (tools/worked.py) for this task, into ROOT's store. A capture that fails
    prints one line and never stops the command it is attached to."""
    try:
        import worked
        git = (ROOT / ".git").exists()
        last = fields(text).get("Last commit", "").strip()
        evidence = evidence or (git and _git("rev-parse", "--short", "HEAD").stdout.strip()) or ("" if last.startswith("<") else last)
        files = worked.branch_files(ROOT) if git else []
        if not files:                                   # nothing changed on the branch (or no git): the files the task names
            import handoff_brief as B
            files = [p for p in B._extract_paths(text, B._sections(text)) if "*" not in p]
        worked.record(ROOT, task=path.stem, agent=agent, way=way, outcome=outcome, why=why, evidence=evidence,
                      files=files)
        _stderr("worked memory: recorded %s: %s" % (outcome, way))
    except Exception as e:                                                       # noqa: BLE001 - never block the command
        _stderr("worked memory not recorded: %s" % e)


def _title(text):
    return next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")


def _show_tried(text):
    """Print what was tried before on this task's files to stderr (stdout keeps starting with the verdict)."""
    try:
        import handoff_brief as B
        tried = B.worked_advice(ROOT, text)
        if tried:
            _stderr(tried)
    except Exception as e:                                                       # noqa: BLE001 - advice never blocks
        _stderr("worked memory not read: %s" % e)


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
    ap.add_argument("--way", default="", help="with --done: what worked, in one sentence (recorded in tools/worked.py)")
    a = ap.parse_args(argv)
    now = datetime.datetime.now().astimezone()
    if not a.name or not a.agent:
        sys.exit("needs <name> and --agent (or MICE_AGENT)")
    path = task_path(a.name)
    task = _truth(path, a.agent, now)
    done = None
    if task.status == "done":
        live = _live()
        if live.origin_slug(ROOT) and task.branch not in ("main", "master") and task.f.get("Role") not in ("explorer", "qa-runner", "reviewer", "planner"):
            done = live.branch_merged_in_git(ROOT, task.branch)
        else:
            done = L.on_origin(task.last_commit, task.branch)
    if a.act == "check":
        code, why = task.verdict(a.agent, now, a.seen, _branch_head(task.branch), done)
        print(code, "-", why)
        if code in ("CONTINUE", "CLAIM"):
            _show_tried(task.text)
            _show_challenge(path.stem, task.text)
        sys.exit(0 if code in ("CONTINUE", "CLAIM") else 3)
    if a.act == "claim":
        code, why = task.verdict(a.agent, now, a.seen, _branch_head(task.branch), done)
        if code not in ("CLAIM", "CONTINUE"):
            sys.exit("not claimed: %s - %s" % (code, why))
        from limitwatch.worktrees import main_worktree
        base = main_worktree(ROOT) if (ROOT / ".git").exists() else ROOT
        lock = base / ".local" / "handoff_locks" / (path.stem + ".lock")        # one claimer at a time on this PC, any worktree
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            sys.exit("not claimed: another claim of %s is in progress right now" % path.stem)
        try:
            old = path.read_text(encoding="utf-8")
            current = L.Task(path.stem, old)
            if current.f.get("Queue") == "paused" or (current.owner and current.owner != a.agent and current.live(now)):
                sys.exit("not claimed: task paused or ownership changed")
            if old.replace("\r\n", "\n") != task.text.replace("\r\n", "\n"):
                sys.exit("not claimed: task copy advanced; reconcile current worktree")
            write(path, L.claim(old, a.agent, now, a.conversation, a.minutes))
            if a.push:
                _git("add", str(path))
                if _git("commit", "-m", "claim %s for %s" % (path.stem, a.agent), "--only", "--", str(path)).returncode != 0:
                    _git("reset", "HEAD", "--", str(path))
                    write(path, old)
                    sys.exit("not claimed: git commit failed")
                if _git("push").returncode != 0:                              # lost the race on the remote: undo, back off
                    _git("reset", "--soft", "HEAD~1")
                    _git("reset", "HEAD", "--", str(path))
                    write(path, old)
                    sys.exit("not claimed: the push was refused (someone else wrote first); git fetch and run check again")
        finally:
            os.close(fd)
            lock.unlink()
        _note_holder(path, a.agent)
        print("%s claimed by %s until %s" % (path.stem, a.agent, task_lease(path)))
        claimed = path.read_text(encoding="utf-8")
        _show_tried(claimed)
        _warn_plan(claimed)                              # the claim may come before the plan, the code may not
        _maybe_start_watcher()
        return
    if task.owner and task.owner != a.agent:
        sys.exit("%s is owned by %s, not %s" % (path.stem, task.owner, a.agent))
    local = L.Task(path.stem, path.read_text(encoding="utf-8"))
    if local.owner and local.owner != a.agent:
        sys.exit("%s is owned by %s, not %s" % (path.stem, local.owner, a.agent))
    text = _credit(local.text, a.agent, now)
    if a.act == "renew":
        write(path, L.claim(text, a.agent, now, local.f.get("Conversation", ""), a.minutes))
        _note_holder(path, a.agent)
        # renew happens every step, so the header and file table stay fresh without a second command
        if (ROOT / ".git").exists():
            try:
                _sync(path, now)
            except ValueError as e:
                print("file table not synced:", e)
        print("%s renewed until %s" % (path.stem, task_lease(path)))
        _show_challenge(path.stem, text)
        head = _git("rev-parse", "HEAD").stdout.strip()
        if head and L.idle_renews(ROOT / ".local" / "stall" / path.stem, head) >= 2:
            print("STALL: no new commit across two renewals. Write what you tried in the task file, then: handoff.py yield %s --agent %s "
                  "--failed-way \"<what was tried>\" --reason \"<why it failed>\"" % (path.stem, a.agent))
    else:
        if a.done:
            _refuse_failed(path, text)
        write(path, L.release(text, now, a.done))
        _note_holder(path, a.agent, end=True)
        print("%s released%s" % (path.stem, " (done)" if a.done else ""))
        if a.done:
            _capture(path, local.text, a.agent, "worked", a.way.strip() or _title(local.text) or path.stem,
                     "finished and released as done", local.f.get("PR", "").strip())


def yield_cmd(argv):
    """Release this agent's lease and queue the task so another AI takes it."""
    import argparse
    L = _lease()
    ap = argparse.ArgumentParser(prog="handoff.py yield")
    ap.add_argument("name")
    ap.add_argument("--agent", default=os.environ.get("MICE_AGENT", ""))
    ap.add_argument("--reason", default="")
    ap.add_argument("--tier", default="")
    ap.add_argument("--failed-way", default="", help="what was tried and did not work (recorded in tools/worked.py); "
                    "leave out for a quota or limit handover")
    a = ap.parse_args(argv)
    if not a.agent:
        sys.exit("needs --agent (or MICE_AGENT)")
    if a.tier and a.tier not in ("simple", "normal", "hard", "architect"):
        sys.exit("tier must be simple, normal, hard, or architect")
    path = task_path(a.name)
    if not path.is_file():
        sys.exit("task not found: %s" % _shown(path))
    now_t = datetime.datetime.now().astimezone()
    local = L.Task(path.stem, path.read_text(encoding="utf-8"))
    if local.owner and local.owner != a.agent:
        sys.exit("%s is owned by %s, not %s" % (path.stem, local.owner, a.agent))
    reason = a.reason.strip() or ("yielded by %s" % a.agent)
    text = L.release(local.text, now_t, done=False)
    if local.f.get("Queue") != "paused":
        text = L.set_field(text, "Queue", "auto")
        text = L.set_field(text, "Queue-reason", reason)
        try:
            text = L.set_field(text, "Branch", _own_branch(path.stem, text))
        except SystemExit as exc:            # giving the work back must always succeed; say what blocks the next AI
            _stderr("AI Watch cannot start it yet: %s" % exc)
    import escalate
    told = escalate.told(local.text, a.agent, a.failed_way)
    if a.tier:
        text = L.set_field(text, "Tier", escalate.keep_tier(local.text, a.tier))
    if a.failed_way.strip() and not told:
        text = escalate.fail(text, a.agent, a.failed_way, reason, now_t, tier=escalate.tier_of(local.text))
    write(path, text)
    _note_holder(path, a.agent, end=True)
    _maybe_start_watcher()
    print("%s yielded by %s and queued (%s)" % (path.stem, a.agent, reason))
    if told:
        print("this failed try is written down already")
    elif a.failed_way.strip():
        _capture(path, local.text, a.agent, "failed", a.failed_way.strip(), reason)
    else:
        _stderr("nothing written to the worked memory. If a way failed (not a quota or limit), next time add "
                "--failed-way \"<what was tried>\"")
    _warn_plan(text)


def tried_cmd(argv):
    """fail | stronger: one line under `## Tried`; fail also raises the Tier (tools/escalate.py)."""
    import argparse
    L = _lease()
    import escalate
    ap = argparse.ArgumentParser(prog="handoff.py")
    ap.add_argument("act", choices=["fail", "stronger"])
    ap.add_argument("name")
    ap.add_argument("--agent", default=os.environ.get("MICE_AGENT", ""))
    ap.add_argument("--way", default="", help="what was tried")
    ap.add_argument("--why", default="", help="why it did not work, with the real error")
    ap.add_argument("--by", default="", help="the AI of another vendor that looked at it")
    ap.add_argument("--how", default="", help="what it found")
    a = ap.parse_args(argv)
    path = task_path(a.name)
    if not path.is_file():
        sys.exit("task not found: %s" % _shown(path))
    if not a.agent or (a.act == "fail" and not (a.way.strip() and a.why.strip())) or (
            a.act == "stronger" and not (a.by.strip() and a.how.strip())):
        sys.exit("needs --agent (or MICE_AGENT) and %s" % ("--way and --why" if a.act == "fail" else "--by and --how"))
    now_t = datetime.datetime.now().astimezone()
    local = L.Task(path.stem, path.read_text(encoding="utf-8"))
    if local.owner and local.owner != a.agent:
        sys.exit("%s is owned by %s, not %s" % (path.stem, local.owner, a.agent))
    if a.act == "stronger":
        if not escalate.open_tries(local.text):
            sys.exit("%s has no open failed try. When QC names one, put the `- Tried` lines back under ## Tried first" % path.stem)
        if not escalate.better(local.text, a.by, "architect", _registry(), own=False):
            sys.exit("%s is not another vendor than the AI that failed. Ask one: python tools/ai_advisor.py --provider <ai> "
                     "--ask \"...\" writes the answer down by itself, also for a stronger model of the same vendor" % a.by)
        try:
            write(path, escalate.stronger(local.text, a.by, a.how, now_t, "hard"))
        except ValueError as exc:
            sys.exit(str(exc))
        print("%s: written down, a stronger AI has it" % path.stem)
        return
    text = escalate.fail(local.text, a.agent, a.way, a.why, now_t)
    write(path, text)
    _capture(path, local.text, a.agent, "failed", a.way.strip(), a.why.strip())
    count = len(escalate.open_tries(text))
    print("%s: %d failed, Tier is now %s" % (path.stem, count, escalate.tier_of(text)))
    if count >= escalate.LIMIT:
        print("STOP trying the same way: give it to another AI (handoff.py yield %s --agent %s) or ask one (tools/ai_advisor.py). "
              "Until then done and QC say no." % (path.stem, a.agent))


def send_cmd(argv, popen_fn=None, git_fn=None, quota_reader=None):
    import argparse
    from limitwatch.worktrees import dispatch_lock, main_worktree

    ap = argparse.ArgumentParser(prog="handoff.py send")
    ap.add_argument("name")
    ap.add_argument("--tier", default=None)
    ap.add_argument("--agent", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if args.dry_run:
        return _send(args, popen_fn, git_fn, quota_reader)

    with dispatch_lock(main_worktree(ROOT) / "_out" / "ai_watch") as acquired:
        if not acquired:
            sys.exit("not sent: another dispatch is in progress")
        _send(args, popen_fn, git_fn, quota_reader)


def _send(a, popen_fn, git_fn, quota_reader):
    import shlex
    import handoff_fields
    from limitwatch.worktrees import branch_known, is_protected_branch, main_worktree
    L = _lease()
    live = _live()
    from limitwatch.agents import AgentRegistry
    from limitwatch.failover import FailoverPolicy
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.quota import QuotaReader

    now = datetime.datetime.now().astimezone()
    path = task_path(a.name)
    registry = AgentRegistry.load(live.agents_config_path(ROOT),
                                  main_worktree(ROOT) / "_out" / "ai_watch" / "provider_disabled")
    if a.tier and a.tier not in registry.tiers:
        sys.exit("tier must be one of: %s" % ", ".join(registry.tiers))

    work = ROOT
    state = live.load_watch_state(ROOT)
    finder = LeaseDispatcher(registry, AgentPinger(registry, None, ROOT, state, now=lambda: now), ROOT, state,
                             now=lambda: now, popen_fn=popen_fn, git_fn=git_fn)
    entries = finder.discover_tasks(now, do_fetch=True)
    if finder._unsure_reason:
        sys.exit("refused: live task state unavailable: %s" % finder._unsure_reason)
    first = None                             # queued work whose branch is made at the very end, when all is allowed
    if finder.has_git:                       # the task file may live only on its own branch
        for name, found, copy in entries:
            if name == a.name and found.branch:
                if (finder._never_started(found) and not is_protected_branch(found.branch)
                        and not branch_known(ROOT, found.branch)):
                    first = (found, copy)
                    path = pathlib.Path(copy.get("path") or path)
                    continue
                wt, wt_path, _ = finder._resolve_task_target(found, copy)
                if wt_path:
                    work, path = wt, wt_path
    if not path.is_file() and not first:       # queued work may live only on origin/main
        sys.exit("task not found: %s" % _shown(path))
    task = _truth(path, a.agent, now)
    if finder.is_done(task):
        sys.exit("refused: STOP - %s is already done" % path.stem)
    if task.waiting:
        sys.exit("not sent: BLOCKED - task is waiting: %s" % (task.waiting_for or "Status blocked"))
    held = task.owner and task.live(now) and task.owner != a.agent
    if held and a.dry_run:
        sys.exit("refused: HANDS_OFF - %s holds a live lease until %s" % (task.owner, task.f.get("Lease-until", "")))

    pinger = AgentPinger(registry, None, ROOT, state, now=lambda: now)
    failover = FailoverPolicy(registry, state)
    qreader = quota_reader if quota_reader is not None else QuotaReader(registry, now=lambda: now, watch_state=state)
    dispatcher = LeaseDispatcher(registry, pinger, ROOT, state, now=lambda: now,
                                 popen_fn=popen_fn, git_fn=git_fn, quota_reader=qreader, failover=failover)

    dispatcher._capacity_entries = entries
    dispatcher._cloud_delivery = finder._cloud_delivery
    dispatcher._merged_branches = finder._merged_branches
    dispatcher._open_prs = finder._open_prs
    import escalate
    tier = a.tier or dispatcher.task_tier(task)
    tier = escalate.keep_tier(task.text, tier) if tier else tier
    if task.f.get("Queue") == "paused":
        sys.exit("task is explicitly paused; queue it after user resumes")
    if not tier:
        sys.exit("assess the task before dispatch: specify --tier")
    _need_plan(path.stem, task.text)
    owner_id = registry.resolve(task.owner)
    if a.agent:
        aid = registry.resolve(a.agent)
        if not aid:
            sys.exit("unknown agent: %s" % a.agent)
        if not registry.enabled(aid):
            sys.exit("%s disabled by user; enable it with ai_watch.py provider %s on" % (aid, aid))
        candidates = [aid]
    else:
        candidates = registry.prefer_order(tier, exclude=[owner_id] if held and owner_id else ())
        candidates = escalate.order(task.text, candidates, tier, registry)

    chosen = None
    recovery = None
    for aid in candidates:
        snapshot = pinger.limit_snapshot(aid)
        q = pinger.read_quota(aid, qreader, now)
        why = dispatcher.readiness_hold(aid, now, {aid: q})
        if not why and not registry.takes(aid, task.f.get("Role"), task.f.get("Written-by")):
            why = "role requires an independent reviewer"
        if not why and not dispatcher.has_capacity(aid, now, {aid: q}, task.name, tier,
                                                   check_round=False):      # send is a person's order
            why = "quota-weighted parallel capacity reached"
        if not why:
            chosen = aid
            if snapshot != pinger.limit_snapshot(aid):
                recovery = [snapshot, state["availability"][aid]]
            break
        print("skipped %s: %s" % (aid, why))
    if not chosen:
        if first and not path.is_file() and not a.dry_run:
            _maybe_start_watcher()
            print("queued: no free AI; it is already in the queue on origin/main")
            return
        if not a.dry_run and task.f.get("Kind", "project") == "project":
            text = path.read_text(encoding="utf-8")
            current = L.Task(path.stem, text)
            if current.waiting or current.f.get("Queue") == "paused" or current.owner:
                sys.exit("no free AI; task is paused or owned")
            for key, value in (("Queue", "auto"), ("Tier", tier), ("Kind", "project"),
                               ("Queue-reason", "waiting for provider capacity"), ("Updated", L.stamp(now))):
                text = L.set_field(text, key, value)
            write(path, L.set_field(text, "Branch", _own_branch(path.stem, text)))
            _maybe_start_watcher()
            print("queued: no free AI; AI Watch will dispatch when capacity returns")
            return
        sys.exit("no free AI available")

    here, named = handoff_fields.current_branch(work) if finder.has_git else "", _named_branch(task)
    if finder.has_git and not first and (not named or here != named or is_protected_branch(here)):
        sys.exit("not sent: no branch found for %s (Branch: %s; this folder is on %s), and no AI may work on main or on "
                 "another task's branch. New work: python tools/handoff.py queue %s. Started work: write its real "
                 "branch in the file" % (path.stem, named or "(nothing)", here or "(nothing)", path.stem))

    if held:             # keep the order; the watcher hands it over on release or when the owner hits its limit
        if a.dry_run:
            sys.exit("refused: HANDS_OFF - %s holds a live lease until %s (without --dry-run the order waits, then goes to %s)"
                     % (task.owner, task.f.get("Lease-until"), chosen))
        dispatcher.completion.request({"task": path.stem, "agent": chosen, "tier": tier, "at": now.isoformat(),
                                       "cwd": str(work), "branch": task.branch, "log": ""})
        _maybe_start_watcher()
        print("waiting: %s holds %s until %s; ai_watch sends it to %s when it is released or that AI hits its limit"
              % (task.owner, path.stem, task.f.get("Lease-until"), chosen))
        return

    if first and not a.dry_run:
        wt, wt_path, _ = dispatcher._resolve_task_target(first[0], first[1], create=True)
        if not wt_path:
            sys.exit("not sent: no worktree for %s" % first[0].branch)
        work, path = wt, wt_path

    spec = registry.get(chosen) or {}
    section = "tier_dispatch" if "tier_dispatch" in spec else "dispatch"
    board_line = L.board_line(task, now, verified=dispatcher.is_done(task) if task.status == "done" else None)
    prompt = dispatcher.task_prompt(
        "fresh_resume", task, task=task.name, task_file="handoff/tasks/%s.md" % task.name,
        board_line=board_line, agent=chosen, head=task.last_commit or "HEAD",
    )
    log = dispatcher.log_path(chosen, task.name)
    argv_out = registry.format_argv(
        chosen, section, cwd=str(work), log=log, prompt=prompt,
        tier=tier, tier_model=registry.tier_model(chosen, tier),
    )
    if a.dry_run:
        print("chosen %s (tier %s)" % (chosen, tier))
        print("argv:", " ".join(shlex.quote(x) for x in argv_out))
        return

    ok, why = dispatcher._claim_and_push(path, chosen, escalate.start_id("send", now), now,
                                          cwd=work, tier=tier, authoritative=task)
    if not ok:
        sys.exit("not sent: %s" % why)
    try:
        prompt, attempt = dispatcher.prepare_launch(task, work, log, chosen, task.branch or here, now)
        proc = dispatcher._launch(
            chosen, task.name, prompt, section=section, cwd=work,
            attempt_start=attempt["started_at"],
            tier=tier, tier_model=registry.tier_model(chosen, tier),
        )
    except OSError as exc:
        dispatcher._requeue_task(path, chosen, "launch failed", now, tier=tier)
        dispatcher.failover.record_outcome(chosen, task.name, 127, str(exc), now, tier=tier)
        _maybe_start_watcher()
        print("queued: launch failed; recover through AI Watch: %s" % exc)
        return
    model, effort = registry.resolve_tier(chosen, tier)
    dispatcher.completion.hand_in({"task": path.stem, "agent": chosen, "tier": tier, "at": now.isoformat(),
                                   "requested_model": model, "requested_effort": effort,
                                   "pid": getattr(proc, "pid", None), "log": log, "cwd": str(work),
                                   "branch": task.branch or here, "quota_recovery": recovery, **attempt})
    _maybe_start_watcher()
    print("sent %s -> %s (tier %s, pid %s)" % (path.stem, chosen, tier, getattr(proc, "pid", "-")))


def split_cmd(argv, run_fn=None):
    """A long task becomes small tasks, planned once by a hard-tier AI, each started in its own session."""
    import argparse
    live = _live()
    from limitwatch.agents import AgentRegistry
    from limitwatch.planner import Planner, parse_plan
    from limitwatch.worktrees import main_worktree

    ap = argparse.ArgumentParser(prog="handoff.py split")
    ap.add_argument("name")
    ap.add_argument("--plan", help="a ready JSON plan file instead of asking an AI")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    path = task_path(a.name)
    if not path.is_file():
        sys.exit("task not found: %s" % _shown(path))
    task_text = path.read_text(encoding="utf-8")
    parent_branch = fields(task_text).get("Branch", "").strip()
    if not parent_branch or parent_branch == "-":
        p = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT,
                           capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        b = p.stdout.strip() if p.returncode == 0 else ""
        parent_branch = b if b and b not in ("HEAD", "main", "master") else ""
    own = _own_branch(path.stem, task_text)           # before an AI is asked: a refusal costs and leaves nothing
    registry = AgentRegistry.load(live.agents_config_path(ROOT),
                                  main_worktree(ROOT) / "_out" / "ai_watch" / "provider_disabled")
    planner = Planner(registry, main_worktree(ROOT), run_fn=run_fn)
    try:
        if a.plan:
            text = pathlib.Path(a.plan).read_text(encoding="utf-8")
            who, parts = "plan file", parse_plan(text, registry.tiers, planner.max_parts)
        else:
            who, parts = planner.plan(str(path), registry.prefer_order("architect"))
        print("plan by %s:" % who)
        for p in parts:
            print("  %s-%s [%s]%s %s" % (a.name, p["slug"], p["tier"],
                                        " after %s" % ", ".join(p["after"]) if p.get("after") else "", p["goal"]))
        if a.dry_run:
            return
        made = planner.create(a.name, parts, base=parent_branch or None)
    except ValueError as e:
        sys.exit("not split: %s" % e)
    L = _lease()
    text = path.read_text(encoding="utf-8")
    children = _join_after(text, ["%s-%s" % (a.name, part["slug"]) for part in parts])
    text = L.set_field(L.set_field(text, "Queue", "auto"), "Queue-reason", "parent integration waits for %d parts" % len(parts))
    text = L.set_field(L.set_field(L.set_field(text, "After", children), "Tier", "architect"), "Branch", own)
    text = L.set_field(text, "Updated", now())        # newer than the copy on origin/main, or AI Watch sees a conflict
    write(path, text)
    _maybe_start_watcher()
    print("queued %d part(s): %s" % (len(made), ", ".join(made) or "all existed"))


def brief_cmd(argv):
    """Print a compact context brief (task state + matched memory + subsystem checks)."""
    import argparse
    import handoff_brief as B
    live = _live()
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger

    ap = argparse.ArgumentParser(prog="handoff.py brief")
    ap.add_argument("name")
    ap.add_argument("--max-chars", type=int, default=2400)
    a = ap.parse_args(argv)
    work, path = ROOT, task_path(a.name)
    if not path.is_file():
        now = datetime.datetime.now().astimezone()
        registry = AgentRegistry.load(live.agents_config_path(ROOT))
        state = live.load_watch_state(ROOT)
        finder = LeaseDispatcher(registry, AgentPinger(registry, None, ROOT, state, now=lambda: now), ROOT, state, now=lambda: now)
        for name, found, copy in finder.discover_tasks(now):
            if name == a.name and found.branch:
                wt, wt_path, _ = finder._resolve_task_target(found, copy)
                if wt_path:
                    work, path = wt, wt_path
                    break
    if not path.is_file():
        sys.exit("task not found: %s" % _shown(path))
    print(B.build_task_brief(work, path, max_chars=a.max_chars))


def main(argv):
    usage = __doc__.split("\n\n", 2)[1]
    if not argv:
        sys.exit(usage)
    if argv[0] == "board":
        return board_cmd(argv[1:])
    if argv[0] == "tidy":
        live = _live()
        import handoff_tidy
        return handoff_tidy.main(argv[1:], ROOT, live.run)
    if argv[0] == "send":
        return send_cmd(argv[1:])
    if argv[0] == "brief":
        return brief_cmd(argv[1:])
    if argv[0] == "split":
        return split_cmd(argv[1:])
    if argv[0] == "yield":
        return yield_cmd(argv[1:])
    if argv[0] in ("fail", "stronger"):
        return tried_cmd(argv)
    if argv[0] in ("check", "claim"):
        import start_note
        print(start_note.note(ROOT), file=sys.stderr)
    if argv[0] in ("check", "claim", "renew", "release"):
        return lease_cmd(argv)
    act, rest = argv[0], argv[1:]
    if act == "eta":
        return eta_command(rest)
    if act == "list" and not rest:
        cmd_list()
    elif act == "new":
        import argparse
        parser = argparse.ArgumentParser(prog="handoff.py new")
        parser.add_argument("name")
        parser.add_argument("title")
        parser.add_argument("--kind", choices=("project", "rules"), default="project")
        parser.add_argument("--tier")
        parser.add_argument("--part-of")
        parser.add_argument("--after")
        new_args = parser.parse_args(rest)
        cmd_new(new_args.name, new_args.title, new_args.kind, new_args.tier, new_args.part_of, new_args.after)
    elif act == "link" and rest:
        import argparse
        parser = argparse.ArgumentParser(prog="handoff.py link")
        parser.add_argument("name")
        parser.add_argument("--part-of")
        parser.add_argument("--after")
        link_args = parser.parse_args(rest)
        cmd_link(link_args.name, link_args.part_of, link_args.after)
    elif act == "take" and len(rest) == 2:
        cmd_take(*rest)
    elif act == "queue" and len(rest) in (1, 2):
        cmd_queue(*rest)
    elif act == "pause" and len(rest) == 1:
        cmd_pause(*rest)
    elif act == "sync" and len(rest) == 1:
        cmd_sync(*rest)
    elif act == "done" and len(rest) == 1:
        cmd_done(*rest)
    else:
        sys.exit(usage)


if __name__ == "__main__":
    main(sys.argv[1:])
