"""A fix that failed twice must move to a stronger AI (user 2026-12-21, asked again 2026-12-27).

The rule was only text: chats kept the same model after a failure and nothing counted. tools/escalate.py now
writes every failed try into the task file. The history cases run in throwaway git repositories; the last case
judges this branch itself. It proves that another or a stronger AI was brought in, not that its idea was better.
"""
import contextlib
import datetime as dt
import io
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import ai_advisor as A  # noqa: E402
import escalate as E  # noqa: E402
import handoff as H  # noqa: E402
import handoff_lease as L  # noqa: E402
import stuck as S  # noqa: E402
from limitwatch.agents import AgentRegistry  # noqa: E402
from limitwatch.completion import CompletionTracker  # noqa: E402

AREA = "tools"
TITLE = "two failed tries need a stronger AI before the work may land"
SLOW = False

NOW = dt.datetime(2026, 12, 27, 14, 0).astimezone()
TASK = "# t\n\nOwner:\nBranch: feat/t\nTier: normal\n\n## Goal\nStop it.\n\n## Next\n1. x\n"
NAME = E.TASKS + "t.md"


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=qc", "-c", "user.email=qc@localhost",
                           "-c", "commit.gpgsign=false"] + list(args), check=True, capture_output=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout


def put(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def commit(root, files, gone=()):
    put(root, files)
    for name in gone:
        (root / name).unlink()
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")


@contextlib.contextmanager
def repo(start=None):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        git(root, "init", "-q", "-b", "feat/t")
        commit(root, start or {E.SELF: "x", NAME: TASK})
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        yield root


def judge(*steps, start=None, gone=(), dirty=None):
    with repo(start) as root:
        for step in steps:
            commit(root, step)
        if gone:
            commit(root, {}, gone)
        put(root, dirty or {})
        return E.branch_gap(root)


def tried(n, ai="claude", text=TASK, tier=""):
    for i in range(n):
        text = E.fail(text, ai, "way %d" % i, "still black", NOW + dt.timedelta(minutes=i), tier)
    return text


def entry(words):
    return "---\ndate: 2026-12-28\nkind: fixed\nprs: -\narea: ai\ntitle: t\n---\nFixed before: %s\nBy: 2026-12-28 10:00 claude - t\n" % words


def quiet(call, *args):
    """(printed text, exit words) of a command that may end with sys.exit."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            call(*args)
    except SystemExit as e:
        return out.getvalue(), str(e.code)
    return out.getvalue(), ""


def text_cases(t, reg):
    one, two = tried(1), tried(2)
    t.eq((E.tier_of(one), E.tier_of(two)), ("hard", "architect"), "each failed try raises the Tier")
    t.eq(E.tier_of(tried(2, text=TASK.replace("normal", "simple"))), "hard", "two failed tries mean at least hard")
    t.eq(E.tier_of(tried(1, tier="simple")), "normal", "a Tier in the file is never lowered")
    t.eq(E.keep_tier(one, "simple"), "hard", "the next start is not below the raised Tier")
    t.eq(E.keep_tier(TASK, "simple"), "simple", "without a failed try nothing changes")
    t.ok(not E.blocked(one) and E.blocked(two), "the second failed try blocks", E.blocked(two))
    t.eq(L.fields(two).get("Branch"), "feat/t", "the other fields stay")
    t.eq(tried(2, text=TASK.replace("\n", "\r\n")).replace("\r\n", "\n"), two, "Windows line ends change nothing")
    done = E.stronger(two, "codex", "codex took it over with its hard model", NOW)
    t.ok(not E.blocked(done), "a stronger AI clears it")
    t.ok(E.blocked(tried(2, text=done)), "two more failures block again")
    try:
        E.stronger(two, "codex", "asked codex", NOW)
        t.ok(False, "a Stronger line must say who and what")
    except ValueError:
        t.ok(True, "a Stronger line must say who and what")

    codex = tried(1, "codex", tier="hard")
    t.ok(not E.better(codex, "codex", "architect", reg), "the same model and effort under another Tier name is not stronger")
    t.ok(E.ever_failed(E.stronger(codex, "gemini", "gemini looked and found the cause", NOW)) and not E.ever_failed(TASK),
         "a Stronger line does not forget the failure: the higher effort stays")
    t.ok(E.better(codex, "gemini", "hard", reg), "another vendor is")
    t.ok(E.better(one, "claude", "hard", reg) == (reg.resolve_tier("claude", "hard") != reg.resolve_tier("claude", "normal")),
         "the same AI counts only with another model or effort")
    t.ok(not E.better(one, "claude", "architect", reg, own=False), "in a chat of a person a Tier in a file changes no model")
    t.eq(E.order(codex, ["codex", "gemini"], "architect", reg), ["gemini", "codex"], "the stronger one goes first and nobody is dropped")
    t.eq(E.order(TASK, ["codex", "gemini"], "hard", reg), ["codex", "gemini"], "without a failed try the order stays")

    def held(text, ai, conversation):
        return L.claim(text, ai, NOW, conversation, 30)
    t.ok(E.blocked(E.credit(held(two, "claude", "chat-1"), "claude", reg, NOW)), "the chat that failed cannot clear itself by renewing")
    t.ok(not E.blocked(E.credit(held(two, "codex", "chat-2"), "codex", reg, NOW)), "another vendor that renews its lease can")
    early = held(tried(1, "gemini", tier="hard"), "gemini", "auto-202612271300")
    t.ok(E.open_tries(E.credit(early, "gemini", reg, NOW)), "a job started before the failure is still the one that failed")
    for conversation, clears in (("auto-20261227140029", False), ("auto-20261227140031", True), ("auto-202612271400", False)):
        same = tried(1, "gemini", tier="normal").replace("14:00:00", "14:00:30")
        t.eq(not E.open_tries(E.credit(held(same, "gemini", conversation), "gemini", reg, NOW)),
             clears and reg.resolve_tier("gemini", "hard") != reg.resolve_tier("gemini", "normal"),
             "inside one minute the second decides: %s" % conversation)
    t.ok(E.told(one, "claude", "way  0") and not E.told(one, "claude", "way") and not E.told(TASK, "claude", ""),
         "one failure told twice is found, another way is not")
    far = dt.timezone(dt.timedelta(hours=-9 if NOW.utcoffset() > dt.timedelta(0) else 9))
    for minutes, was in ((30, False), (-30, True)):        # the watcher's clock may be in another zone than the lines
        conversation = E.start_id("auto", (NOW + dt.timedelta(minutes=minutes)).astimezone(far))
        zone = E.credit(held(tried(1, "gemini", tier="normal"), "gemini", conversation), "gemini", reg, NOW)
        t.eq(bool(E.open_tries(zone)), was or reg.resolve_tier("gemini", "hard") == reg.resolve_tier("gemini", "normal"),
             "a start %d minutes from the failure is told right from another time zone" % minutes)
    late = held(tried(1, "gemini", tier="hard"), "gemini", "auto-20261227143000")
    t.eq(bool(E.open_tries(E.credit(late, "gemini", reg, NOW))),
         reg.resolve_tier("gemini", "hard") == reg.resolve_tier("gemini", "architect"),
         "a job started after it with a stronger model is not")


def branch_cases(t):
    two = tried(2)
    t.eq(judge({"tools/a.py": "1", NAME: tried(1)}), "", "one failed try may land")
    t.contains(judge({NAME: tried(1)}, {NAME: two}), "2 tries failed", "two may not")
    t.contains(judge({NAME: two}, {NAME: TASK}), "2 tries failed", "removing the lines hides nothing")
    t.contains(judge({NAME: two}, gone=[NAME]), "2 tries failed", "deleting the task file hides nothing")
    t.contains(judge(dirty={NAME: two}), "2 tries failed", "lines that are not committed yet count")
    t.eq(judge({NAME: E.stronger(two, "codex", "codex took it over with its hard model", NOW)}), "", "with a stronger AI it may")
    t.eq(judge({"tools/a.py": "1"}, start={E.SELF: "x", NAME: two}), "", "the lines of an earlier branch are not counted again")
    t.eq(judge({NAME: two}, start={"a": "x"}), "", "a branch older than this check passes")
    again = E.fail(TASK, "claude", "way", "still black", NOW, "hard")
    again = E.fail(again, "claude", "way", "still black", NOW, "hard")
    t.contains(judge({NAME: again}), "2 tries failed", "the same words twice in one second are two tries")
    with repo() as root:
        git(root, "checkout", "-q", "-b", "side")
        commit(root, {"b": "1"})
        git(root, "checkout", "-q", "feat/t")
        commit(root, {"a": "1"})
        git(root, "merge", "-q", "--no-ff", "--no-commit", "side")
        put(root, {NAME: two})
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "merge")
        commit(root, {NAME: TASK})
        t.contains(E.branch_gap(root), "2 tries failed", "lines written in a merge commit count")
    with repo() as root:
        git(root, "checkout", "-q", "-b", "main2")
        commit(root, {NAME: two})
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(root, "checkout", "-q", "feat/t")
        commit(root, {"a": "1"})
        git(root, "merge", "-q", "--no-ff", "-m", "merge", "main2")
        t.eq(E.branch_gap(root), "", "lines that came in from main do not")
    new = E.TASKS + "new.md"
    with repo() as root:
        commit(root, {NAME: two})
        commit(root, {new: two}, [NAME])
        t.contains(E.branch_gap(root), ": 2 tries failed", "a renamed task file keeps its tries, counted once")
        commit(root, {new: E.stronger(two, "codex", "codex found the real cause", NOW)})
        t.eq(E.branch_gap(root), "", "and a stronger AI clears them under the new name")
    with repo({E.SELF: "x", NAME: two}) as root:
        commit(root, {new: two}, [NAME])
        t.eq(E.branch_gap(root), "", "a rename of a task that main has already is no failed try")
        for setting in ("grep.lineNumber", "grep.column"):
            git(root, "config", setting, "true")
        git(root, "config", "color.ui", "always")
        t.eq(E.branch_gap(root), "", "also with a person's own git grep settings")
    log = E.ENTRIES + "2026-12-28-t.md"
    t.contains(judge({log: entry("#700 - the bars came back")}), "#700", "a fix that did not hold must be a failed try too")
    t.eq(judge({log: entry("#700 - the bars came back"), NAME: E.fail(TASK, "claude", "#700 cut the frame", "bars", NOW)}), "",
         "and is when written down")
    t.eq(judge({log: entry("no")}), "", "a first fix needs nothing")


def tool_cases(t, reg):
    old, watch = H.TASKS, H._ensure_watcher
    with repo() as root:
        path = root / NAME
        H.TASKS, H._ensure_watcher = path.parent, lambda *a, **k: None
        try:
            t.contains(quiet(H.tried_cmd, ["fail", "t", "--agent", "claude"])[1], "--way and --why", "fail needs the way and the error")
            path.write_text(two_held(), encoding="utf-8")
            t.contains(quiet(H.cmd_done, "t")[1], "nothing stronger", "`done` refuses with lines that are not committed")
            t.ok(path.is_file(), "and keeps the task file")
            says = ["stronger", "t", "--agent", "claude", "--how", "answered with another cause"]
            t.contains(quiet(H.tried_cmd, says)[1], "--by", "`stronger` must name the AI")
            for by in ("claude", "nobody"):
                t.contains(quiet(H.tried_cmd, says + ["--by", by])[1], "not another vendor", "%s is not a stronger one" % by)
            t.ok(E.blocked(path.read_text(encoding="utf-8")), "and the task stays blocked")
            quiet(H.tried_cmd, says + ["--by", "codex"])
            t.eq(E.blocked(path.read_text(encoding="utf-8")), "", "`stronger` clears it")
            t.contains(quiet(H.tried_cmd, says + ["--by", "nobody"])[1], "no open failed try",
                       "with the lines gone nobody can clear what the history still says")
            keep = H._capture, H._maybe_start_watcher
            H._capture = H._maybe_start_watcher = lambda *a, **k: None
            try:
                for ways, count in ((["--failed-way", "way 0"], 1), (["--failed-way", "way 9"], 2), ([], 1)):
                    path.write_text(L.claim(tried(1), "claude", dt.datetime.now().astimezone(), "chat-1", 30), encoding="utf-8")
                    quiet(H.yield_cmd, ["t", "--agent", "claude", "--tier", "simple", "--reason", "still black"] + ways)
                    text = path.read_text(encoding="utf-8")
                    t.eq((len(E.open_tries(text)), E.rank(E.tier_of(text)) >= E.rank("hard")), (count, True),
                         "yield %s counts a failure once and never lowers the Tier" % ways)
            finally:
                H._capture, H._maybe_start_watcher = keep
        finally:
            H.TASKS, H._ensure_watcher = old, watch
        path.write_text(tried(2), encoding="utf-8")
        asked = E.open_tries(tried(2))
        t.eq(Path(A._open_task(str(root))).resolve(), path.resolve(), "the advisor finds the task of the branch")
        t.contains(A.with_failed("Why?", asked), "way 1 - failed: still black", "the advisor reads what failed")
        t.ok(not A.write_answered(path, asked, "claude", reg, ["claude", "--model", "x"], NOW) or
             reg.resolve_tier("claude", "architect") != reg.resolve_tier("claude", "hard"), "its own model is no second opinion")
        path.write_text(tried(2), encoding="utf-8")
        t.ok(not A.write_answered(path, asked[:1], "codex", reg, ["node", "-m", "x"], NOW),
             "an answer does not clear a try that failed while it was written")
        real = E.stronger

        def slow(*args):                                   # a third try is written between the read and the write
            path.write_text(tried(3), encoding="utf-8")
            return real(*args)
        E.stronger = slow
        try:
            t.ok(not A.write_answered(path, asked, "codex", reg, ["node", "-m", "x"], NOW)
                 and len(E.open_tries(path.read_text(encoding="utf-8"))) == 3, "a try written at that very moment is not lost")
            path.write_text(tried(2), encoding="utf-8")
            seen = []

            def renewed(*args):                            # only the lease is renewed at that moment
                if not seen:
                    path.write_text(tried(2) + "\nrenewed\n", encoding="utf-8")
                seen.append(1)
                return real(*args)
            E.stronger = renewed
            t.ok(A.write_answered(path, asked, "codex", reg, ["node", "-m", "x"], NOW)
                 and "renewed" in path.read_text(encoding="utf-8"), "another line written meanwhile stays, and the answer counts")
            path.write_text(tried(2), encoding="utf-8")

            def closed(*args):
                path.unlink()
                return real(*args)
            E.stronger = closed
            t.ok(not A.write_answered(path, asked, "codex", reg, ["node", "-m", "x"], NOW), "a task closed meanwhile is no crash")
        finally:
            E.stronger = real
        path.write_text(tried(2), encoding="utf-8")
        t.ok(A.write_answered(path, asked, "codex", reg, ["node", "-m", "x"], NOW), "an answer of another vendor counts")
        t.eq(E.blocked(path.read_text(encoding="utf-8")), "", "and clears the task")


def two_held():
    return L.claim(tried(2), "claude", dt.datetime.now().astimezone(), "chat-1", 30)


def stuck_cases(t):
    with repo({E.SELF: "x", NAME: TASK, "tools/a.py": "a = 0\n"}) as root:
        def red(names=("check_x",)):
            return S.report(list(names), root=root, env={}, branch="feat/t")

        def count():
            return len(E.open_tries((root / NAME).read_text(encoding="utf-8")))
        git(root, "config", "core.autocrlf", "true")
        put(root, {"tools/a.py": "a = 1\n"})
        first = S.code_state(root)
        red()
        t.eq(count(), 0, "the first red run is no failed try")
        commit(root, {})
        t.eq(S.code_state(root), first, "a commit does not change the code state")
        put(root, {NAME: TASK + "more\n", "docs/changelog/entries/e.md": "x", "docs/plan_state.js": "x",
                   "docs/system_integral.html": "x", "docs/system_integral_state.js": "x"})
        red()
        t.eq((S.code_state(root), count()), (first, 0), "a task, plan or changelog line is no new try")
        put(root, {"tools/a.py": "a = 2\n"})
        red()
        red()
        t.eq(count(), 1, "the same check red with new code is one failed try, counted once")
        put(root, {"tools/a.py": "a = 3\n"})
        t.eq(red(), "", "the advice is not repeated")
        t.eq(count(), 2, "but the third code state is the second failed try")
        for i in range(4, 7):
            put(root, {"tools/a.py": "a = %d\n" % i})
            red(("check_changelog",))
        t.eq(count(), 2, "paperwork checks are no failed try")
        put(root, {"tools/a.py": "a = 9\n"})
        S.report(["check_x"], root=root, env={"CI": "1"}, branch="feat/t")
        t.eq(count(), 2, "CI writes nothing")


def watcher_cases(t):
    class Watcher:
        has_git = False

        def __init__(self, root):
            self.repo_root, self.events = root, []

        def event(self, text):
            self.events.append(text)

    with repo() as root:
        c = CompletionTracker.__new__(CompletionTracker)
        c.d = Watcher(root)
        job = {"agent": "gemini", "tier": "normal", "cwd": str(root), "branch": "feat/t"}
        c.tried("t", job, "it went in circles", NOW)
        text = (root / NAME).read_text(encoding="utf-8")
        t.eq((len(E.open_tries(text)), E.tier_of(text)), (1, "hard"), "a round that failed is written and raises the Tier")
        c.tried("gone", job, "x", NOW)
        t.contains(" ".join(c.d.events), "TRIED_ERROR gone", "a missing task file does not stop the watcher")


def run(t):
    reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
    text_cases(t, reg)
    branch_cases(t)
    tool_cases(t, reg)
    stuck_cases(t)
    watcher_cases(t)
    t.eq(E.branch_gap(F.CODE), "", "this branch")
