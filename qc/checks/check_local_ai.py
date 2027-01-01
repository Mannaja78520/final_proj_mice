"""tools/local_ai.py: the local model gets a job only in its own branch, and only the check says that it worked."""
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))

AREA = "tools"
TITLE = "the local model works small jobs, and cannot touch main or judge itself"

# Stands in for Claude Code: writes what the test wants and answers like the real program.
FAKE = """import json, pathlib, sys
pathlib.Path(%r).write_text("new\\n")
print(json.dumps({"result": "all green, trust me", "num_turns": 3, "usage": {"output_tokens": 7}}))
"""


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True)


def run(t):
    import local_ai as A

    with tempfile.TemporaryDirectory(prefix="qc_local_ai_", ignore_cleanup_errors=True) as box:
        repo = Path(box) / "repo"
        (repo / "qc" / "checks").mkdir(parents=True)
        (repo / "a.txt").write_text("old\n")
        (repo / "qc" / "checks" / "check_a.py").write_text("")
        # the repo's own QC: green only when the file was really changed
        (repo / "qc" / "run_qc.py").write_text("import pathlib,sys\nsys.exit(pathlib.Path('a.txt').read_text() != 'new\\n')\n")
        git(repo, "init", "-q", "-b", "main")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "x")

        t.contains(A.refuse(str(repo), ["check_a"]), "is on main", "a folder on main is refused")
        git(repo, "checkout", "-q", "-b", "job")
        t.contains(A.refuse(str(repo), ["check_b"]), "check_b", "a check that does not exist is refused")
        t.eq(A.refuse(str(repo), ["check_a"]), "", "a clean branch with a real check is accepted")
        t.ok(A.refuse(box, ["check_a"]), "a folder without git is refused")

        job = {"name": "one", "text": "do it", "cwd": str(repo), "checks": ["check_a"], "state": "waiting"}
        real, fake = A.command, Path(box) / "fake.py"

        def work(target):
            fake.write_text(FAKE % str(repo / target))
            A.command = lambda exe, j: [sys.executable, str(fake)]
            try:
                return A.work(job, "claude")
            finally:
                A.command = real

        got = work("a.txt")
        t.eq((got["state"], got["turns"], got["tokens"]), ("passed", 3, 7), "a change that the check accepts passes")
        t.contains(A.refuse(str(repo), ["check_a"]), "not committed", "a folder with open changes is refused")
        t.eq(work("a.txt")["state"], "failed", "and no second job is worked on top of them")
        git(repo, "checkout", "-q", "--", ".")
        (repo / "new.txt").write_text("x")
        t.contains(A.refuse(str(repo), ["check_a"]), "not committed", "a new file that git does not know yet counts as an open change")
        (repo / "new.txt").unlink()
        got = work("b.txt")
        t.eq((got["state"], got["why"]), ("failed", "the check is red"), "the model's own word does not count, the check does")
        (repo / "b.txt").unlink()
        got = work("qc/checks/check_a.py")
        t.contains(got["why"], "changed the tests", "a job that edits the tests never passes")
        git(repo, "checkout", "-q", "--", ".")

        # A job over its time is ended together with what it started: a check left behind would wait for the QC place.
        late = Path(box) / "late.txt"
        child = "import pathlib,sys,time; time.sleep(6); pathlib.Path(sys.argv[1]).write_text('x')"
        slow = [sys.executable, "-c", "import subprocess,sys; subprocess.run([sys.executable, '-c', sys.argv[1], sys.argv[2]])",
                child, str(late)]
        minutes, A.command, A.MINUTES = A.MINUTES, lambda exe, j: slow, 2 / 60
        try:
            got = A.work(job, "claude")
        finally:
            A.command, A.MINUTES = real, minutes
        t.contains(got["said"], "stopped after", "a job over its time is stopped and says so")
        if os.name == "nt":
            time.sleep(5)
            t.ok(not late.exists(), "and the program it had started is stopped too")

        # find: reads first, so a wrong name loads no model; one piece without an answer does not lose the others
        src = Path(box) / "s.py"
        src.write_text("def a():\n    return 1\n\n\nclass B:\n    def a(self):\n        x = 2\n        return x\n", encoding="utf-8")
        t.eq(A.piece("%s:a" % src), "    def a(self):\n        x = 2\n        return x", "find takes the longest function of that name")
        t.eq(A.piece("%s:a,B" % src).count("x = 2"), 2, "functions that work together go as one piece")
        t.eq(A.piece(str(src)), src.read_text(encoding="utf-8"), "without a name it takes the whole file, also with a drive letter")
        kept = A.JOBS, A.ROOT, A.serve, A.suspects
        began, asked, heads = [], [], []

        def answer(target, text, m):
            asked.append(m["model"])
            heads.append(target)
            if target.endswith(":a"):
                raise OSError("busy")
            return "1. line 7"

        tree = Path(box) / "fresh"
        git(repo, "worktree", "add", str(tree), "-b", "fresh")
        A.JOBS, A.ROOT, A.serve, A.suspects = Path(box) / "jobs", tree, lambda m: began.append(1) or (None, ""), answer
        try:
            t.eq((A.find(["%s:zz" % src]), began), (1, []), "a name that is not there stops before the model is loaded")
            t.eq(A.find(["%s:a" % src, str(src)]), 1, "a piece without an answer is reported as a failure")
            said = (A.JOBS / "suspects.md").read_text(encoding="utf-8")
            (repo / ".local").mkdir()
            (repo / ".local" / "local_ai_finder.json").write_text('{"start": ["big"], "base": "http://127.0.0.1:1", "model": "big"}', encoding="utf-8")
            A.find([str(src)], "makes numbers")
        finally:
            A.JOBS, A.ROOT, A.serve, A.suspects = kept
        t.ok("no answer: busy" in said and "1. line 7" in said, "and the next piece is still asked and kept", said)
        t.eq(heads[-1], str(src) + ": makes numbers", "what the code is for goes to the model with it")
        t.eq(asked, [A.MODEL, A.MODEL, "big"], "the finder file of the main checkout counts in a fresh worktree too")
        with mock.patch.object(A.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b'{"choices": [{"message": {"content": ""}}]}')):
            A.JOBS, A.serve = Path(box) / "jobs", lambda m: (None, "")
            try:
                t.eq(A.find([str(src), str(src)]), 1, "an empty text from the model is a failure, not an answer")
            finally:
                A.JOBS, A.serve = kept[0], kept[2]
        said = (Path(box) / "jobs" / "suspects.md").read_text(encoding="utf-8")
        t.eq(said.count("no answer: the model sent an empty text"), 2, "and the next piece is still asked", said)

    argv = A.command("claude", dict(job, checks=["check_a"]))
    allowed = argv[argv.index("--allowedTools") + 1:argv.index("--permission-mode")]
    t.eq([x for x in allowed if x.startswith("Bash")], ["Bash(python qc/run_qc.py:*)"], "the only command it may run is QC")
    t.ok("--bare" in argv and "bypassPermissions" not in argv, "it runs without plugins and with permissions on")
    env = A.model_env({"PATH": "p", "ANTHROPIC_AUTH_TOKEN": "secret", "CLAUDE_CODE_OAUTH_TOKEN": "secret"})
    t.ok("secret" not in json.dumps(env) and env["ANTHROPIC_BASE_URL"].startswith("http://127.0.0.1:"),
         "no cloud login reaches it, and it talks only to this PC")
