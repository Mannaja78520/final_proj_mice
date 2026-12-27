"""The AI report names who works, what broke and what got done, from stand-in sources only.

User 2026-12-23. No real store, log or memory is read: every source is passed in.
"""
import datetime
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI report: working, blocked, failed, finished and memory to check"
SLOW = False


def run(t):
    sys.path[:0] = [str(F.CODE / "tools")]
    import ai_report
    now = datetime.datetime(2026, 12, 24, 8, 0).astimezone()
    stamp = now.timestamp()

    def task(name, state, age):
        return {"name": name, "state": state, "agent": "Codex", "model": "", "activity": "a",
                "branch": "b", "updated": stamp - age}

    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "events.log"
        log.write_text("2026-12-20 01:00:00 BLOCKED old-one\n2026-12-24 02:00:00 BLOCKED t1: needs a person\n"
                       "2026-12-24 03:00:00 AUTO_DONE t2\nnot a log line\n", encoding="utf-8")
        events = ai_report.read_events(log, now - datetime.timedelta(hours=18))
        missing = ai_report.read_events(Path(tmp) / "none.log", now)
    t.eq([e[1] for e in events], ["BLOCKED", "AUTO_DONE"], "only events inside the window")
    t.eq(missing, [], "no log: no events")

    records = [{"at": "2026-12-24T01:00:00+07:00", "outcome": "failed", "way": "w1", "task": "t1"},
               {"at": "2026-12-24T01:00:00+07:00", "outcome": "worked", "way": "w2", "task": "t2"},
               {"at": "2026-12-01T01:00:00+07:00", "outcome": "failed", "way": "old", "task": "t3"}]
    got = ai_report.report([task("now", "working", 60), task("stuck", "blocked", 60),
                            task("forgotten", "blocked", 999999), task("over", "done", 60)],
                           events, records, ["x.md names y, which does not exist"], 18, now, "PC1")
    t.eq([(r["task"], r["machine"]) for r in got["working"]], [("now", "PC1")], "who works, on which PC")
    t.eq([r["task"] for r in got["blocked"]], ["stuck"], "recent blocked tasks listed")
    t.eq(got["blocked_older"], 1, "old blocked tasks only counted")
    t.eq([r["what"] for r in got["failed"]], ["w1"], "what did not work, in the window")
    t.eq([r["what"] for r in got["done"]], ["w2"], "what worked")
    t.eq([e["kind"] for e in got["stopped"] + got["finished"]], ["BLOCKED", "AUTO_DONE"], "AI Watch events")
    sys.path.append(str(F.CODE / "main_python"))
    import ai_status
    ten = datetime.datetime(2026, 12, 25, 22, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=7))).timestamp()
    t.eq(ai_status.eta_end("2026-12-25 22:00 +0700"), ten, "one time")
    t.eq(ai_status.eta_end("2026-12-25 20:30-22:00"), ten, "a range: the later end, Bangkok when no zone")
    t.eq(ai_status.eta_end("2026-12-25 23:00-01:00"), ten + 3 * 3600, "a range past midnight")
    t.eq([ai_status.eta_end(v) for v in ("unknown", "", "2026-13-40 22:00")], [None] * 3, "no time: never late")
    t.eq(ai_status.eta_end("2026-12-25 15:00 UTC"), ten, "UTC is not read as Bangkok")
    t.eq([ai_status.eta_end(v) for v in ("2026-12-25 22:00 - 2026-12-26 03:00", "2026-12-25 22:00 to 23:00")], [None] * 2,
         "text after the time is refused, not cut off")
    import handoff_fields
    head = "# x\n\nETA: %s\n"
    t.ok(not handoff_fields.problems(head % "2026-12-25 22:00-23:00") and not handoff_fields.problems(head % "unknown"), "good ETA lines")
    t.ok(handoff_fields.problems(head % "tonight"), "a hand-written bad ETA is reported")
    with tempfile.TemporaryDirectory() as tmp:
        task = Path(tmp) / "y.md"
        task.write_text("# y\n\nOwner: a\nStatus: doing\nUpdated: 2026-12-25 22:00 +0700\nETA: 2026-12-25 22:00\nLate: tests failed\nLeft: two checks\nETA-why: slow PC\n", encoding="utf-8")
        read = ai_status.AiStatus(tmp).read_task(task, ten + 60)
    t.eq((read["eta"], read["late"], read["overdue"], read["left"], read["eta_why"]), ("2026-12-25 22:00", "tests failed", True, "two checks", "slow PC"), "the task file is read")
    order = ai_report.report([{"name": "a", "state": "working"}, {"name": "b", "state": "working", "overdue": True}], [], [], [], 24,
                             datetime.datetime.now().astimezone(), "pc")["working"]
    t.eq([r["task"] for r in order], ["b", "a"], "late work is on top")
    late = got["working"] and dict(got["working"][0], eta="2026-12-24 01:00", overdue=True, late="tests failed", left="two checks", eta_why="slow PC")
    t.contains(ai_report.text(dict(got, working=[late])), "LATE | left: two checks | because: slow PC | why: tests failed", "a late task says what is left and why")

    with tempfile.TemporaryDirectory() as tmp:
        import handoff
        import handoff_lease
        handoff.TASKS, keep = Path(tmp), handoff.TASKS
        try:
            path = Path(tmp) / "x.md"
            path.write_text("# x\n\nOwner: a\nUpdated: -\nETA: 2026-01-01 10:00\n\n## Goal\n", encoding="utf-8")
            soon = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))) + datetime.timedelta(hours=2)    # an ETA without a zone is UTC+7
            clock = lambda minutes=0: (soon + datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M")
            wide = clock() + "-" + (soon + datetime.timedelta(minutes=40)).strftime("%H:%M")

            def refused(*args):
                before = path.read_text(encoding="utf-8")
                try:
                    handoff.main(["eta", "x"] + list(args))
                except SystemExit:
                    return path.read_text(encoding="utf-8") == before
                return False
            left, why = ["--left", "the last two checks"], ["--why", "tests failed twice"]
            t.ok(refused(clock(), *left), "a finish time without a reason is refused")
            t.ok(refused(clock(), *why), "a finish time that does not say what is left is refused")
            t.ok(refused(wide, *left, *why), "a range wider than 30 minutes is refused")
            t.ok(refused("2026-01-02 10:00", *left, *why), "a time that has already passed is refused")
            t.ok(refused("unknown"), "a passed time cannot become unknown without a reason")
            handoff.main(["eta", "x", clock(-20) + "-" + (soon + datetime.timedelta(minutes=5)).strftime("%H:%M")] + left + why)
            text = path.read_text(encoding="utf-8")
            handoff.write(path, handoff_lease.set_field(text, "ETA", "2026-01-02 10:00"))
            handoff.main(["eta", "x", clock().replace(" ", "\n"), "--left", "the merge on GitHub", "--why", "waiting for CI"])
            text = path.read_text(encoding="utf-8")
        finally:
            handoff.TASKS = keep
    t.contains(text, "ETA: " + clock(), "new time written")
    t.contains(text, "Left: the merge on GitHub", "what is left is written")
    t.contains(text, "ETA-why: waiting for CI", "why it is left is written")
    t.contains(text, "Late: missed 2026-01-01 10:00: tests failed twice / missed 2026-01-02 10:00: waiting for CI (was left: ", "every reason is kept, with what was left then")
    out = ai_report.text(got)
    t.contains(out, "x.md names y", "memory to check is shown")
    t.contains(out, "1 older blocked", "older tasks are counted in the text")
