"""Every task has a token limit, and the limit acts (user 2026-12-23).

Near the end = the AI goes on. Far from the end = saved and back in the queue. Nothing changed = another approach.
Real git repo and real processes from check_ai_completion.World; the clock and the token counts are fakes, no AI is called.
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import qc as F

AREA = "tools"
TITLE = "A task over its token limit goes on, waits its turn, or changes its approach"
SLOW = False

sys.path[:0] = [str(F.CODE / "tools"), str(F.CODE / "qc" / "checks")]


def usage(new=0, cached=0, out=0, wrote=0, source="claude_stream_json"):
    return {"status": "reported", "source": source, "input_tokens": new, "cached_input_tokens": cached,
            "output_tokens": out, "cache_write_tokens": wrote}


def row(task, use, tier="hard", ts="2026-12-10T00:00:00+00:00"):
    return {"task": task, "tier": tier, "ts": ts, "usage": use}


def w_cli(tmp):
    """The parts of the watcher that the `tokens` command reads."""
    root = Path(tmp) / "cli"
    log = root / ".local" / "ai_watch" / "token_usage.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text(json.dumps(row("demo", usage(2_000_000))) + "\n", encoding="utf-8")
    return SimpleNamespace(registry=SimpleNamespace(cfg={}), state={}, repo_root=root)


def run(t):
    import handoff_lease as L
    from limitwatch import token_budget as TB
    import check_ai_completion as CC

    s = TB.settings(None)
    t.eq(TB.split(usage(10, 350, 5, wrote=50)), (60, 300, 5), "Claude: text written to the cache is new text")
    t.eq(TB.split(usage(400, 300, 5, source="codex_rollout")), (100, 300, 5), "Codex: the re-read part is inside its input")
    t.eq(TB.split({"status": "unreported"}), None, "a round that did not say is not guessed")
    got = TB.total([row("a", usage(100, 1000, 10)), row("a", {"status": "unreported"}), row("b", usage(9))], s, "a")
    t.eq((got["new"], got["reread"], got["out"], got["units"], got["unknown"]), (100, 1000, 10, 250, 1),
         "new, re-read and output are counted apart, and a silent round is shown")
    mixed = [row("a", usage(7), ts="2026-12-11T04:03:00+07:00"), row("a", usage(1), ts="2026-12-11T04:04:00+07:00")]
    t.eq(TB.total(mixed, s, "a", since="2026-12-10T21:03:00+00:00")["new"], 1, "a stopped round is not counted again when its clock is Bangkok's")
    three = [row(n, usage(2_000_000)) for n in "abc"]
    t.eq(TB.limit(three, s, "hard", done="ab")[0], 3_000_000, "two earlier tasks are too few: start value")
    t.eq(TB.limit(three, s, "hard", done="abc")[0], 3_000_000.0, "three earlier tasks set the limit: 2M x 1.5")
    t.eq(TB.limit([row(n, usage(90_000_000)) for n in "abc"], s, "hard", done="abc")[0], 12_000_000, "a runaway history cannot lift the limit out of reason")
    t.eq(TB.limit(three, s, "hard")[1], "start value", "a task nobody saw finish is no history")
    t.eq(TB.limit(three + [row("a", {"status": "unreported"})], s, "hard", done="abc")[1], "start value",
         "a task with a silent round is no history: its sum is too small")
    t.eq(TB.limit([row(n, {k: v for k, v in usage(2_000_000).items() if k != "cache_write_tokens"}) for n in "abc"], s, "hard", done="abc")[1],
         "start value", "old Claude rounds that mixed new and re-read text are no history")
    t.eq(TB.finished({"q": {"folds": 1}, "d": {"done": True}}), {"d"}, "a task waiting in the queue is no history")
    t.eq(TB.done_share("- [x] a\n- [ ] b\n## File status\n| File | State |\n|---|---|\n| x | modified |\n| y | added |\n"), 0.5,
         "the file table does not water down the ticked boxes")
    shown = "\n".join(TB.table([row("big-one", usage(2_000_000, out=1000)), row("big-one", {"status": "unreported"})], s, {}, {}))
    t.ok("big-one" in shown and "2.0M" in shown and "1 rounds did not say" in shown, "the table shows every task and the silent rounds", shown)
    t.eq([TB.decide(1, 2, False, False), TB.decide(2, 2, True, True), TB.decide(2, 2, True, False), TB.decide(2, 2, False, True)],
         ["go", "extend", "fold", "change"], "the four answers")

    def world(tmp, name, spent, boxes="", work=True):
        w = CC.World(Path(tmp) / ".local", name)  # Local worktrees still make progress on source files.
        if boxes:
            w.task.write_text(w.task.read_text() + "\n## Acceptance\n" + boxes, newline="\n")
            CC._git(w.repo, "commit", "-qam", "plan")
            CC._git(w.repo, "push", "-q")
        w.start("mute")
        w.task.write_text(w.task.read_text() + "\nfound: x\n", newline="\n")      # notes alone are not progress
        if work:
            (w.repo / "half.py").write_text("x = 1\n")
        path = w.d.completion.usage_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(row("demo", usage(spent))) + "\n", encoding="utf-8")
        return w, w.jobs["demo"]["pid"]

    later = CC.NOW + dt.timedelta(minutes=3)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name, spent, boxes, work in (("under", 1000, "", True), ("near", 9_000_000, "- [x] a\n- [x] b\n- [x] c\n- [ ] d\n", True),
                                         ("far", 9_000_000, "- [x] a\n- [ ] b\n", True), ("stuck", 9_000_000, "", False)):
            w, pid = world(tmp, name, spent, boxes, work)
            try:
                w.d.check_auto_jobs(later)
                job, log = w.jobs.get("demo"), "\n".join(w.events)
                if name == "under":
                    t.ok(job and job["pid"] == pid and "BUDGET" not in log, "under the limit nothing happens", log)
                elif name == "near":
                    t.ok(job and job["pid"] == pid and "BUDGET_MORE" in log, "nearly finished: the same AI goes on", log)
                elif name == "far":
                    there = L.Task("demo", CC._git(w.repo, "show", "origin/claude/demo:handoff/tasks/demo.md"))
                    t.ok(not job and "BUDGET_QUEUE" in log, "far from the end: stopped", log)
                    t.ok(there.f.get("Queue") == "auto" and not there.owner and "found: x" in there.text,
                         "its work is saved on GitHub and it waits in the queue", there.text)
                    t.ok(there.f.get("Updated") != "2026-12-11 03:00 +0700", "it goes behind equal tasks", there.f.get("Updated"))
                    t.eq(len(TB.read_rows(w.d.completion.usage_path)), 2, "the round that was cut off is in the token log")
                    w.start("mute", agent="gemini")
                    t.eq(w.jobs["demo"].get("writers"), ["claude"], "the review still knows who wrote before")
                    w.d.check_auto_jobs(later + dt.timedelta(minutes=3))
                    t.ok(w.jobs.get("demo", {}).get("pid"), "the next turn has a fresh count")
                    # The first turn worked, this one spends another limit on nothing.
                    with open(w.d.completion.usage_path, "a", encoding="utf-8") as f:
                        f.write(json.dumps(row("demo", usage(spent), ts="2027-01-01T00:00:00+00:00")) + "\n")
                    w.d.check_auto_jobs(later + dt.timedelta(minutes=6))
                    t.ok(any("nothing changed" in e for e in w.events), "work of an earlier turn does not excuse this one", "\n".join(w.events))
                else:
                    t.ok("nothing changed" in log and "BUDGET_QUEUE" not in log, "nothing changed: another approach, not more of the same", log)
            finally:
                w.stop_all()

        # An AI that says its tokens only at the end: it worked early, and the whole cost arrives with the last line.
        w, _ = world(tmp, "late", 0, "- [x] a\n- [x] b\n- [x] c\n- [ ] d\n")
        try:
            w.d.check_auto_jobs(later)
            w.d.completion.usage_path.write_text(json.dumps(row("demo", usage(9_000_000))) + "\n", encoding="utf-8")
            step, why = w.d.completion.budget_step("demo", w.jobs["demo"], later + dt.timedelta(minutes=3), running=False)
            t.eq(step, "extend", "work done before the tokens were known still counts as work (%s)" % why)
            # The extension is half a limit more, once. The same files after that = stuck.
            cap = 3_000_000 + w.state["token_budget"]["demo"]["extra"]
            t.eq(cap, 9_000_000 + 1_500_000, "the extension is half the limit and does not grow on itself")
            w.d.completion.usage_path.write_text(json.dumps(row("demo", usage(cap + 1))) + "\n", encoding="utf-8")
            step, why = w.d.completion.budget_step("demo", w.jobs["demo"], later + dt.timedelta(minutes=6), running=False)
            t.eq(step, "change", "nearly finished but nothing new after the extension: another approach (%s)" % why)
        finally:
            w.stop_all()

        # The round was cut off by a quota limit, so nobody asked for its tokens: that cost must not excuse the next round.
        w, _ = world(tmp, "cut", 0)
        try:
            w.d.check_auto_jobs(later)
            c, job = w.d.completion, w.jobs["demo"]
            t.ok(w.state["token_budget"]["demo"]["unpriced"], "a silent AI: the cost of its work is open")
            c._record_round_usage(job, None, later)
            t.eq(w.state["token_budget"]["demo"]["unpriced"], False, "the end of the round closes it, whatever ended it")
            c.usage_path.write_text(json.dumps(row("demo", usage(9_000_000))) + "\n", encoding="utf-8")
            t.eq(c.budget_step("demo", job, later + dt.timedelta(minutes=3), running=False)[0], "change",
                 "the next round spent a limit on nothing: another approach")
            w.d._open_prs = {job["branch"]: {}}
            w.state["token_budget"]["demo"].update(unpriced=True)
            t.eq(c.budget_step("demo", job, later + dt.timedelta(minutes=6), running=False)[0], "extend", "an open pull request is nearly finished")
            c.budget_done("never-counted", later)
            t.ok(w.state["token_budget"]["never-counted"].get("since"), "a task that finished before its first count is finished too")
            w.d._open_prs = {}
            w.state["token_budget"]["demo"]["folds"] = s["max_folds"] - 1
            w.task.write_text(L.set_field(w.task.read_text(), "Owner", "gemini"), newline="\n")
            c.fold("demo", job, later, "x")
            t.ok("split it" not in w.task.read_text(), "a task another AI took over is left alone", w.task.read_text())
        finally:
            w.stop_all()

        # The command a person types.
        import contextlib
        import io
        import ai_watch
        out = io.StringIO()
        with mock.patch.object(ai_watch, "make", lambda a: w_cli(tmp)), contextlib.redirect_stdout(out):
            ai_watch.main(["tokens", "demo"])
        t.ok("demo" in out.getvalue() and "2.0M" in out.getvalue(), "ai_watch.py tokens <task> prints the table", out.getvalue())

        w, _ = world(tmp, "big", 9_000_000)
        try:
            w.state["token_budget"] = {"demo": {"folds": s["max_folds"] - 1}}
            done = w.d.check_auto_jobs(later)
            there = L.Task("demo", CC._git(w.repo, "show", "origin/claude/demo:handoff/tasks/demo.md"))
            t.eq(there.f.get("Queue") or "", "", "and it leaves the queue")
            t.ok(there.status == "blocked" and there.f.get("Waiting-for") == "person" and "split it" in there.text and not w.jobs,
                 "stopped again and again: a person is asked to split it, no endless circle", there.text)
            t.ok(("blocked", "demo", "claude", "hard") in (done or []), "and the person is told", repr(done))
        finally:
            w.stop_all()
