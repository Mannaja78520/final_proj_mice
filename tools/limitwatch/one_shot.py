"""One round for one AI: the task field `One-shot: <agent> <units> <minutes>` (tools/idle_improve.py writes it).

Such a job never asks a person, never changes AI or tier and never starts again. Whatever would do that ends it:
the work is saved on its branch, the queue is emptied, `Status: blocked`, `Waiting-for: idle run`.
"""
import datetime as dt
import re
from pathlib import Path

import handoff_lease as L

from . import token_budget as TB
from .activity import in_test_grace, judge_read_loop
from .pinger import mark_limit

ENDED = "idle run"
FIELD = re.compile(r"^One-shot:[ \t]*(\S+)[ \t]+(\d+)[ \t]+(\d+)[ \t]*$", re.M)
MERGE_HOURS = 24
QUEUE_HOURS = 6


def parse(text):
    """(agent, units, minutes) from the header of a task file, or None."""
    m = FIELD.search(text.replace("\r\n", "\n").split("\n## ", 1)[0])
    return (m.group(1), int(m.group(2)), int(m.group(3))) if m else None


def _t(stamp):
    return dt.datetime.fromisoformat(stamp) if stamp else None


def over(c, name, job, now):
    """(why, failed) when the round is over its tokens or its minutes. Some AIs report tokens only at the end of
    a round, so the clock is the stop for a round that says nothing."""
    from .jobs import parse_token_usage
    _, units, minutes = job["one_shot"]
    since = job.get("started_at") or ""
    live = parse_token_usage(job["agent"], log_path=job.get("log"), since=since)
    ran = (now - _t(since)).total_seconds() / 60 if since else 0
    rows = TB.read_rows(c.usage_path)
    # the round that just ended is in the table already; a running one is only in its log
    spent = max(TB.total(rows, c.budget, name, since)["units"], TB.total([], c.budget, name, "", live)["units"])
    if spent >= units:
        return "over its limit: %s of %s units" % (TB.short(spent), TB.short(units)), True
    if ran >= minutes:
        return "over its time: %d of %d minutes" % (ran, minutes), True
    return "", False


def step(c, name, job, popen, now, quotas):
    """One look at a running round: [] = goes on, else it was stopped and ended."""
    d, agent = c.d, job["agent"]
    reset, windows = c.near_limit(agent, quotas, now) or (None, ())
    told = _t(d.state.get("limited", {}).get(agent))
    if told and told > now:
        reset = told
    why, failed = over(c, name, job, now)
    if not why and not d.registry.enabled(agent):
        why = "its AI was switched off"
    if not why and reset:
        why = "its AI is near its own limit"
        if not told or told <= now:
            mark_limit(d.state, agent, reset, now, predicted=windows)
    if not why:
        moved = c.progressed(job, now)
        activity = job.get("activity")
        testing = in_test_grace(activity, now, c.test_grace)
        why = judge_read_loop(job, activity, c.activity_settings)
        if not why and not testing:
            why = c.looping(job, now)
        failed = bool(why)
        if not why and not testing and not moved and c.stalled(job, now):
            why = "no progress since %s" % job.get("progress_at")
    if not why or not c._stop(job, popen, now):
        return []
    return end(c, name, job, now, why, failed)


def close_file(path, why, now):
    """Write the end into the task file; it is out of the queue and waits for nobody. The new time makes this copy the
    newest: with the old one a failed push leaves two copies nobody can choose between, and the watcher never stops."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    for field, value in (("Status", "blocked"), ("Waiting-for", ENDED), ("Queue", ""), ("Queue-reason", "idle run ended"),
                         ("Owner", ""), ("Lease-until", ""), ("Updated", L.stamp(now))):
        text = L.set_field(text, field, value)
    path.write_bytes((text.rstrip() + "\n\n## Blocked\nThe idle run ended: %s. Nobody has to do anything.\n" % why).encode("utf-8"))


def found_nothing(c, job, now):
    """Done without a pull request: nothing can merge, so the file itself must leave the queue, or it is sent again."""
    def release(task_path):
        text = task_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        for field, value in (("Queue", ""), ("Queue-reason", "idle run found nothing to do"), ("Owner", ""), ("Lease-until", ""),
                             ("Updated", L.stamp(now))):
            text = L.set_field(text, field, value)
        task_path.write_bytes(text.encode("utf-8"))

    c.checkpoint(job, now, "IDLE_END", update_task=release)


def finished(task):
    """An idle task that says done is over, also when no merge proves it: it never gets a second round."""
    return "One-shot" in task.f and task.status == "done"


def end(c, name, job, now, why, failed=False):
    d = c.d

    def close(path):
        if d._requeue_task(path, job["agent"], "idle run ended", now, tier=job.get("tier"), queue=""):
            close_file(path, why, now)

    c.checkpoint(job, now, "IDLE_END", update_task=close)
    if failed:                       # says something about the approach; a limit or a switched-off AI does not
        c.note(name, job, "failed", why, now)
    d.state["auto_jobs"].pop(name, None)
    d._procs.pop(name, None)
    d.event("IDLE_END %s (%s): %s; saved, not sent again" % (name, job["agent"], why))
    return [("idle_end", name, job["agent"], job.get("tier"))]


def waited_too_long(job, now):
    """An idle job's open pull request must not keep the watcher on for days."""
    if not job.get("one_shot"):
        return False
    since = _t(job.setdefault("awaiting_since", now.isoformat()))
    return now - since >= dt.timedelta(hours=MERGE_HOURS)


def expire(d, task, copy, now):
    """Queued, but its AI never became free: end it instead of keeping the watcher on."""
    made = L.parse_stamp(task.f.get("Updated", ""))
    if made and now - made < dt.timedelta(hours=QUEUE_HOURS):
        return
    wt, path, branch = d._resolve_task_target(task, copy)
    if not path:
        return
    close_file(path, "its AI was not free for %d hours" % QUEUE_HOURS, now)
    d.completion.save_wip({"task": task.name, "cwd": str(wt), "branch": branch, "agent": "idle run"})
    d.event("IDLE_END %s: its AI was not free for %d hours" % (task.name, QUEUE_HOURS))
