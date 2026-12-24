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
    out = ai_report.text(got)
    t.contains(out, "x.md names y", "memory to check is shown")
    t.contains(out, "1 older blocked", "older tasks are counted in the text")
