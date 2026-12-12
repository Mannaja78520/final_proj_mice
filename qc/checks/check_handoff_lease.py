"""A task's lease and the resume rule stop a returning AI from redoing or overwriting finished work (user 2026-12-02).

The real incident: Claude resumed after a usage limit with stale memory and redid, then overwrote, what Codex had finished
in between. Now the task file carries Owner / Lease-until / Status / Conversation / Last commit, `handoff.py check` is the
first thing any AI runs on 'continue', and board rows come from the task files (tools/handoff_lease.py).
This check plays the exact scenario with a movable clock: AI-A owns, its lease runs out, AI-B takes over and commits, AI-A comes
back with the old head in mind: it must be told HANDS_OFF while B's lease is live and NEWER_HEAD once B let go, never CLAIM or CONTINUE.
"""
import datetime
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Handoff leases: a returning AI with stale memory never redoes or overwrites another AI's work"
SLOW = False

BASE = "# t\n\nOwner: \nConversation: \nLease-until: \nStatus: doing\nUpdated: 2026-12-02 10:00 +0700\nBranch: claude/t\nLast commit: aaaa1111\n\n## Next\n1. first step\n"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import handoff
    import handoff_lease as L
    t0 = datetime.datetime(2026, 12, 2, 10, 0).astimezone()
    mins = lambda n: t0 + datetime.timedelta(minutes=n)                         # noqa: E731
    _scenario(t, L, t0, mins)
    _board(t, L, t0, mins)
    _cli(t, handoff)


def _scenario(t, L, t0, mins):
    a, b = "claude:AAA", "codex:BBB"
    text = L.claim(BASE, a, t0, "claude session AAA", 45)
    task = L.Task("t", text)
    t.ok(task.verdict(b, mins(10))[0] == "HANDS_OFF", "A holds a live lease: B is told hands off", repr(task.verdict(b, mins(10))))
    for blocked in (text.replace('Status: doing', 'Status: blocked'),
                    text.replace('Status: doing', 'Status: doing\nWaiting-for: user')):
        t.eq(L.Task('t', blocked).verdict(b, mins(10))[0], 'BLOCKED',
             'blocked or waiting tasks cannot be newly claimed')
    t.ok(task.verdict(a, mins(10))[0] == "CONTINUE", "A itself continues", "")
    t.ok(L.Task("t", L.claim(text, a, mins(40), "claude session AAA", 45)).lease_end() > mins(80), "renew moves the lease end", "")
    t.ok(task.verdict(b, mins(50))[0] == "CLAIM" and task.lost(mins(50)) is False and task.lost(mins(90)),
         "A hit a limit: 5 min past the lease B may claim; 45 min past it the board says LOST", repr((task.verdict(b, mins(50)), task.lost(mins(90)))))
    taken = L.claim(text, b, mins(50), "codex 019b", 45).replace("Last commit: aaaa1111", "Last commit: bbbb2222")
    tb = L.Task("t", taken)
    code, why = tb.verdict(a, mins(60), seen="aaaa1111", head="bbbb2222")
    t.ok(code == "HANDS_OFF" and "codex:BBB" in why, "A resumes with stale memory while B's lease is live: HANDS_OFF", repr((code, why)))
    freed = L.Task("t", L.release(taken, mins(100)))
    code, why = freed.verdict(a, mins(101), seen="aaaa1111", head="bbbb2222")
    t.ok(code == "NEWER_HEAD" and "never reset" in why, "B let go, A still remembers the old head: NEWER_HEAD, never CLAIM / CONTINUE", repr((code, why)))
    t.ok(freed.verdict(a, mins(101), seen="bbbb2222", head="bbbb2222")[0] == "CLAIM", "A re-read the new head: it may claim", "")
    blank = L.Task("t", BASE.replace("Branch: claude/t", "Branch: <branch, or main>"))
    t.eq(blank.branch, "main", "a task still holding the template placeholder has no branch of its own")
    done = L.Task("t", L.release(taken, mins(100), done=True))
    t.ok(done.verdict(a, mins(101), seen="aaaa1111", head="bbbb2222", done_on_origin=True)[0] == "STOP", "Status done and on origin: STOP", "")
    t.ok(done.verdict(a, mins(101), done_on_origin=False)[0] != "STOP", "a self-reported done whose commit is not on origin is NOT trusted", "")


