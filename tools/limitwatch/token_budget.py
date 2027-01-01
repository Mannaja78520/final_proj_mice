"""Tokens per task: count them, compare them with a limit, and say what to do at the limit (user 2026-12-23).

New text and re-read text are counted apart. For comparing there is one number, "units": new + 5 x output
+ 0.1 x re-read. That is about the price ratio of the vendors; it is an estimate and never shown as a real count.
At the limit: nearly finished = go on until done, moving = back to the queue, not moving = another approach.
"""
import datetime as dt
import json
from pathlib import Path
from statistics import median_high

DEFAULTS = {"weights": {"new": 1, "out": 5, "reread": 0.1},
            "start": {"simple": 500_000, "normal": 1_500_000, "hard": 3_000_000, "architect": 4_000_000},
            "min_samples": 3, "headroom": 1.5, "near_done": 0.7, "extend": 0.5, "max_folds": 3, "check_seconds": 120}


def settings(cfg):
    got = {**DEFAULTS, **(cfg or {})}
    for k in ("weights", "start"):
        got[k] = {**DEFAULTS[k], **((cfg or {}).get(k) or {})}
    return got


def split(usage):
    """(new, re-read, output) of one round, or None when the CLI did not say."""
    if not usage or usage.get("status") != "reported":
        return None
    inp, cached, out = (int(usage.get(k) or 0) for k in ("input_tokens", "cached_input_tokens", "output_tokens"))
    if str(usage.get("source", "")).startswith("codex"):
        return max(0, inp - cached), cached, out        # Codex counts the re-read part inside the input
    wrote = min(cached, int(usage.get("cache_write_tokens") or 0))
    return inp + wrote, cached - wrote, out             # writing the cache is reading that text for the first time


def units(parts, s):
    w = s["weights"]
    return parts[0] * w["new"] + parts[2] * w["out"] + parts[1] * w["reread"]


def read_rows(path):
    rows = []
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("task"):
            rows.append(row)
    return rows


def _when(text):
    """A moment that can be compared: rows are written in the clock of the PC, `since` in UTC."""
    try:
        at = dt.datetime.fromisoformat(str(text))
    except ValueError:
        return dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    return at if at.tzinfo else at.replace(tzinfo=dt.timezone.utc)


def total(rows, s, task, since="", live=None):
    """{'new','reread','out','units','rounds','unknown'} of one task. `live` = usage of the round that still runs."""
    got = [split(r.get("usage")) for r in rows if r["task"] == task and (not since or _when(r.get("ts")) > _when(since))]
    if live is not None:
        got.append(split(live))
    known = [g for g in got if g]
    out = dict(zip(("new", "reread", "out"), (sum(col) for col in zip(*known))) if known else
               (("new", 0), ("reread", 0), ("out", 0)))
    out.update(units=sum(units(g, s) for g in known), rounds=len(got), unknown=len(got) - len(known))
    return out


def round_tokens(rows, agent, tier, min_samples=3, *, worker=None):
    """P75 of typical rounds from distinct tasks for this AI and tier, or None with too few tasks.

    Each task contributes its upper median round. Quota calibration and this estimate both use raw totals.
    """
    by_task = {}
    for row in rows:
        task = row.get("task")
        if not task or row.get("agent") != agent:
            continue
        if worker:
            # Hard and architect now share a worker. Unlabelled old architect rounds may be planner runs.
            if row.get("tier") not in ("hard", "architect"):
                continue
            actual = (row.get("usage") or {}).get("actual_model")
            models = {actual, row.get("requested_model")} - {None, "", "unreported"}
            if models - {worker} or (not models and row.get("tier") == "architect"):
                continue
        elif row.get("tier") != tier:
            continue
        tokens = sum(split(row.get("usage")) or ())
        if tokens > 0:
            by_task.setdefault(task, []).append(tokens)
    if len(by_task) < min_samples:
        return None
    past = sorted(median_high(rounds) for rounds in by_task.values())
    return past[min(len(past) - 1, int(0.75 * len(past)))]


def finished(states):
    """Only these say how big a whole task is. Not the ones that run, wait, were stopped, or that nobody saw finish."""
    return {n for n, rec in states.items() if rec.get("done")}


def limit(rows, s, tier, done=()):
    """(units, how it was found). History of the same tier when there is enough of it, else the start value."""
    start = s["start"].get(tier) or s["start"]["normal"]
    last = {r["task"]: r.get("tier") for r in rows}
    done = set(done)
    for r in rows:                                          # older Claude rounds did not tell new text from re-read text
        u = r.get("usage") or {}
        if str(u.get("source", "")).startswith("claude") and "cache_write_tokens" not in u:
            done.discard(r["task"])
    sums = [total(rows, s, t) for t, had in last.items() if had == tier and t in done]
    past = sorted(x["units"] for x in sums if x["units"] and not x["unknown"])      # a silent round = the sum is too small
    if len(past) < s["min_samples"]:
        return start, "start value"
    p75 = past[min(len(past) - 1, int(0.75 * len(past)))]
    # one runaway or three tiny tasks must not move the limit out of reason
    return min(max(p75 * s["headroom"], start / 2), start * 4), "%d earlier tasks" % len(past)


def boxes(text):
    """(ticked, all) check boxes of a task file. Its file table does not say what is finished, so it does not count."""
    marks = [line.strip()[:5].lower() for line in text.splitlines()]
    return marks.count("- [x]"), marks.count("- [x]") + marks.count("- [ ]")


def done_share(text):
    """How much of the task file is ticked off (0..1), None when it has no boxes."""
    done, every = boxes(text)
    return done / every if every else None


def decide(spent, cap, moved, near):
    """go = under the limit; extend = nearly finished; fold = back to the queue; change = another approach."""
    if spent < cap:
        return "go"
    if not moved:
        return "change"
    return "extend" if near else "fold"


def short(n):
    return "%.1fM" % (n / 1e6) if n >= 1e6 else "%dk" % round(n / 1e3)


def table(rows, s, state, jobs, want=None):
    """Lines for a person: what every task used, its limit, and how far it is."""
    last = {}
    for r in rows:
        last[r["task"]] = r
    names = [want] if want else sorted(last, key=lambda n: str(last[n].get("ts", "")))[-20:]
    names += [n for n in jobs if not want and n not in names]
    out = ["%-28s %-9s %8s %8s %8s %8s %8s  %s" % ("task", "tier", "new", "re-read", "output", "units", "limit", "note")]
    for name in names:
        job = jobs.get(name) or {}
        rec = state.get(name) or {}
        sum_ = total(rows, s, name, live=job.get("live_usage") if job.get("pid") else None)
        tier = job.get("tier") or (last.get(name) or {}).get("tier") or "?"
        cap, how = limit(rows, s, tier, done=finished(state))
        note = ["running" if job.get("pid") else "", "%d rounds" % sum_["rounds"], how]
        if sum_["unknown"]:
            note.append("%d rounds did not say their tokens" % sum_["unknown"])
        if rec.get("folds"):
            note.append("put back in the queue %d times" % rec["folds"])
        if rec.get("share") is not None:
            note.append("%d%% ticked off" % round(100 * rec["share"]))
        out.append("%-28s %-9s %8s %8s %8s %8s %8s  %s" % (
            name[:28], tier, *(short(sum_[k]) for k in ("new", "reread", "out", "units")),
            short(cap + rec.get("extra", 0)), ", ".join(x for x in note if x)))
    out.append("units = new + 5 x output + 0.1 x re-read: an estimate to compare tasks, not a bill")
    return out
