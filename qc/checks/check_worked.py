"""Worked memory: what was tried on which files is shown before the work is repeated (user 2026-12-23).

tools/worked.py keeps records of what was tried (way, outcome, why, evidence, files, error, tokens) in .local/worked
of the main checkout and turns them into short advice. handoff.py yield --failed-way and release --done write them by
themselves; claim, check, the brief and the advisor question show them. Everything here runs in a temporary folder,
so this check never writes into the real store. Each item is a case that must fail when the rule is broken.
"""
import io
import json
import os
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Worked memory: earlier tries on the same files or error are shown, with evidence, before work repeats"
SLOW = False

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ERR_A = 'TimeoutError: no reply after 12.5 s from "COM7" at C:\\Users\\a\\mice\\tools\\x.py line 40, 10:22:01, id 0x3fa9'
ERR_B = "TimeoutError: no reply after 9 s from 'COM3' at /home/b/repo/tools/x.py line 7, 23:01:59, id 0x77"
TASK = ("# Fix the flaky timer\n\nOwner: \nConversation: \nLease-until: \nStatus: doing\nUpdated: 2026-12-02 10:00 +0700\n"
        "Branch: claude/t\nLast commit: aaaa1111\n\n## Goal\nfix it\n\n## Doing now\nFiles: `tools/x.py`\n\n## Next\n1. a\n")


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import worked as W
    tmp = Path(tempfile.mkdtemp(prefix="qc_worked_"))
    _records(t, W, tmp / "a")
    _match(t, W, tmp / "b")
    _old(t, W, tmp / "c")
    _writers(t, W, tmp / "d")
    _hooks(t, W, tmp / "e")


def _rec(W, root, **kw):
    base = dict(task="t", agent="qc", way="Raise the serial timeout to 30 s", outcome="failed", why="still times out",
                evidence="PR #1", files=["tools/x.py"], error=ERR_A)
    base.update(kw)
    return W.record(root, **base)