def _board(t, L, t0, mins):
    a = "codex:AAA"
    live = L.Task("live", L.claim(BASE, a, t0, "codex 019a", 45))
    gone = L.Task("gone", L.claim(BASE, a, t0, "codex 019a", 45))
    free = L.Task("free", BASE)
    fin = L.Task("fin", L.release(L.claim(BASE, a, t0), t0, done=True))
    now = mins(120)
    tags = {x.name: L.board_line(x, now, verified=(x.name == "fin")).split(" | ")[0] for x in (live, gone, free, fin)}
    t.ok(tags == {"live": "LOST", "gone": "LOST", "free": "UNFINISHED", "fin": "DONE"}, "board tags: expired lease = LOST, free = UNFINISHED, verified done = DONE", repr(tags))
    t.ok(L.board_line(live, mins(5)).startswith("WORKING | live | codex:AAA (gpt, codex 019a)"), "a live lease is WORKING and names owner, vendor, conversation", L.board_line(live, mins(5)))
    t.ok(L.board_line(fin, now, verified=False).startswith("UNFINISHED"), "done without a commit on origin is not DONE on the board", "")
    t.ok(len(L.board_line(L.Task("x", BASE.replace("first step", "z" * 200)), now).split(" | ")[-1]) <= 80, "next step is cut to 80 characters", "")

def _cli(t, handoff):
    tmp = Path(tempfile.mkdtemp(prefix="qc_lease_"))
    (tmp / "handoff" / "tasks").mkdir(parents=True)
    f = tmp / "handoff" / "tasks" / "t.md"
    f.write_text(BASE, encoding="utf-8")
    old = (handoff.ROOT, handoff.TASKS, handoff._truth)
    handoff.ROOT, handoff.TASKS = tmp, tmp / "handoff" / "tasks"
    handoff._truth = lambda path, agent, now: handoff._lease().Task(path.stem, path.read_text(encoding="utf-8"))

    def call(*argv):
        out = io.StringIO()
        try:
            with redirect_stdout(out):
                handoff.main(list(argv))
            return 0, out.getvalue()
        except SystemExit as e:
            return (e.code if isinstance(e.code, int) else 1), out.getvalue() + str(e.code)
    try:
        rc, out = call("claim", "t", "--agent", "claude:A", "--conversation", "s1")
        t.ok(rc == 0 and "Owner: claude:A" in f.read_text(encoding="utf-8"), "claim writes Owner / lease / conversation", out)
        rc, out = call("claim", "t", "--agent", "codex:B")
        t.ok(rc != 0 and "HANDS_OFF" in out and "Owner: claude:A" in f.read_text(encoding="utf-8"), "a live lease cannot be claimed by another AI", out)
        rc, out = call("renew", "t", "--agent", "codex:B")
        t.ok(rc != 0, "only the owner renews", out)
        lock = tmp / ".local" / "handoff_locks" / "t.lock"
        call("release", "t", "--agent", "claude:A")
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("x")
        rc, out = call("claim", "t", "--agent", "codex:B")
        t.ok(rc != 0 and "in progress" in out and "Owner: codex:B" not in f.read_text(encoding="utf-8"),
             "two claims at the same moment: the second backs off (create-exclusive lock)", out)
        lock.unlink()
        rc, out = call("check", "t", "--agent", "codex:B")
        t.ok(rc == 0 and out.startswith("CLAIM"), "check says CLAIM for a free task", out)
    finally:
        handoff.ROOT, handoff.TASKS, handoff._truth = old
