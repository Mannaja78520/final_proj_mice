"""Work starts from a written plan (user 2026-12-23).

On 2026-12-23 most branches wrote the task file together with the code, or left the template text
in it. tools/plan_gate.py now answers "is there a plan" for the task tools and for this check.
The history cases run in throwaway git repositories; the last case judges this branch itself.
It proves that a plan was written, names the changed files and was argued with, not that it was good.
"""
import contextlib
import datetime as dt
import io
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import plan_gate as P  # noqa: E402

AREA = "tools"
TITLE = "a bigger change has a plan that covers it"
SLOW = False

PLAN = ("# t\n\nOwner:\n\n## Goal\nStop the camera page from going black.\n\n## Doing now\n"
        "Change stream.py so the boundary matches, then run check_camera_stream.\n")


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=qc", "-c", "user.email=qc@localhost",
                    "-c", "commit.gpgsign=false"] + list(args), check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def commit(root, files, gone=()):
    for name, text in files.items():
        path = root / {"task": "handoff/tasks/t.md", "entry": P.ENTRIES + "e.md"}.get(name, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for name in gone:
        (root / name).unlink()
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")


def judge(steps, start=None, gone=()):
    """branch_gap of a throwaway repository: `start` is main, each step one commit, then `gone` is deleted."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        git(root, "init", "-q")
        commit(root, start or {P.SELF: "x"})
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        for step in steps:
            commit(root, step)
        if gone:
            commit(root, {}, gone)
        return P.branch_gap(root)


def code(n, lines=1, folder="tools/x/"):
    return {"%sf%d.py" % (folder, i): "a = 1\n" * lines for i in range(n)}


def run(t):
    template = (F.CODE / "handoff" / "TEMPLATE.md").read_text(encoding="utf-8")
    t.eq(P.gap(template), "no goal", "the untouched template is not a plan")
    t.eq(P.gap(template.replace("<the user's ask, in their words if possible>", "Fix the camera")), "no plan",
         "a goal alone is not a plan")
    signs = P.plan_text("## Doing now\n1. Skip small (< 4 files) edits in tools/a.py.\n2. Route codex -> gemini in tools/d.py.\n")
    t.eq(P.uncovered(["tools/a.py", "tools/d.py"], signs), [], "'<' and '->' in a plan delete nothing")
    t.eq(P.gap(PLAN), "", "a goal and a real plan pass")
    t.eq(P.gap(PLAN.replace("\n", "\r\n")), "", "Windows line ends change nothing")
    t.eq(P.gap(PLAN.split("Change stream")[0] + "fix it\n"), "no plan", "two words are not a plan")

    plan = {"task": PLAN.replace("stream.py", "tools/x/")}
    named = {"task": PLAN.replace("stream.py", "f0.py, f1.py and tools/x/f2.py")}
    agreed = {"task": plan["task"] + "\n## Plan review\n- Round 1, gemini: APPROVE\n  - fine\n"}
    refused = plan["task"] + "\n## Plan review\n- Round 1, gemini: CHANGES\n  - no test\n"
    twice = refused + "- Round 2, gemini: CHANGES\n  - still no test\n"
    late = {"entry": "Late plan: urgent fix while the show was running\n"}
    langs = {"apps/a/lang/%s.json" % x: "{}\n" * 40 for x in ("en", "th", "ja", "zh")}
    risk = {"task": PLAN.replace("stream.py", "tools/handoff.py")}
    other = "handoff/tasks/other.md"
    elsewhere = PLAN.replace("stream.py", "tools/elsewhere.py") + "\n## Plan review\n- Round 1, gemini: APPROVE\n  - fine\n"
    big = {P.SELF: "x", "tools/x/old.py": "a = 1\n" * 200}
    cases = [
            ("three small files need no plan", [code(3)], ""),
            ("four files without a plan", [code(4)], "without a plan"),
            ("one file with 150 lines without a plan", [code(1, 150)], "without a plan"),
            ("one file with 149 lines", [code(1, 149)], ""),
            ("small commits that add up to four files", [{f: t} for f, t in code(4).items()], "without a plan"),
            ("four language files and two pages count as three", [dict(langs, **code(2))], ""),
            ("tests do not make a change bigger", [code(9, folder="qc/checks/")], ""),
            ("documents need no plan", [{"docs/a.md": "x\n" * 400}], ""),
            ("a package list counts", [{"requirements.lock": "x==1\n" * 200}], "without a plan"),
            ("plan first, code after", [plan, code(4)], ""),
            ("a small start, then the plan, then it grows", [code(2), plan, code(5)], ""),
            ("code first, plan after", [code(4), plan], "Late plan"),
            ("plan and code in one commit", [dict(plan, **code(4))], "Late plan"),
            ("template text is not a plan", [{"task": template}, code(4)], "without a plan"),
            ("a late plan that is written down", [code(4), dict(late, **plan)], ""),
            ("an empty late-plan line", [code(4), dict(plan, entry="Late plan: sorry\n")], "Late plan"),
            ("a file outside the plan", [named, code(4)], "does not name tools/x/f3.py"),
            ("the plan is extended for that file", [named, code(4), {"task": named["task"] + "Also f3.py, for the size.\n"}], ""),
            ("a one-word folder covers nothing", [{"task": PLAN.replace("stream.py", "tools/")}, code(4)], "does not name"),
            ("the generated AI brief does not count", [named, dict(code(3), **{P.BRIEF: "x"})], ""),
            ("eight files without a second AI", [plan, code(8)], "no other AI"),
            ("eight files and the other AI agreed", [agreed, code(8)], ""),
            ("one risky line without a second AI", [
                {"task": PLAN.replace("stream.py", "tools/handoff.py")}, {"tools/handoff.py": "x"}], "touches tools/handoff.py"),
            ("the reviewed plan of another task does not stand in", [
                {other: elsewhere}, risk, {"tools/handoff.py": "x"}], "no other AI"),
            ("the plan of another task does not make a late plan early", [
                {other: elsewhere}, code(4), plan], "Late plan"),
            ("a first plan that named other files is extended", [
                {"task": PLAN}, code(4), plan], ""),
            ("a reviewed task drops the finished files from its plan", [
                agreed, code(8), {"task": agreed["task"].replace("tools/x/", "tools/x/f7.py")}], ""),
            ("a file that left the plan before the review is not reviewed", [
                plan, {"task": agreed["task"].replace("tools/x/", "tools/x/f0.py")}, code(8)], "reviewed plan does not name"),
            ("the other AI refused once", [{"task": refused}, code(8)], "ask once more"),
            ("refused twice and nobody decided", [{"task": twice}, code(8)], "Plan decision"),
            ("refused twice and the decision is written", [
                {"task": twice + "Plan decision: man - keep it, the test runs on the robot\n"}, code(8)], "")]
    with ThreadPoolExecutor(8) as pool:      # git starts slowly on Windows
        answers = list(pool.map(lambda case: judge(case[1]), cases))
    for (label, _steps, says), said in zip(cases, answers):
        t.ok((says in said) if says else not said, "%s: %s" % (label, "refused" if says else "passes"), said)
    t.contains(judge([], big, ["tools/x/old.py"]), "without a plan", "deleting a 200-line file needs a plan")
    t.eq(judge([code(4)], {"docs/a.md": "old main"}), "", "a branch older than this gate is not judged")
    done = {P.SELF: "x", other: elsewhere.replace("Owner:", "Status: done").replace("tools/elsewhere.py", "tools/handoff.py")}
    t.contains(judge([{other: done[other] + "\n"}, risk, {"tools/handoff.py": "x"}], done), "no other AI",
               "the reviewed plan of a finished task does not stand in")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        git(root, "init", "-q")
        commit(root, {P.SELF: "x"})
        git(root, "checkout", "-q", "-b", "pr")
        git(root, "checkout", "-q", "--detach")
        commit(root, {"docs/a.md": "main moved"})
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(root, "checkout", "-q", "pr")
        git(root, "merge", "-q", "--no-ff", "--no-commit", "origin/main")
        commit(root, code(9))
        t.contains(P.branch_gap(root), "without a plan", "edits hidden inside a merge commit are judged")
    for subject, says in (("batch: #12", ""), ("Merge branch 'pr'", "without a plan")):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            git(root, "init", "-q")
            commit(root, {P.SELF: "x"})
            git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
            git(root, "checkout", "-q", "-b", "pr")
            commit(root, code(9))
            git(root, "checkout", "-q", "--detach", "origin/main")
            git(root, "merge", "-q", "--no-ff", "-m", subject, "pr")
            said = P.branch_gap(root)
            t.ok(says in said if says else not said, "a merge named '%s' is %s" % (
                subject, "judged" if says else "a batch, judged per pull request"), said)
    for path in P.RISK:
        t.ok((F.CODE / path).exists(), "risky path %s exists" % path)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root, asked = Path(tmp), []
        task = root / "handoff" / "tasks" / "t.md"
        task.parent.mkdir(parents=True)
        task.write_text(PLAN + "\n## Facts found\n- kept\n", encoding="utf-8")

        def ask(answers):
            def one(who, prompt, _root):
                asked.append(who)
                return answers.get(who, "")
            return one
        t.contains(P.review("t", "claude", root, ask({"codex": "I think it is fine"})), "refused",
                   "no verdict from anyone is not a pass")
        t.eq(asked, ["codex", "gemini", "claude"], "another vendor is asked before the writer's own AI")
        t.contains(P.review("t", "claude", root, ask({"gemini": "- no test\nVERDICT: CHANGES"})), "gemini says CHANGES",
                   "an AI that is out of quota is skipped")
        t.contains(P.review_gap(task.read_text(encoding="utf-8")), "ask once more", "one refusal asks for a second round")
        P.review("t", "claude", root, ask({"claude": "ok\nVERDICT: APPROVE"}))
        said = task.read_text(encoding="utf-8")
        t.eq(P.review_gap(said), "", "the second round can settle it")
        t.contains(said, "no other one was free", "a review by the writer's own AI says so")
        t.contains(said, "- kept", "the rest of the task file stays")
        t.contains(P.review("t", "claude", root, ask({"gemini": "VERDICT: APPROVE"})), "rounds are over",
                   "there is no third round")

    import handoff as H
    bare = "# t\n\nOwner:\nStatus: doing\n"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        real = H.TASKS, H._ensure_watcher, H._note_holder
        H.TASKS, H._ensure_watcher, H._note_holder = Path(tmp), lambda root: False, lambda *a, **k: None
        for name, text in (("empty", bare), ("ready", PLAN + "\n")):
            (Path(tmp) / (name + ".md")).write_text(text, encoding="utf-8")
        try:
            H.cmd_queue("empty", "normal")
            said = "queued"
        except SystemExit as e:
            said = str(e)
        t.ok("refused" in said and "no goal" in said, "handoff.py queue refuses a task without a plan", said)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            H.yield_cmd(["empty", "--agent", "claude"])
        t.contains(out.getvalue(), "PLAN FIRST", "handoff.py yield says that the plan is missing")
        H.cmd_queue("ready", "normal")
        t.contains((Path(tmp) / "ready.md").read_text(encoding="utf-8"), "auto", "handoff.py queue takes a planned task")
        H.TASKS, H._ensure_watcher, H._note_holder = real

    from handoff_lease import Task
    from limitwatch import direct_gate, planner
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.agents import AgentRegistry
    import changelog
    reg, now = AgentRegistry.load(F.CODE / "config" / "ai_agents.json"), dt.datetime.now().astimezone()
    t.contains(direct_gate.refusal(Task("t", bare), "gemini", "hard", now, reg), "no goal",
               "a direct Gemini or Codex start refuses a task without a plan")
    t.eq(direct_gate.refusal(Task("t", PLAN), "gemini", "hard", now, reg), "", "a direct start takes a planned task")
    ask = LeaseDispatcher.task_prompt
    holder = type("D", (), {"registry": reg, "roles": type("R", (), {"add_to": staticmethod(lambda p, row: p)})(),
                            "completion": None})()
    values = dict(task="t", task_file="t.md", board_line="-", agent="gemini", head="HEAD")
    t.ok(ask(holder, "fresh_resume", Task("t", template), **values).startswith("PLAN FIRST"),
         "AI Watch tells the worker of a task without a plan to write it first")
    t.ok("PLAN FIRST" not in ask(holder, "fresh_resume", Task("t", PLAN), **values), "a planned task starts at once")
    child = planner.Planner.task_text("p", {"slug": "a", "tier": "normal", "goal": "Fix a", "done": "QC is green",
                                            "files": ["tools/x/f0.py"]}, "p-a", "claude/p-a", now)
    t.eq(P.gap(child), "", "a part made by handoff.py split has a plan")
    t.eq(P.uncovered(["tools/x/f0.py"], P.plan_text(child)), [], "and that plan names its files")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        entry = Path(tmp) / "2026-12-23-x.md"
        entry.write_text("---\ndate: 2026-12-23\nkind: fixed\nprs: -\narea: tools\ntitle: x\n---\nProblem: broken.\n"
                         "Late plan: forgotten in the hurry\nBy: 2026-12-23 22:00 claude - x\n", encoding="utf-8")
        t.eq((changelog.parse(entry) or {}).get("fields"), {"Problem": "broken."}, "a late-plan line stays out of the change log")
    said = P.branch_gap(F.CODE)
    t.ok(not said, "this branch has the plan it needs", said)
