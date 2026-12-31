#!/usr/bin/env python3
"""One report over every AI on this PC: who works on what, what broke, what got done, which memory to check.

    python tools/ai_report.py                the report for the last 18 hours (one night), as text
    python tools/ai_report.py --json         the same as JSON (Prasan's page reads this)
    python tools/ai_report.py --hours 72     a longer window

User 2026-12-23/24 (the 9arm clip): see what each AI is doing, on which machine, what failed, a morning
report of an unattended night, and a round where the person removes wrong memory. It only reads: task files,
AI Watch's event log, the worked / did-not-work records and the memory notes. It starts no AI and deletes nothing.
"""
import argparse
import datetime
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "main_python")]

import ai_status        # noqa: E402
import memory           # noqa: E402
import worked           # noqa: E402
from layout import RepoLayout                     # noqa: E402
from limitwatch.worktrees import main_worktree    # noqa: E402

BROKEN_EVENTS = ("GIVE_UP", "BLOCKED", "LOOP")
DONE_EVENTS = ("AUTO_DONE",)
LIMIT_ROWS = 20


def events_log(root=ROOT):
    layout = RepoLayout(Path(root) / "tools")
    return main_worktree(layout.real) / layout.data["out"]["home"] / "ai_watch" / "events.log"


def read_events(path, since):
    """[(time, kind, rest)] not older than `since`; lines that do not start with a time are skipped."""
    try:
        with open(path, "rb") as stream:            # the log only grows: the tail holds any sane window
            stream.seek(max(0, Path(path).stat().st_size - 2_000_000))
            text = stream.read().decode("utf-8", "replace")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 3:
            continue
        try:
            at = datetime.datetime.strptime(parts[0] + " " + parts[1], "%Y-%m-%d %H:%M:%S").astimezone()
        except ValueError:
            continue
        if at >= since:
            out.append((at, parts[2], parts[3] if len(parts) > 3 else ""))
    return out


def _time(value):
    try:
        return datetime.datetime.fromisoformat(value).astimezone()
    except (TypeError, ValueError):
        return None


def report(tasks, events, records, stale, hours, now, machine):
    """The report from already-read sources, so a test needs no real store."""
    since = now - datetime.timedelta(hours=hours)
    recent = [r for r in records if (_time(r.get("at")) or since - datetime.timedelta(1)) >= since]

    def task_row(t):
        return {"agent": t.get("agent") or "", "model": t.get("model") or "", "task": t.get("name") or "",
                "doing": t.get("activity") or "", "branch": t.get("branch") or "", "machine": machine,
                "eta": t.get("eta") or "", "late": t.get("late") or "", "left": t.get("left") or "",
                "eta_why": t.get("eta_why") or "", "overdue": bool(t.get("overdue"))}

    def record_row(r):
        return {"at": r.get("at"), "agent": r.get("agent") or "", "task": r.get("task") or "",
                "what": r.get("way") or "", "why": r.get("why") or "", "evidence": r.get("evidence") or ""}

    def fresh(t):
        return (t.get("updated") or 0) >= since.timestamp()

    def late_first(rows):
        return sorted(rows, key=lambda r: not r["overdue"])

    def event_row(e):
        return {"at": e[0].isoformat(timespec="seconds"), "kind": e[1], "what": e[2][:200]}

    return {
        "made": now.isoformat(timespec="seconds"), "hours": hours, "machine": machine,
        "working": late_first(task_row(t) for t in tasks if t.get("state") == "working"),
        # Old task files stay "blocked" for weeks: list the ones touched in the window, count the rest.
        "blocked": late_first(task_row(t) for t in tasks if t.get("state") == "blocked" and fresh(t))[:LIMIT_ROWS],
        "blocked_older": sum(1 for t in tasks if t.get("state") == "blocked" and not fresh(t)),
        "failed": [record_row(r) for r in recent if r.get("outcome") == "failed"][-LIMIT_ROWS:],
        "stopped": [event_row(e) for e in events if e[1] in BROKEN_EVENTS][-LIMIT_ROWS:],
        "done": [record_row(r) for r in recent if r.get("outcome") == "worked"][-LIMIT_ROWS:],
        "finished": [event_row(e) for e in events if e[1] in DONE_EVENTS][-LIMIT_ROWS:],
        "memory_to_check": list(stale),
    }


def collect(hours, root=ROOT):
    now = datetime.datetime.now().astimezone()
    main = events_log(root).parents[2]
    tasks = ai_status.AiStatus.from_config(main, Path(root) / "config" / "ai_status.json").read()["tasks"]
    events = read_events(events_log(root), now - datetime.timedelta(hours=hours))
    return report(tasks, events, worked.load(root), memory.stale(), hours, now, platform.node())


def text(data):
    out = ["AI report, last %s hours, %s" % (data["hours"], data["machine"])]
    for key, title in (("working", "Working now"), ("blocked", "Blocked"), ("done", "Worked"),
                       ("finished", "Finished by AI Watch"), ("failed", "Did not work"),
                       ("stopped", "Stopped by AI Watch"), ("memory_to_check", "Memory to check")):
        rows = data[key]
        out.append("\n%s (%d)" % (title, len(rows)))
        if key == "blocked" and data["blocked_older"]:
            out.append("- and %d older blocked task files (python tools/handoff.py board)" % data["blocked_older"])
        for r in rows:
            if isinstance(r, str):
                out.append("- " + r)
            elif "doing" in r:
                eta = " | ETA %s%s" % (r["eta"], " LATE" if r["overdue"] else "") if r.get("eta") else ""
                eta += "".join(" | %s: %s" % (word, r[key]) for word, key in (("left", "left"), ("because", "eta_why")) if r.get(key))
                late = " | why: %s" % r["late"] if r.get("late") else ""
                out.append("- %s %s: %s | %s%s%s" % (r["agent"] or "?", r["model"], r["task"], r["doing"][:160], eta, late))
            elif "kind" in r:
                out.append("- %s %s %s" % (r["at"][:16], r["kind"], r["what"]))
            else:
                out.append("- %s %s: %s (%s)" % (r["agent"], r["task"], r["what"], r["evidence"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--hours", type=int, default=18)
    args = ap.parse_args(argv)
    data = collect(max(1, min(args.hours, 720)))
    out = json.dumps(data, ensure_ascii=False) if args.json else text(data)
    sys.stdout.buffer.write((out + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