def _refused(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return ""


def _records(t, W, root):
    root.mkdir(parents=True)
    t.ok(W.store_path(root) == root / ".local" / "worked" / "records.jsonl", "the store is .local/worked of the given root",
         str(W.store_path(root)))
    t.ok("evidence" in _refused(lambda: _rec(W, root, evidence="  ")), "a record with no evidence is refused")
    t.ok("secret" in _refused(lambda: _rec(W, root, why="key sk-" + "a" * 24)), "a record holding a secret is refused")
    t.ok(not W.store_path(root).exists(), "refused records write nothing", W.store_path(root))
    _rec(W, root, units=1200)
    W.store_path(root).open("a", encoding="utf-8").write("{broken line\n")
    _rec(W, root, evidence="PR #2", units=800)
    rows = W.load(root)
    t.ok(len(rows) == 2 and rows[0]["units"] == 1200, "an unreadable line is skipped, the good ones stay", rows)
    t.ok("{broken line" in W.store_path(root).read_text(encoding="utf-8"), "an unreadable line is never deleted")
    t.eq(len(W.load(root)), len((_rec(W, root, evidence="PR #2", units=800), W.load(root))[1]),
         "the same task, way, outcome and evidence twice is one record")
    trust = [W.group(W.load(root))[0]["trust"]]
    _rec(W, root, outcome="worked", why="", evidence="PR #3")
    lesson = W.group(W.load(root))[0]
    trust.append(lesson["trust"])
    t.ok(abs(trust[0] - 0.25) < 1e-9 and abs(trust[1] - 0.4) < 1e-9 and lesson["last"] == "worked",
         "two failures then a success: trust 25% -> 40%, last outcome worked", trust)
    text = W.wording(lesson)
    t.ok(text.startswith("Mixed (1 worked, 2 failed, trust 40%), last time it worked: Raise the serial timeout"),
         "mixed counts give the mixed wording, never one flag", text)
    t.contains(text, "Cost: 2000 tokens", "the tokens spent are added up and shown")


def _match(t, W, root):
    root.mkdir(parents=True)
    t.eq(W.error_key(ERR_A), W.error_key(ERR_B), "the same error with other numbers, quotes, times and paths has one key")
    t.ok(W.error_key(ERR_A) != W.error_key("KeyError: 'port' in tools/x.py"), "another error has another key",
         W.error_key(ERR_A))
    _rec(W, root, way="Retry the port open three times", why="the port stays busy", evidence="PR #7", files=["tools/a.py"])
    for i in range(4):
        _rec(W, root, way="Way %d that worked" % i, outcome="worked", evidence="PR #%d" % (20 + i),
             files=["tools/f%d.py" % i], error="")
    got = W.advice(root, [], ERR_B)
    t.ok(got.startswith("Tried before") and "Tried before and failed (1 time, PR #7): Retry the port open three times. "
         "Why: the port stays busy. Not a ban: do it again only with a new reason." in got,
         "the same error on another line and PC finds the failed way, with evidence and why", got)
    t.eq(W.advice(root, ["tools/other.py"], "KeyError: 'x'"), "", "an unrelated file and error match nothing")
    t.eq(W.advice(root, [], "", systems=["agents"]), "", "a subsystem alone (score 1) is below the bar of 3")
    got = W.advice(root, ["tools/f0.py"])
    t.ok("Worked before (PR #20): Way 0 that worked." in got and "Way 1" not in got, "one shared file finds its lesson only", got)
    many = ["tools/f%d.py" % i for i in range(4)] + ["tools/a.py"]
    got = W.advice(root, many, ERR_A)
    t.ok(got.count("\n- ") == 3 and len(got) <= 900, "at most 3 lessons and 900 characters", got)
    t.ok(got.index("Retry the port") < got.index("Way"), "the best match (error + file) comes first", got)
    long_way = "Rewrite the whole scheduler " + "very " * 300
    _rec(W, root, way=long_way, files=["tools/f0.py"], error="")
    got = W.advice(root, ["tools/f0.py"], max_chars=300)
    t.ok(0 < len(got) <= 300, "the text never exceeds its limit, even for one long lesson", len(got))


def _git(root, *args):
    return subprocess.run(["git", "-c", "user.name=qc", "-c", "user.email=qc@localhost"] + list(args), cwd=str(root),
                          capture_output=True, text=True, creationflags=NO_WINDOW)


def _old(t, W, root):
    root.mkdir(parents=True)
    (root / "tools").mkdir()
    if _git(root, "init", "-q").returncode != 0:
        t.give_up("git is needed for the 'may be old' case")
    (root / "tools" / "x.py").write_text("a = 1\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "one")
    rec = _rec(W, root)
    t.ok(rec["blobs"].get("tools/x.py"), "a record keeps the git blob hash of its files at HEAD", rec["blobs"])
    got = W.advice(root, ["tools/x.py"])
    t.ok(got and "may be old" not in got, "an unchanged file: the lesson is current", got)
    (root / "tools" / "x.py").write_text("a = 2\n", encoding="utf-8")
    _git(root, "commit", "-q", "-am", "two")
    got = W.advice(root, ["tools/x.py"])
    t.contains(got, "(may be old: tools/x.py changed since)", "a changed file marks the lesson old")


def _writers(t, W, root):
    root.mkdir(parents=True)
    code = ("import sys; sys.path.insert(0, %r); import worked\n"
            "for i in range(40):\n"
            "    worked.record(%r, task='t', agent=sys.argv[1], way='way %%s %%d' %% (sys.argv[1], i), outcome='failed',"
            " why='x' * 300, evidence='PR #9', files=['tools/x.py'])\n") % (str(F.CODE / "tools"), str(root))
    procs = [subprocess.Popen([sys.executable, "-c", code, "w%d" % n], creationflags=NO_WINDOW) for n in range(3)]
    codes = [p.wait(timeout=120) for p in procs]
    lines = W.store_path(root).read_text(encoding="utf-8").splitlines()
    good = [json.loads(x) for x in lines]
    t.ok(codes == [0, 0, 0] and len(good) == 120 and len({r["way"] for r in good}) == 120,
         "three processes writing at once: 120 whole records, none lost or mixed", (codes, len(lines)))


def _hooks(t, W, root):
    sys.path.insert(0, str(F.CODE / "tools"))
    import ai_advisor
    import handoff
    import handoff_brief
    tasks = root / "handoff" / "tasks"
    tasks.mkdir(parents=True)
    f = tasks / "t.md"
    f.write_text(TASK, encoding="utf-8")
    old = (handoff.ROOT, handoff.TASKS, handoff._truth, os.environ.get("MICE_NO_AUTO_WATCH"))
    handoff.ROOT, handoff.TASKS = root, tasks
    handoff._truth = lambda path, agent, now: handoff._lease().Task(path.stem, path.read_text(encoding="utf-8"))
    os.environ["MICE_NO_AUTO_WATCH"] = "1"

    def call(*argv):
        out, err = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                handoff.main(list(argv))
            return 0, out.getvalue(), err.getvalue()
        except SystemExit as e:
            return (e.code if isinstance(e.code, int) else 1), out.getvalue(), err.getvalue() + str(e.code)
    try:
        call("yield", "t", "--agent", "qc:A", "--reason", "low quota")
        t.eq(W.load(root), [], "a yield for quota or a limit records nothing")
        rc, out, err = call("yield", "t", "--agent", "qc:A", "--reason", "the lock still races", "--failed-way",
                            "Retry the lock three times")
        rows = W.load(root)
        t.ok(rc == 0 and len(rows) == 1 and rows[0]["outcome"] == "failed" and rows[0]["why"] == "the lock still races"
             and rows[0]["evidence"] == "aaaa1111" and rows[0]["files"] == ["tools/x.py"],
             "yield --failed-way records failed: reason as why, last commit as evidence, the task's files", rows)
        rc, out, err = call("check", "t", "--agent", "qc:B")
        t.ok(rc == 0 and out.startswith("CLAIM") and "Retry the lock three times" in err and "Retry" not in out,
             "check: stdout starts with the verdict, the earlier try goes to stderr", (out, err))
        rc, out, err = call("claim", "t", "--agent", "qc:B")
        t.ok(rc == 0 and "claimed by qc:B" in out and "Tried before and failed" in err, "claim shows the earlier try", (out, err))
        rc, out, err = call("check", "t", "--agent", "qc:C")
        t.ok(rc != 0 and "HANDS_OFF" in out and "Retry" not in err, "no advice on HANDS_OFF", (out, err))
        brief = handoff_brief.build_task_brief(root, f)
        t.ok("## Tried before" in brief and "Retry the lock three times" in brief, "the brief for dispatched workers carries it", brief)
        rc, out, err = call("release", "t", "--agent", "qc:B", "--done")
        rows = W.load(root)
        t.ok(rc == 0 and len(rows) == 2 and rows[1]["outcome"] == "worked" and rows[1]["way"] == "Fix the flaky timer",
             "release --done records worked with the task title as the way", rows)
        q = ai_advisor.with_tried("Which lock fits?", ["tools/x.py"], "", False, root)
        t.ok(q.startswith("Tried before") and q.endswith("\n\nWhich lock fits?"), "the advisor question gets the text above it", q)
        t.eq(ai_advisor.with_tried("Which lock fits?", ["tools/x.py"], "", True, root), "Which lock fits?",
             "--raw keeps the exact prompt")
        t.eq(ai_advisor.with_tried("Which lock fits?", [], "", False, root), "Which lock fits?",
             "no --files and no --error: the question is unchanged")
        f.write_text(TASK, encoding="utf-8")
        store = W.store_path(root)
        store.rename(store.with_name("saved.jsonl"))
        store.mkdir()                                                    # a store that cannot be read at all
        rc, out, err = call("claim", "t", "--agent", "qc:D")
        t.ok(rc == 0 and "claimed by qc:D" in out and "worked memory not read" in err,
             "claim still works when the store is broken, and says so in one line", (out, err))
    finally:
        handoff.ROOT, handoff.TASKS, handoff._truth = old[:3]
        if old[3] is None:
            os.environ.pop("MICE_NO_AUTO_WATCH", None)
        else:
            os.environ["MICE_NO_AUTO_WATCH"] = old[3]
