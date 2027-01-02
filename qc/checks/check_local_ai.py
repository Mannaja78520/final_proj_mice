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
        (repo / "qc" / "run_qc.py").write_text("import pathlib,sys\nbad = pathlib.Path('a.txt').read_text() != 'new\\n'\n"
                                              "print('QC: %d failed' % bad if 'check_c' not in sys.argv else 'crash')\nsys.exit(bad)\n")
        git(repo, "init", "-q", "-b", "main")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "x")

        t.contains(A.refuse(str(repo), ["check_a"]), "is on main", "a folder on main is refused")
        git(repo, "checkout", "-q", "-b", "job")
        t.contains(A.refuse(str(repo), ["check_b"]), "check_b", "a check that does not exist is refused")
        t.eq(A.refuse(str(repo), ["check_a"]), "", "a clean branch with a real check is accepted")
        t.ok(A.refuse(box, ["check_a"]), "a folder without git is refused")

        kept_jobs, A.JOBS = A.JOBS, Path(box) / "own"
        kept_card, card = (A.serve, A.release), []          # no real model here; `card` is what happened on the graphics card
        A.serve, A.release = lambda *a, **k: card.append("load") or (None, ""), lambda *a: card.append("free")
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
        t.eq((card, got["rounds"]), (["load", "free"], 1), "one turn is enough when the test is green")
        t.contains(A.refuse(str(repo), ["check_a"]), "not committed", "a folder with open changes is refused")
        t.eq(work("a.txt")["state"], "failed", "and no second job is worked on top of them")
        git(repo, "checkout", "-q", "--", ".")
        (repo / "new.txt").write_text("x")
        t.contains(A.refuse(str(repo), ["check_a"]), "not committed", "a new file that git does not know yet counts as an open change")
        (repo / "new.txt").unlink()
        got = work("b.txt")
        t.eq((got["state"], got["why"]), ("failed", "it changed nothing"), "the model's own word does not count, and it ends when it gives up")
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

        # The PC is needed: the job ends at once with what it started, keeps its change, and goes on later in the same talk.
        late.unlink(missing_ok=True)
        begin = "import pathlib; pathlib.Path('a.txt').write_text('half'); "
        A.command = lambda exe, j: slow[:2] + [begin + slow[2]] + slow[3:]
        try:
            half = A.work(job, "claude", lambda: "game.exe uses the graphics card" if (repo / "a.txt").read_text() == "half" else "")
        finally:
            A.command = real
        t.eq((half["state"], half["why"]), ("paused", "game.exe uses the graphics card"), "a job is paused when the PC is needed")
        t.eq((A.load("one")["state"], A.load("one")["begun"]), ("paused", True), "a power cut in the middle also leaves it paused")
        t.ok("--session-id" in A.command("claude", dict(job, session="s")), "a job starts its own talk")
        argv = A.command("claude", half)
        t.eq(argv[argv.index("--resume") + 1], half["session"], "a paused job goes on in its own talk")
        t.eq(A.refuse(str(repo), ["check_a"], half["session"]), "", "its own half change does not stop it")
        t.contains(A.work(A.load("one"), "claude")["why"], "stopped in the middle", "after a power cut nobody knows whose change it is")
        fake.write_text(FAKE % str(repo / "a.txt"))
        A.command = lambda exe, j: [sys.executable, str(fake)]
        try:
            (repo / "a.txt").write_text("somebody\n")
            t.contains(A.work(half, "claude")["why"], "somebody changed", "a folder that changed during the pause is not touched")
            (repo / "a.txt").write_text("half")
            t.eq(A.work(half, "claude")["state"], "passed", "and the job can still pass after the pause")
        finally:
            A.command = real
        git(repo, "checkout", "-q", "--", ".")
        if os.name == "nt":
            t.ok(not late.exists(), "what the paused job had started is stopped")

        # The turns: the model leaves the card before every test, and comes back with what the test said.
        step = Path(box) / "step.py"
        step.write_text("import json, pathlib, sys\n"
                        "a = pathlib.Path('a.txt'); n = len(a.read_text()) if a.read_text() != 'old\\n' else 0\n"
                        "a.write_text('x' * (n + 1)); print(json.dumps({'result': 'done'}))\n")
        (Path(box) / "judge.py").write_text("import pathlib,sys\nn = pathlib.Path('a.txt').read_text()\nprint('only', n)\nsys.exit(n != sys.argv[1])\n")
        judged = '"%s" "%s" xxx' % (sys.executable, Path(box) / "judge.py")
        own = dict(job, name="turns", checks=[], test=judged)
        heard, tested = [], A.judge

        def hear(exe, j):
            heard.append(real("claude", j))
            return [sys.executable, str(step)]

        A.command, A.judge = hear, lambda j, b: card.append("test") or tested(j, b)
        try:
            card.clear()
            got = A.work(own, "claude")
            t.eq((got["state"], got["rounds"], got["why"]), ("passed", 3, ""), "it goes on until the test is green")
            t.eq(card, ["load", "free", "test"] * 3, "the graphics card is free during every test")
            t.ok("--resume" in heard[1] and "only x" in heard[1][heard[1].index("-p") + 1], "the next turn is the same talk and gets what the test said", str(heard[1]))
            git(repo, "checkout", "-q", "--", ".")

            A.ROUNDS, rounds = 2, A.ROUNDS
            t.eq(A.work(own, "claude")["why"], "still red after 2 rounds", "the turns have an end")
            A.ROUNDS = rounds
            git(repo, "checkout", "-q", "--", ".")

            # Somebody needs the PC during the test: the next start tests again and does not load the model for that.
            wait = dict(own, test='"%s" -c "import time; time.sleep(20)"' % sys.executable)
            got = A.work(wait, "claude", lambda: "", lambda: "somebody uses the PC")
            t.eq((got["state"], got["testing"], got["why"]), ("paused", True, "somebody uses the PC"), "a test stops for a person")
            card.clear()
            t.eq((A.work(dict(got, test=judged.replace(" xxx", " x")), "claude")["state"], card), ("passed", ["test"]), "and only the test starts again")
            git(repo, "checkout", "-q", "--", ".")
            A.TEST_MINUTES, long = 2 / 60, A.TEST_MINUTES
            verdict = tested(dict(own, test='"%s" -c "import time; print(\'at step 4\', flush=True); time.sleep(20)"' % sys.executable), lambda: "")
            A.TEST_MINUTES = long
            t.ok(verdict[0] == "red" and "at step 4" in verdict[1] and "stopped after" in verdict[1], "a test that hangs is red and tells how far it came", str(verdict))
            t.contains(A.work(dict(own, test="python a.txt"), "claude")["why"], "changed the tests", "the file that judges the job may not be changed")
            git(repo, "checkout", "-q", "--", ".")
            t.contains(A.work(dict(own, test='python "%s"' % (repo / "a.txt")), "claude")["why"], "changed the tests", "also when the command names it with its whole path")
            t.eq(len(A.tests(dict(own, own="check_new", checks=["check_new"]))), 1, "the other test says nothing about a check the model has just written")
            git(repo, "checkout", "-q", "--", ".")

            # No test yet: the model writes it first, and it counts only when it is red before the work.
            (repo / "qc" / "run_qc.py").write_text("import pathlib,sys\nf = pathlib.Path('qc/checks/check_mine.py').read_text()\n"
                                                  "bad = f == 'real' and pathlib.Path('a.txt').read_text() != 'new'\nprint('QC: %d failed' % bad)\nsys.exit(bad)\n")
            git(repo, "commit", "-qam", "qc")
            turn = Path(box) / "turn.py"
            turn.write_text("import json, pathlib\nf = pathlib.Path('qc/checks/check_mine.py')\n"
                            "if not f.exists(): f.write_text('empty')\nelif f.read_text() == 'empty': f.write_text('real')\n"
                            "else: pathlib.Path('a.txt').write_text('new')\nprint(json.dumps({'result': 'done'}))\n")
            heard.clear()
            A.command = lambda exe, j: heard.append(real("claude", j)) or [sys.executable, str(turn)]
            with mock.patch("sys.stdout", io.StringIO()):
                t.eq(A.main(["add", "mine", "do it", "--cwd", str(repo), "--own-check", "mine"]), 0, "a job may come without a test")
                t.eq(A.main(["add", "mine2", "do it", "--cwd", str(repo), "--own-check", "a"]), 1, "but not with the name of one that is there")
            got = A.work(A.load("mine"), "claude")
            says = [h[h.index("-p") + 1] for h in heard]
            t.eq((got["state"], got["rounds"], len(says)), ("passed", 3, 3), "it writes the test, makes it red, then does the work")
            t.ok("First write only the test" in says[0] and "no test yet" in says[1] and "as it should" in says[2], "a test that is green before the work is sent back", str(says))
            turn.write_text(turn.read_text().replace("else: ", "else:\n    f.write_text('real '); "))
            (A.JOBS / "mine.json").unlink()
            git(repo, "checkout", "-q", "--", ".")
            (repo / "qc" / "checks" / "check_mine.py").unlink()
            t.contains(A.work(dict(job, name="mine", checks=["check_mine"], own="check_mine"), "claude")["why"], "changed its own test", "the reader hears when it changed its own test later")
            (repo / "qc" / "checks" / "check_mine.py").unlink()
            git(repo, "checkout", "-q", "--", ".")
            git(repo, "reset", "-q", "--hard", "HEAD~1")
        finally:
            A.command, A.judge = real, tested

        # A job needs a check that is red now; the board shows it until somebody commits in its folder.
        said = io.StringIO()
        add = ["add", "two", "do it", "--cwd", str(repo), "--check", "a"]
        with mock.patch("sys.stdout", said):
            t.eq(A.main(add), 0, "a job with a red check is taken")
            (repo / "a.txt").write_text("new\n")
            git(repo, "commit", "-qam", "green")
            t.eq(A.main(add[:1] + ["three"] + add[2:]), 1, "a job whose check is already green is not taken")
        t.contains(said.getvalue(), "already green", "and says why")
        git(repo, "reset", "-q", "--hard", "HEAD~1")
        (repo / "qc" / "checks" / "check_c.py").write_text("")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "c")
        with mock.patch("sys.stdout", said):
            t.eq(A.main(["add", "crash", "x", "--cwd", str(repo), "--check", "c"]), 1, "a check that only crashes is no red test")
        t.contains(A.work(A.load("two"), "claude")["why"], "somebody committed", "a job from before a commit is not worked any more")
        (repo / "new.txt").write_text("mine")
        was = A.mark(str(repo))
        (repo / "new.txt").write_text("yours")
        t.ok(A.mark(str(repo)) != was, "somebody else's edit of a new file is seen too")
        (repo / "new.txt").unlink()
        t.ok(A.waiting(A.JOBS) and not A.waiting(Path(box) / "none"), "AI Watch sees that a job waits")
        git(repo, "reset", "-q", "--hard", "HEAD~1")
        A.save(dict(A.load("two"), state="passed"))
        t.ok([x for x in A.summary() if " two" in x], "a finished job is on the board", str(A.summary()))
        git(repo, "commit", "-q", "--allow-empty", "-m", "taken")
        t.ok(not [x for x in A.summary() if " two" in x], "until somebody commits in its folder")

        # A job without a check only reads. It may look at main with open changes, and its answer waits for a reader.
        git(repo, "checkout", "-q", "main")
        (repo / "a.txt").write_text("open change\n")
        with mock.patch("sys.stdout", said):
            t.eq(A.main(["add", "ask", "what fails most?", "--cwd", str(repo)]), 0, "a question needs no check and no branch of its own")
        argv = A.command("claude", dict(A.load("ask"), session="s"))
        t.eq((argv[argv.index("--tools") + 1], [x for x in argv if x in ("Edit", "Write") or x.startswith("Bash")]), ("Read,Grep,Glob", []),
             "such a job cannot change or start anything")
        fake.write_text("print('{\"result\": \"the camera, 12 times\"}')")
        A.command = lambda exe, j: [sys.executable, str(fake)]
        try:
            A.save(A.work(A.load("ask"), "claude"))
            t.eq(A.load("ask")["state"], "answered", "an answer is not called passed: nobody checked it")
            fake.write_text("print('{\"result\": \"\"}')")
            t.eq(A.work(dict(A.load("ask"), name="empty"), "claude")["state"], "failed", "an empty answer is a failure")
            full = '{"result": "InsufficientMemory", "is_error": %s}'
            fake.write_text("print(%r)" % (full % "false"))
            t.eq(A.work(dict(A.load("ask"), name="full"), "claude")["state"], "answered", "an answer about a full card is an answer")
            fake.write_text("print(%r)" % (full % "true"))
            t.eq(A.work(dict(A.load("ask"), name="full"), "claude")["state"], "paused", "a card that is full pauses the job")
            t.contains(A.work(dict(A.load("ask"), name="gone", cwd=str(Path(box) / "gone")), "claude")["why"], "gone", "a removed folder ends the job")
            A.save(dict(A.load("two"), name="old", cwd=str(Path(box) / "gone")))
            t.ok(not [x for x in A.summary() if " old" in x], "and does not stop the board")
            A.save(dict(A.load("ask"), name="open", state="paused"))
            with mock.patch("sys.stdout", said):
                t.eq(A.main(["add", "open", "x", "--cwd", str(repo)]), 1, "a job that is not finished is not replaced by a new one")
            (A.JOBS / "open.json").unlink()
            (A.JOBS / "full.json").unlink()
            kept_text = (A.JOBS / "ask.json").read_text(encoding="utf-8")
            with mock.patch.object(A.os, "replace", side_effect=OSError("power cut")):
                try:
                    A.save(dict(A.load("ask"), state="x"))
                except OSError:
                    pass
            t.eq((A.JOBS / "ask.json").read_text(encoding="utf-8"), kept_text, "a power cut while a job is written leaves the old file whole")
        finally:
            A.command = real
        t.ok(("ask", "review", "Muse") in [(r["task"], r["state"], r["owner"]) for r in A.rows()], "Prasan's board shows the answer that waits", str(A.rows()))
        with mock.patch("sys.stdout", said):
            t.eq(A.main(["add", "ask", "again", "--cwd", str(repo)]), 1, "an answer that nobody read is not replaced")
            A.main(["read", "ask"])
            t.eq((A.main(["add", "ask", "again", "--cwd", str(repo)]), A.main(["read", "ask"])), (0, 1), "the old answer is not read as the new one")
            A.save(dict(A.load("ask"), state="read"))
        t.ok("12 times" in said.getvalue() and "ask" not in [r["task"] for r in A.rows()], "until somebody reads it", str(A.rows()))

        A.serve, A.release = kept_card
        with mock.patch.object(A, "up", lambda m: False), mock.patch.object(A, "stop") as stopped, mock.patch.object(A.subprocess, "Popen") as began, \
                mock.patch.object(A.shutil, "which", lambda x: x), mock.patch.object(A.time, "sleep"):
            began.return_value.poll.return_value = None
            try:
                A.serve(busy=mock.Mock(side_effect=OSError("no counters")))
            except OSError:
                pass
            t.eq(stopped.call_count, 1, "a look at the PC that fails leaves no model server behind")

        # Magnitude's service may run all day; then a finished job must still give the graphics memory back.
        with mock.patch.object(A.subprocess, "run") as ran, mock.patch.object(A.shutil, "which", lambda x: None):
            A.release(None)
            t.ok(not ran.called, "a PC without Magnitude has nothing to give back")
        with mock.patch.object(A.subprocess, "run") as ran, mock.patch.object(A.shutil, "which", lambda x: x):
            A.release(None)
            t.eq(ran.call_args[0][0][1:], ["models", "stop"], "a service that was already running only drops the model")
            ran.reset_mock()
            A.release(None, dict(A.USUAL))
            t.ok(not ran.called, "another model's server of somebody else is left alone")
        A.JOBS = kept_jobs

        # find: reads first, so a wrong name loads no model; one piece without an answer does not lose the others
        src = Path(box) / "s.py"
        src.write_text("def a():\n    return 1\n\n\nclass B:\n    def a(self):\n        x = 2\n        return x\n", encoding="utf-8")
        t.eq(A.piece("%s:a" % src), "    def a(self):\n        x = 2\n        return x", "find takes the longest function of that name")
        t.eq(A.piece("%s:a,B" % src).count("x = 2"), 2, "functions that work together go as one piece")
        t.eq(A.piece(str(src)), src.read_text(encoding="utf-8"), "without a name it takes the whole file, also with a drive letter")
        kept = A.JOBS, A.ROOT, A.serve, A.suspects
        began, asked, heads, known = [], [], [], []

        def answer(target, text, m, before=""):
            known.append(before)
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
            A.find([str(src), "%s:a" % src], "makes numbers", again=True)
        finally:
            A.JOBS, A.ROOT, A.serve, A.suspects = kept
        t.ok("no answer: busy" in said and "1. line 7" in said, "and the next piece is still asked and kept", said)
        t.eq(known, ["", "", "", "1. line 7\n1. line 7", ""], "--again tells the model what it said before about this piece, never a failed try")
        t.eq(heads[-2], str(src) + ": makes numbers", "what the code is for goes to the model with it")
        t.eq(asked, [A.MODEL, A.MODEL, "big", "big", "big"], "the finder file of the main checkout counts in a fresh worktree too")
        with mock.patch.object(A.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b'{"choices": [{"message": {"content": ""}}]}')):
            A.JOBS, A.serve = Path(box) / "jobs", lambda m: (None, "")
            try:
                with mock.patch.object(A.urllib.request, "Request") as sent:
                    A.find([str(src)], again=True)
                t.ok("Name 3 others:\\n1. line 7" in sent.call_args[0][1].decode(), "and that reaches the model")
                t.eq(A.find([str(src), str(src)]), 1, "an empty text from the model is a failure, not an answer")
            finally:
                A.JOBS, A.serve = kept[0], kept[2]
        said = (Path(box) / "jobs" / "suspects.md").read_text(encoding="utf-8")
        t.eq(said.count("no answer: the model sent an empty text"), 3, "and the next piece is still asked")

    argv = A.command("claude", dict(job, session="s", checks=["check_a"]))
    allowed = argv[argv.index("--allowedTools") + 1:argv.index("--permission-mode")]
    t.ok("Edit" in allowed and not [x for x in allowed + argv[argv.index("--tools") + 1].split(",") if x.startswith("Bash")], "it can start no program")
    t.ok("--safe-mode" in argv and "--bare" not in argv and "bypassPermissions" not in argv, "it runs without plugins, with every tool it is given and with permissions on")
    sys_prompt = argv[argv.index("--system-prompt") + 1]
    t.ok("Ponytail" in sys_prompt or "lean_code" in sys_prompt or "lazy senior developer" in sys_prompt,
         "coding jobs include Ponytail from docs/ai_rules/lean_code.md", sys_prompt[:120])
    # Skill profile resolution: resolves skills from config/skills_packs.json, passes paths on turn 1, skips on resume, rejects unknown profile
    with tempfile.TemporaryDirectory(prefix="qc_local_skills_", ignore_cleanup_errors=True) as sbox:
        sroot = Path(sbox) / "wt"
        ext = Path(sbox) / "global_skills"
        (sroot / "config").mkdir(parents=True)
        (sroot / ".agents" / "skills" / "local-one").mkdir(parents=True)
        (sroot / ".agents" / "skills" / "local-one" / "SKILL.md").write_text("# local-one\n", encoding="utf-8")
        (ext / "ext-two").mkdir(parents=True)
        (ext / "ext-two" / "SKILL.md").write_text("# ext-two\n", encoding="utf-8")
        (sroot / "config" / "skills_packs.json").write_text(json.dumps({
            "local_roots": [".agents/skills", str(ext)],
            "profiles": {"web-demo": {"skills": ["local-one", "ext-two"]}},
        }), encoding="utf-8")
        paths, missing, err = A.resolve_skills(str(sroot), "web-demo", ["local-one"])
        t.eq((len(paths), missing, err), (2, [], ""), "profile resolves local and external skills without duplicates")
        _, _, bad_err = A.resolve_skills(str(sroot), "no-such-profile")
        t.contains(bad_err, "unknown skill profile", "unknown profile is rejected")
        pjob = {"name": "s", "text": "fix it", "cwd": str(sroot), "checks": ["check_a"], "session": "s", "profile": "web-demo"}
        pargv = A.command("claude", pjob)
        prompt_text = pargv[pargv.index("-p") + 1]
        t.ok("Before editing, read these skill files" in prompt_text and "local-one" in prompt_text and "ext-two" in prompt_text,
             "turn 1 prompt lists resolved skill files", prompt_text[:200])
        t.ok("--add-dir" in pargv and str(ext.resolve()) in pargv, "external skill root is granted via --add-dir", str(pargv))
        rargv = A.command("claude", dict(pjob, begun=True))
        t.ok("Before editing, read these skill files" not in rargv[rargv.index("-p") + 1],
             "resume turn does not re-inject the initial skill list", rargv[rargv.index("-p") + 1][:120])
    env = A.model_env({"PATH": "p", "ANTHROPIC_AUTH_TOKEN": "secret", "CLAUDE_CODE_OAUTH_TOKEN": "secret"})
    t.ok("secret" not in json.dumps(env) and env["ANTHROPIC_BASE_URL"].startswith("http://127.0.0.1:"),
         "no cloud login reaches it, and it talks only to this PC")
