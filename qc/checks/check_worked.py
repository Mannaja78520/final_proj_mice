"""Worked memory: what was tried on which files is shown before the work is repeated (user 2026-12-23).

tools/worked.py keeps records of what was tried (way, outcome, why, evidence, files, error, tokens) in .local/worked
of the main checkout and turns them into short advice. handoff.py yield --failed-way and release --done write them by
themselves; claim, check, the brief and the advisor question show them. AI Watch adds what became of the jobs it runs:
merged = worked, going round in circles = failed, and nothing for limits, stalls, faults of the CLI or a pause. Everything here runs in a temporary folder,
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
    _watcher(t, W, tmp / "f")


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
    _rec(W, root, way="แก้บั๊กปุ่มหยุด", outcome="failed", why="ปุ่มยังค้าง", evidence="PR #12",
         files=["tools/th.py"], error="")
    _rec(W, root, way="เปลี่ยนเวลาตอบสนอง", outcome="worked", why="", evidence="PR #13",
         files=["tools/th.py"], error="")
    thai_ls = [ls for ls in W.group(W.load(root)) if ls["files"] == ["tools/th.py"]]
    t.ok(len(thai_ls) == 2 and {ls["way"] for ls in thai_ls} == {"แก้บั๊กปุ่มหยุด", "เปลี่ยนเวลาตอบสนอง"},
         "unrelated Thai lessons on the same file stay separate instead of merging to an empty key", thai_ls)
    t.ok(W._way_key("แก้ปุ่ม") != W._way_key("แก่ปุ่ม") and W._way_key("แก้ปุ่ม!") == W._way_key("แก้ปุ่ม"),
         "Thai tone marks stay distinct while punctuation is ignored",
         (W._way_key("แก้ปุ่ม"), W._way_key("แก่ปุ่ม")))


def _match(t, W, root):
    root.mkdir(parents=True)
    shared = ["docs/CHANGELOG.md", "docs/changelog/entries/2026-12-24-a.md", "docs/systems/tools.md", "docs/systems.json"]
    rec = _rec(W, root / "shared", files=shared + ["tools/x.py"], error="")
    t.eq(rec["files"], ["tools/x.py"], "files that nearly every change touches are not kept with a lesson")
    t.eq(W.advice(root / "shared", shared), "", "two changes that share only the change log do not see each other's lessons")
    _rec(W, root / "overlap", files=["tools/x.py", "tools/y.py"], error="")
    _rec(W, root / "overlap", files=["tools/x.py"], outcome="worked", why="", evidence="PR #2", error="")
    _rec(W, root / "overlap", files=["tools/z.py"], evidence="PR #3", error="")
    got = W.group(W.load(root / "overlap"))
    t.ok([(g["worked"], g["failed"], g["files"]) for g in got] == [(1, 1, ["tools/x.py", "tools/y.py"]), (0, 1, ["tools/z.py"])],
         "the same way on overlapping files is one lesson; on other files it stays its own", got)
    (root / "docs").mkdir()
    (root / "docs" / "systems.json").write_text(
        json.dumps({"systems": [{"id": "agents", "files": ["tools/a.py", "tools/f0.py"]}]}), encoding="utf-8")
    t.eq(W.error_key(ERR_A), W.error_key(ERR_B), "the same error with other numbers, quotes, times and paths has one key")
    t.ok(W.error_key(ERR_A) != W.error_key("KeyError: 'port' in tools/x.py"), "another error has another key",
         W.error_key(ERR_A))
    rec_a = _rec(W, root, way="Retry the port open three times", why="the port stays busy", evidence="PR #7",
                 files=["tools/a.py"])
    t.eq(rec_a["systems"], ["agents"], "docs/systems.json tags the recorded lesson with its subsystem")
    for i in range(4):
        _rec(W, root, way="Way %d that worked" % i, outcome="worked", evidence="PR #%d" % (20 + i),
             files=["tools/f%d.py" % i], error="")
    got = W.advice(root, [], ERR_B)
    t.ok(got.startswith("Tried before") and "Tried before and failed (1 time, PR #7): Retry the port open three times. "
         "Why: the port stays busy. Not a ban: do it again only with a new reason." in got,
         "the same error on another line and PC finds the failed way, with evidence and why", got)
    long_a = ("at C:\\Users\\a\\very_long_directory_name_here\\mice\\tools\\deep.py line 10; " * 7) + "RuntimeError: unique tail 42"
    long_b = ("at /home/b/very_long_directory_name_here/mice/tools/deep.py line 99; " * 7) + "RuntimeError: unique tail 7"
    _rec(W, root, way="Patch the deep frame loop", why="still crashes", evidence="PR #11",
         files=["tools/deep.py"], error=long_a)
    got_long = W.advice(root, [], long_b)
    t.contains(got_long, "Patch the deep frame loop",
               "an error longer than 400 chars keeps its full error_key and still matches itself")
    t.eq(W.advice(root, ["tools/other.py"], "KeyError: 'x'"), "", "an unrelated file and error match nothing")
    t.eq(W.advice(root, [], "", systems=["agents"]), "", "a subsystem alone (score 1) is below the bar of 3")
    s_with = W.match(root, ["tools/f0.py"], "", systems=["agents"])[0][0]
    s_without = W.match(root, ["tools/f0.py"], "", systems=[])[0][0]
    t.ok(s_with == 4 and s_without == 3, "matching subsystem actually adds +1 (4 vs 3) while subsystem alone stays below 3",
         (s_with, s_without))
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
    _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    (root / "handoff" / "tasks").mkdir(parents=True)
    task_file = root / "handoff" / "tasks" / "t.md"
    task_file.write_text(TASK, encoding="utf-8")
    _git(root, "add", "handoff/tasks/t.md")
    _git(root, "commit", "-q", "-m", "task only")
    t.eq(W.branch_files(root), [], "branch_files excludes handoff/tasks/ when only the task file changed")
    (root / "tools" / "x.py").write_text("a = 3\n", encoding="utf-8")
    _git(root, "add", "tools/x.py")
    _git(root, "commit", "-q", "-m", "code change")
    bf = W.branch_files(root)
    t.eq(bf, ["tools/x.py"], "branch_files returns changed code files without handoff/tasks/")
    _rec(W, root, way="Use a monotonic deadline", outcome="worked", why="", evidence="PR #14", files=bf, error="")
    task_file.write_text(TASK + "\nupdated\n", encoding="utf-8")
    _git(root, "add", "handoff/tasks/t.md")
    _git(root, "commit", "-q", "-m", "claim update")
    got_fresh = W.advice(root, ["tools/x.py"])
    fresh_line = next((ln for ln in got_fresh.splitlines() if "Use a monotonic deadline" in ln), "")
    t.ok(bool(fresh_line) and "may be old" not in fresh_line,
         "a later commit to handoff/tasks/ never marks a code lesson old", got_fresh)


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
        # Branch-only task checked from main: path does not exist on disk, text comes from _truth()
        handoff._truth = lambda path, agent, now: handoff._lease().Task(path.stem, TASK)
        rc, out, err = call("check", "branch_only", "--agent", "qc:B")
        t.ok(rc == 0 and out.startswith("CLAIM") and "Retry the lock three times" in err
             and "worked memory not read" not in err,
             "check on a branch-only task uses task.text from _truth() instead of reading disk", (out, err))
        handoff._truth = lambda path, agent, now: handoff._lease().Task(path.stem, path.read_text(encoding="utf-8"))
        rc, out, err = call("claim", "t", "--agent", "qc:B")
        t.ok(rc == 0 and "claimed by qc:B" in out and "Tried before and failed" in err, "claim shows the earlier try", (out, err))
        rc, out, err = call("check", "t", "--agent", "qc:C")
        t.ok(rc != 0 and "HANDS_OFF" in out and "Retry" not in err, "no advice on HANDS_OFF", (out, err))
        brief = handoff_brief.build_task_brief(root, f)
        t.ok("## Tried before" in brief and "Retry the lock three times" in brief, "the brief for dispatched workers carries it", brief)
        full = TASK + "".join("\n## %s\n%s\n" % (s, "word " * 200) for s in handoff_brief.SECTIONS if s not in TASK)
        f.write_text(full, encoding="utf-8")
        brief = handoff_brief.build_task_brief(root, f)
        t.ok("(truncated)" in brief and "Retry the lock three times" in brief,
             "a full-size task whose brief is cut still carries the earlier try", brief)
        f.write_text(TASK, encoding="utf-8")
        call("claim", "t", "--agent", "qc:B")
        rc, out, err = call("release", "t", "--agent", "qc:B", "--done")
        rows = W.load(root)
        t.ok(rc == 0 and len(rows) == 2 and rows[1]["outcome"] == "worked" and rows[1]["way"] == "Fix the flaky timer",
             "release --done records worked with the task title as the way", rows)
        f.write_text(TASK, encoding="utf-8")
        rc, out, err = call("release", "t", "--agent", "qc:B", "--done", "--way", "Retry the lock three times")
        got = [g for g in W.group(W.load(root)) if g["way"] == "Retry the lock three times"]
        t.ok(rc == 0 and len(got) == 1 and (got[0]["worked"], got[0]["failed"]) == (1, 1),
             "yield --failed-way, then release --done --way: the commands themselves move the trust", (err, got))
        f.write_text(TASK, encoding="utf-8")
        rc, out, err = call("yield", "t", "--agent", "qc:B", "--reason", "low quota")
        t.ok(rc == 0 and "--failed-way" in err, "a yield without --failed-way says how to write a failure down", err)
        # Thai text on piped Windows cp1252 stderr must never crash yield, check, or claim
        f.write_text(TASK, encoding="utf-8")

        def call_cp1252(*argv):
            out_b, err_b = io.StringIO(), io.BytesIO()
            err_w = io.TextIOWrapper(err_b, encoding="cp1252", errors="strict")
            try:
                with redirect_stdout(out_b), redirect_stderr(err_w):
                    handoff.main(list(argv))
                err_w.flush()
                return 0, out_b.getvalue(), err_b.getvalue().decode("cp1252", errors="replace")
            except SystemExit as e:
                err_w.flush()
                return (e.code if isinstance(e.code, int) else 1), out_b.getvalue(), err_b.getvalue().decode("cp1252", errors="replace")
            except UnicodeEncodeError as e:
                return 99, out_b.getvalue(), "UnicodeEncodeError: %s" % e

        rc, out, err = call_cp1252("yield", "t", "--agent", "qc:E", "--reason", "ยังค้าง", "--failed-way", "แก้บั๊กปุ่มหยุด")
        t.ok(rc == 0 and "worked memory not recorded" not in err and "UnicodeEncodeError" not in err,
             "yield --failed-way with Thai text never fails on cp1252 stderr", (rc, err))
        rc, out, err = call_cp1252("check", "t", "--agent", "qc:F")
        t.ok(rc == 0 and out.startswith("CLAIM") and "Tried before" in err and "UnicodeEncodeError" not in err,
             "check with Thai advice never crashes on cp1252 stderr", (rc, out, err))
        rc, out, err = call_cp1252("claim", "t", "--agent", "qc:F")
        t.ok(rc == 0 and "claimed by qc:F" in out and "Tried before" in err and "UnicodeEncodeError" not in err,
             "claim with Thai advice never crashes on cp1252 stderr", (rc, out, err))
        q = ai_advisor.with_tried("Which lock fits?", ["tools/x.py"], "", False, root)
        t.ok(q.startswith("Tried before") and q.endswith("\n\nWhich lock fits?"), "the advisor question gets the text above it", q)
        t.eq(ai_advisor.with_tried("Which lock fits?", ["tools/x.py"], "", True, root), "Which lock fits?",
             "--raw keeps the exact prompt")
        t.eq(ai_advisor.with_tried("Which lock fits?", [], "", False, root), "Which lock fits?",
             "no --files and no --error: the question is unchanged")
        # ai_advisor.main() must give a.cwd as root to with_tried()
        from types import SimpleNamespace
        from limitwatch.agents import AgentRegistry
        _rec(W, root, way="Unique advisor cwd way", outcome="failed", why="still fails",
             evidence="PR #19", files=["tools/advisor_cwd_only.py"], error="")
        seen_q = []
        old_adv = (ai_advisor.build_cmd, ai_advisor.subprocess.run, ai_advisor.shutil.which,
                   AgentRegistry.enabled, sys.argv)
        try:
            def fake_build(prov, question, cwd, lines=25, raw=False, plan=False):
                seen_q.append(question)
                return ["fake_advisor"]
            ai_advisor.build_cmd = fake_build
            ai_advisor.subprocess.run = lambda *a, **kw: SimpleNamespace(returncode=0, stdout="ok\n", stderr="")
            ai_advisor.shutil.which = lambda x: x
            AgentRegistry.enabled = lambda self, p: True
            sys.argv = ["ai_advisor.py", "--provider", "gemini", "--cwd", str(root),
                        "--files", "tools/advisor_cwd_only.py", "--ask", "Which lock fits?"]
            out_w = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            try:
                with redirect_stdout(out_w):
                    ai_advisor.main()
            except SystemExit as e:
                adv_rc = e.code
            else:
                adv_rc = 0
        finally:
            (ai_advisor.build_cmd, ai_advisor.subprocess.run, ai_advisor.shutil.which,
             AgentRegistry.enabled, sys.argv) = old_adv
        t.ok(adv_rc == 0 and seen_q and seen_q[0].startswith("Tried before") and "Unique advisor cwd way" in seen_q[0],
             "ai_advisor.main() gives --cwd as root to with_tried()", (adv_rc, seen_q))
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


def _watcher(t, W, tmp):
    """AI Watch writes the outcome of its own jobs: real repo and processes, fake AI, clock and tokens."""
    import datetime as dt
    sys.path.insert(0, str(F.CODE / "qc" / "checks"))
    import check_ai_completion as CC
    from check_token_budget import row, usage
    tmp.mkdir(parents=True)
    at = lambda minutes: CC.NOW + dt.timedelta(minutes=minutes)                                   # noqa: E731

    def world(name, mode="mute", code=True, agent="claude", on_main=False, title="demo"):
        """A job whose branch holds a committed code file, so that only the outcome decides if a record is written.
        on_main: the file exists on main first, so the branch changes it."""
        w = CC.World(tmp, name)
        if on_main:
            CC._git(w.repo, "checkout", "-q", "main")
            (w.repo / "tools").mkdir()
            (w.repo / "tools" / "x.py").write_text("a = 0\n", newline="\n")
            CC._git(w.repo, "add", "-A")
            CC._git(w.repo, "commit", "-qm", "first version")
            CC._git(w.repo, "push", "-q", "origin", "main")
            CC._git(w.repo, "checkout", "-q", "claude/demo")
            CC._git(w.repo, "merge", "-q", "--no-edit", "main")
        if title != "demo":
            w.task.write_text(w.task.read_text().replace("# demo", "# " + title), newline="\n")
        if code:
            (w.repo / "tools").mkdir(exist_ok=True)
            (w.repo / "tools" / "x.py").write_text("a = 1\n", newline="\n")
            CC._git(w.repo, "add", "-A")
            CC._git(w.repo, "commit", "-qm", "code")
            CC._git(w.repo, "push", "-q")
        w.start(mode, agent=agent)
        return w

    def spend(w, tokens, minutes=0):
        path = w.d.completion.usage_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row("demo", usage(tokens), ts=at(minutes).isoformat())) + "\n")

    def merged_pr(w, minutes):
        head = CC._git(w.repo, "rev-parse", "HEAD").strip()
        w.jobs["demo"].update(pr_number=minutes, pr_head=head)
        w.d._cloud_delivery = True
        w.d._merged_prs[minutes] = {"number": minutes, "headRefName": "claude/demo", "headRefOid": head,
                                   "baseRefName": "main", "isCrossRepository": False,
                                   "mergedAt": at(minutes).isoformat(), "mergeCommit": {"oid": head}}

    def merge(w, minutes):
        w.stop_all()  # The watcher follows a merge after the worker exits and closes its logs.
        merged_pr(w, minutes)
        w.jobs["demo"].update(awaiting_merge=True)
        w.d.check_auto_jobs(at(minutes + 1))

    def loop(w, minutes):
        w.d.completion.looping = lambda job, now: "3 checkpoints of talk"
        w.d.check_auto_jobs(at(minutes))
        del w.d.completion.looping

    real = W.store_path(F.CODE)
    before = real.read_bytes() if real.exists() else None
    worlds = []
    try:
        w = world("fail-then-merge")
        worlds.append(w)
        spend(w, 3_000_000)
        loop(w, 3)
        got = W.load(w.repo)
        t.eq([(r["outcome"], r["way"], r["files"], r["units"]) for r in got], [("failed", "demo", ["tools/x.py"], 3_000_000)],
             "going round in circles writes one failed record with its files and tokens")
        t.ok(got and "claude/demo@" in got[0]["evidence"] and "checkpoints" in got[0]["why"], "it names branch, commit and reason", got)
        t.eq(got and got[0]["blobs"], {"tools/x.py": None}, "a failed try keeps the versions it started from, not its unmerged ones")
        spend(w, 2_000_000, 5)
        merge(w, 6)
        got = W.load(w.repo)
        t.eq([(r["outcome"], r["units"]) for r in got], [("failed", 3_000_000), ("worked", 2_000_000)],
             "the merge writes one worked record with only the tokens since the failure")
        one = W.group(got)
        t.eq([(x["worked"], x["failed"], x["units"]) for x in one], [(1, 1, 5_000_000)], "both are one lesson and no token counts twice")

        w = world("said-already")
        worlds.append(w)
        W.record(w.repo, task="demo", agent="claude", way="Use a queue", outcome="worked", why="", evidence="abc1234", files=["tools/x.py"])
        spend(w, 1_000_000)
        merge(w, 6)
        t.eq([(r["way"], r["evidence"], r["units"]) for r in W.load(w.repo)], [("Use a queue", "abc1234", 1_000_000)],
             "release --done and the merge are one success, and it gets its tokens")

        w = world("repair-after-done")
        worlds.append(w)
        W.record(w.repo, task="demo", agent="claude", way="Use a queue", outcome="worked", why="", evidence="abc1234", files=["tools/x.py"])
        spend(w, 1_000_000)
        loop(w, 3)
        spend(w, 2_000_000, 5)
        merge(w, 6)
        got = W.load(w.repo)
        t.eq([(r["way"], r["outcome"], r["units"]) for r in got], [("Use a queue", "worked", 2_000_000), ("demo", "failed", 1_000_000)],
             "a failed repair between release --done and the merge does not make a second success")
        w.d._merged_prs.clear()                                                     # the task is opened again and merged again
        w.task.write_text(CC.TASK, newline="\n")
        CC._git(w.repo, "commit", "-qam", "open again")
        w.start("mute")
        spend(w, 4_000_000, 20)
        merge(w, 25)
        t.eq([(r["outcome"], r["units"]) for r in W.load(w.repo)][2:], [("worked", 4_000_000)],
             "a second delivery of a reopened task is its own success")

        w = world("older-delivery")                                                 # a person finished it once, in a chat
        worlds.append(w)
        W.record(w.repo, task="demo", agent="claude", way="First fix", outcome="worked", why="", evidence="aaa1111",
                 files=["tools/x.py"], at=at(-600).isoformat())
        spend(w, 4_000_000)
        merge(w, 6)
        t.eq([(r["way"], r["evidence"][:7], r["units"]) for r in W.load(w.repo)], [("First fix", "aaa1111", None), ("demo", "claude/", 4_000_000)],
             "a success of an older delivery keeps its own record and gets no foreign tokens")

        w = world("silent-ai-twice", title="Use a queue")                           # its AI never reports tokens
        worlds.append(w)
        merge(w, 6)
        w.d._merged_prs.clear()
        w.task.write_text(CC.TASK, newline="\n")
        CC._git(w.repo, "commit", "-qam", "open again")
        w.start("mute")
        w.d.state["deliveries"]["demo"] = at(10).isoformat()                         # start() always uses the same clock
        merge(w, 25)
        t.eq([(r["outcome"], r["units"]) for r in W.load(w.repo)], [("worked", None)] * 2,
             "two deliveries by an AI that reports no tokens are two successes")

        w = world("done-loop-merge", on_main=True, title="Use a queue")
        worlds.append(w)
        W.record(w.repo, task="demo", agent="claude", way="Use a queue", outcome="worked", why="", evidence="abc1234",
                 files=["tools/x.py"], at=at(1).isoformat())
        loop(w, 3)
        (w.repo / "tools" / "x.py").write_text("a = 2\n", newline="\n")
        CC._git(w.repo, "commit", "-qam", "repair")
        merge(w, 6)
        one = W.group(W.load(w.repo))
        t.eq([(x["worked"], x["failed"], x["last"]) for x in one], [(1, 1, "worked")],
             "a repair that failed before the merge is not the last word, also when no tokens were reported")
        t.eq(W.changed(w.repo, one[0]), None, "after the merge the lesson has the merged file versions, so it is not called old")

        w = world("repair-other-file", title="Use a queue")
        worlds.append(w)
        W.record(w.repo, task="demo", agent="claude", way="Use a queue", outcome="worked", why="", evidence="abc1234",
                 files=["tools/x.py"], at=at(1).isoformat())
        (w.repo / "tools" / "y.py").write_text("b = 1\n", newline="\n")
        CC._git(w.repo, "add", "tools/y.py")
        CC._git(w.repo, "commit", "-qm", "repair in another file")
        merge(w, 6)
        got = W.load(w.repo)
        t.eq([(r["files"], sorted(k for k, v in r["blobs"].items() if v)) for r in got], [(["tools/x.py", "tools/y.py"],) * 2],
             "a repair in another file is part of the lesson after the merge")

        w = world("seen-late", title="Use a queue")                                 # sent by hand, done before AI Watch woke up
        worlds.append(w)
        w.d.state["deliveries"].clear()
        W.record(w.repo, task="demo", agent="claude", way="Use a queue", outcome="worked", why="", evidence="abc1234",
                 files=["tools/x.py"], at=at(1).isoformat())
        job = w.d.state["auto_jobs"]["demo"]
        job["started_at"] = at(0).astimezone(dt.timezone.utc).isoformat()
        w.d.completion.start_record(job, at(2))
        merge(w, 6)
        t.eq([(r["way"], r["evidence"]) for r in W.load(w.repo)], [("Use a queue", "abc1234")],
             "a worker that finished before AI Watch saw it has one success, not two")

        for gone in (False, True):                                                  # a person finished it while the job waited
            w = world("done-elsewhere%d" % gone)
            worlds.append(w)
            w.d.is_done, w.d._requeue_task = (lambda task: True), (lambda *a, **k: True)
            w.d.completion._free = lambda *a, **k: True
            job = w.d.state["auto_jobs"]["demo"]
            if gone:                                                                # and closed it: its file is deleted
                CC._git(w.repo, "rm", "-qf", "handoff/tasks/demo.md")
            w.d.completion._start_next("demo", job, job["agent"], at(5), {}, "WAKE")
            t.eq(("demo" in w.d.state["deliveries"], "demo" in w.d.state["auto_jobs"]), (False, False),
                 "a task that somebody else finished ends its delivery (file deleted: %s)" % gone)
            rec = w.d.state["token_budget"]["demo"]
            t.eq((bool(rec.get("since")), rec.get("done")), (True, None),
                 "only a part of its tokens is known, so it is no history for the limit (file deleted: %s)" % gone)

        w = world("start-version", on_main=True)
        worlds.append(w)
        first, now_there = (CC._git(w.repo, "rev-parse", r + ":tools/x.py").strip() for r in ("origin/main", "HEAD"))
        loop(w, 3)
        t.ok(first != now_there and [r["blobs"] for r in W.load(w.repo)] == [{"tools/x.py": first}],
             "a failed try remembers the version main has, not its own", (first, now_there, W.load(w.repo)))

        w = world("file-deleted", title="Use a queue")
        worlds.append(w)
        loop(w, 3)
        CC._git(w.repo, "rm", "-qf", "handoff/tasks/demo.md")
        CC._git(w.repo, "commit", "-qm", "done")
        merge(w, 6)
        t.eq([(r["way"], r["outcome"]) for r in W.load(w.repo)], [("Use a queue", "failed"), ("Use a queue", "worked")],
             "the merge keeps the task title after its file was deleted")

        w = world("ended-merged", title="Use a queue")
        worlds.append(w)
        CC._git(w.repo, "rm", "-qf", "handoff/tasks/demo.md")
        CC._git(w.repo, "commit", "-qm", "done")
        w.stop_all()
        merged_pr(w, 2)
        w.d.check_auto_jobs(at(3))
        t.eq([(r["way"], r["outcome"], r["why"]) for r in W.load(w.repo)], [("Use a queue", "worked", "merged")],
             "a round that ends after its branch was merged writes one success")

        w = world("ended-done", mode="work")
        worlds.append(w)
        w.wait()
        w.d.check_auto_jobs(at(3))
        t.eq([(r["outcome"], r["why"]) for r in W.load(w.repo)], [("worked", "done and on origin")],
             "a round that ends with a pushed Status: done writes one success")

        w = world("running-over-limit")
        worlds.append(w)
        spend(w, 9_000_000)
        w.d.check_auto_jobs(at(3))
        t.eq([(r["outcome"], "nothing changed" in r["why"], r["units"]) for r in W.load(w.repo)], [("failed", True, 9_000_000)],
             "a running round over its limit with nothing changed writes one failed record")

        w = world("failed-way")
        worlds.append(w)
        W.record(w.repo, task="demo", agent="claude", way="Raise the timeout", outcome="failed", why="no", evidence="abc1234", files=["tools/x.py"])
        merge(w, 6)
        t.eq([(r["way"], r["outcome"]) for r in W.load(w.repo)], [("Raise the timeout", "failed"), ("demo", "worked")],
             "a way that failed is not called good because the task was merged later")

        w = world("over-limit")
        worlds.append(w)
        spend(w, 9_000_000)
        w.stop_all()
        w.d.check_auto_jobs(at(3))
        t.eq([(r["outcome"], "nothing changed" in r["why"]) for r in W.load(w.repo)], [("failed", True)],
             "a finished round that spent its limit on nothing writes one failed record")

        # None of these says anything about the approach. The branch has a code file in every one.
        w = world("cli-fault")
        worlds.append(w)
        for i in range(1, 9):
            job = w.jobs.get("demo")
            if not job or not job.get("log"):
                break
            w.stop_all()
            Path(str(job["log"]) + ".err").write_text("unknown option --foo\n", encoding="utf-8")
            w.d.check_auto_jobs(at(i * 10))
        seen = "\n".join(w.events)
        t.ok("SAME_ERROR" in seen, "control: the CLI really failed the same way twice", seen)
        t.eq(W.load(w.repo), [], "a CLI that cannot start is not blamed on the files")

        w = world("give-up")
        worlds.append(w)
        w.d.completion._give_up("demo", w.jobs["demo"], at(3))
        t.ok("demo" not in w.jobs and not W.load(w.repo), "giving up adds nothing to the failures already written", W.load(w.repo))

        w = world("limit")
        worlds.append(w)
        w.state.setdefault("limited", {})["claude"] = at(200).isoformat()
        w.d.check_auto_jobs(at(3))
        t.ok(any("NEAR_LIMIT" in e for e in w.events) and not W.load(w.repo), "a usage limit writes nothing", "\n".join(w.events))

        w = world("stall")
        worlds.append(w)
        w.d.check_auto_jobs(at(1))
        w.d.check_auto_jobs(at(300))
        seen = "\n".join(w.events)
        t.ok("STALL" in seen, "control: the job really stalled", seen)
        t.eq(W.load(w.repo), [], "a stall writes nothing")

        w = world("provider-off", agent="codex")
        worlds.append(w)
        w.reg.control_dir = tmp / "switches"
        for a in ("codex", "claude", "gemini"):
            w.reg.set_enabled(a, False)
        w.d.check_auto_jobs(at(3))
        t.ok(any("PROVIDER_OFF" in e for e in w.events) and not W.load(w.repo), "an AI that is switched off writes nothing", "\n".join(w.events))

        w = world("transient")
        worlds.append(w)
        spend(w, 9_000_000)
        w.stop_all()
        Path(str(w.jobs["demo"]["log"]) + ".err").write_text("503 Service Unavailable\n", encoding="utf-8")
        said = []
        classify = w.d.failover.classify
        w.d.failover.classify = lambda *a: said.append(classify(*a)) or said[-1]
        w.d.check_auto_jobs(at(3))
        t.ok(set(said) == {"transient"} and not W.load(w.repo), "a network fault writes nothing", (said, w.events))

        w = world("fold")
        worlds.append(w)
        (w.repo / "tools" / "y.py").write_text("b = 1\n", newline="\n")
        CC._git(w.repo, "add", "-A")
        CC._git(w.repo, "commit", "-qm", "progress")
        spend(w, 9_000_000)
        w.d.check_auto_jobs(at(3))
        t.ok(w.state["token_budget"]["demo"].get("folds") == 1 and not W.load(w.repo), "a fold back into the queue writes nothing", "\n".join(w.events))

        w = world("paused")
        worlds.append(w)
        w.task.write_text(w.task.read_text().replace("Queue: auto", "Queue: paused"), newline="\n")
        w.d.check_auto_jobs(at(3))
        t.ok(any("PAUSED" in e for e in w.events) and not W.load(w.repo), "a pause writes nothing", "\n".join(w.events))

        w = world("no-code", code=False)
        worlds.append(w)
        merge(w, 6)
        t.ok(any("AUTO_DONE" in e for e in w.events) and not W.load(w.repo), "a branch without own files writes nothing")

        w = world("other-branch")
        worlds.append(w)
        CC._git(w.repo, "checkout", "-q", "-b", "someone-else")
        merge(w, 6)
        t.eq(W.load(w.repo), [], "a folder that now holds another branch is not read as this job's work")

        w = world("broken")
        worlds.append(w)
        W.store_path(w.repo).mkdir(parents=True)
        merge(w, 6)
        t.ok("demo" not in w.jobs and any("WORKED_ERROR" in e for e in w.events) and any("AUTO_DONE" in e for e in w.events),
             "a broken store is one line and the job still ends", "\n".join(w.events))
    finally:
        for w in worlds:
            w.stop_all()
    t.ok((real.read_bytes() if real.exists() else None) == before, "the real store of this PC was not touched")
