"""Give small coding jobs to the model on this PC. AI Watch works them while nobody uses the PC.

python tools/local_ai.py add <name> "<what to do>" --cwd <worktree> --check <qc check> [<qc check> ...]
                                         the check must be committed there and red now: the job is to make it green
python tools/local_ai.py add <name> "<question>"
                                         without a check it only reads and answers: a summary of a log, sorting reports, a first draft
python tools/local_ai.py read <name>     the answer; nobody has checked it. After this the board does not show it any more
python tools/local_ai.py run [name]      work the waiting jobs now, also while somebody uses the PC
python tools/local_ai.py run --free      what AI Watch starts: stop when the PC is needed, go on later from the same place
python tools/local_ai.py list            what waits, what passed, what failed
python tools/local_ai.py find <file>[:<function>[,<function>...]] ... --about "<what the code is for>"
                                         the three most likely bugs of each piece, kept in .local/local_ai/suspects.md;
                                         functions that work together belong in one piece. The bug is not in the list: the same
                                         line with --again names three others (measured 2027-01-01: 3 of 3 times found, without 1 of 3)

WHY (user 2027-01-01): "leave the machine on for long and it keeps working, without waiting for the cloud reset". Measured
that day (docs/experiments/experiment-records.md): Muse Glimmer 1.5 30B on the 12 GB card fixed real bugs of this repo.
It costs no quota and is slower than the cloud models, so it is for small, well described jobs that a QC check can judge.
The user the same day: it works by itself, but only while the PC is really free, and gives the graphics card back for a game
(tools/pc_free.py). Jobs are in .local/local_ai of the main checkout, so every worktree and AI Watch see the same ones.

It never commits, pushes or merges: the change stays in the worktree until a stronger AI has read the diff. The model may read
and edit files in that folder and run QC there, nothing else. Pick checks without a browser: those wait for the PC's one
big QC place, and the model holds the graphics memory while it waits. Needs Magnitude with the model and the Claude Code program.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

import memory
from limitwatch.worktrees import dispatch_lock

ROOT = Path(__file__).resolve().parent.parent
JOBS = memory.main_root(ROOT) / ".local" / "local_ai"
BASE = "http://127.0.0.1:10100/inference"
MODEL = "hf:magnitudedev/Muse-Glimmer-1.5-30B-Magnitude/EQ2/Muse-Glimmer-1.5-30B-EQ2.gguf"
USUAL = {"start": ["magnitude", "serve"], "base": BASE, "model": MODEL}
MINUTES = 40                   # longest time for one job without a pause; the measured ones took 1 to 4 minutes
RETRY_MINUTES = 15             # the graphics memory was full: try again after this
OPEN = ("waiting", "paused")
LATE = "stopped after %d minutes" % MINUTES
# The two texts that were measured. Asked only for bugs it is sure of, the model keeps quiet about some that it did notice.
FIND_SYSTEM = "You review code for a small team. You report only real bugs."
FIND = """Below is a piece of a real project. Somebody reported that it goes wrong for a user. List the 3 most likely real bugs, the most likely first. A stronger reviewer checks your list afterwards, so a good suspicion counts even when you are not sure.
For each: the line of code, the situation, what goes wrong, how sure you are in percent. Be short.

```
# %s
%s
```"""
AGAIN = "\n\nAn earlier review named these. They were checked and none of them is the bug that was reported. Name 3 others:\n"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SYSTEM = ("You are a careful programmer working in a Python and JavaScript repository on Windows. Use the tools to look at the code, "
          "change it and run the check. Search before reading; read only the part you need. Make the smallest change that fully "
          "solves the task. Do not edit files in qc/. Finish only when the check passes, or say plainly what stops you.")
READ_SYSTEM = ("You read files of a Python and JavaScript repository on Windows and answer one question for a small team. You cannot change "
               "anything. Search before reading; read only the part you need. Say for each point where you saw it (file and line). "
               "Say plainly what you did not find; never fill a gap with a guess.")


def git(cwd, *args):
    if not Path(cwd).is_dir():              # the worktree of a job was removed
        return ""
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=NO_WINDOW)
    return r.stdout.strip() if r.returncode == 0 else ""


def settings():
    f = ROOT / "config" / "ai_watch.json"
    return json.loads(f.read_text(encoding="utf-8")).get("local_jobs", {}) if f.is_file() else {}


def mark(cwd):
    """Changes when somebody else touches the folder of a paused job."""
    now = hashlib.sha1((git(cwd, "rev-parse", "HEAD") + git(cwd, "status", "--porcelain") + git(cwd, "diff", "HEAD")).encode())
    for f in git(cwd, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):       # `diff` does not show what is in a new file
        if f and (Path(cwd) / f).is_file():
            now.update((Path(cwd) / f).read_bytes())
    return now.hexdigest()


def refuse(cwd, checks, session=""):
    """Why this folder must not be given to the model; '' when it may. A job with a session goes on with its own changes."""
    branch = git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    if not branch:
        return "%s is not a git folder" % cwd
    if branch in ("main", "master", "HEAD"):
        return "%s is on %s: give the job its own worktree and branch" % (cwd, branch)
    if not session and git(cwd, "status", "--porcelain"):
        return "%s has changes that are not committed: the model's own change could not be told apart" % cwd
    missing = [c for c in checks if not (Path(cwd) / "qc" / "checks" / (c + ".py")).is_file()]
    return "no such check: %s" % ", ".join(missing) if missing else ""


def command(exe, job):
    """Claude Code as the hands of the local model. --safe-mode: no plugins, hooks or rule files, they would fill its
    small memory. Not --bare: that silently takes Grep, Glob and Write away too (2.1.346), and the model then counted log lines by eye."""
    text, system, tools, allowed = job["text"], READ_SYSTEM, "Read,Grep,Glob", ["Read", "Grep", "Glob"]
    if job["checks"]:
        check = "python qc/run_qc.py --no-build %s" % " ".join(job["checks"])
        text = "%s\n\nThe check for this: run exactly  %s  in the current folder. It must pass." % (text, check)
        system, tools, allowed = SYSTEM, "Read,Edit,Write,Grep,Glob,Bash", ["Read", "Edit", "Write", "Grep", "Glob", "Bash(python qc/run_qc.py:*)"]
    talk = ["--session-id", job["session"]]
    if job.get("begun"):
        talk, text = ["--resume", job["session"]], "You were stopped because the PC was needed. Go on with the same job from where you were.\n\n" + text
    return [exe, "--safe-mode", "-p", text, *talk, "--model", MODEL, "--system-prompt", system, "--tools", tools, "--allowedTools", *allowed,
            "--permission-mode", "acceptEdits", "--output-format", "json", "--max-turns", "60"]


def model_env(base=None):
    """Only this one program talks to the local model; no cloud login is handed to it."""
    env = {k: v for k, v in (base if base is not None else os.environ).items()
           if not k.startswith(("ANTHROPIC_", "CLAUDE"))}
    env.update(ANTHROPIC_BASE_URL=BASE + "/anthropic", ANTHROPIC_API_KEY="local", API_TIMEOUT_MS="900000",
               CLAUDE_CODE_MAX_OUTPUT_TOKENS="12000", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
               BASH_DEFAULT_TIMEOUT_MS="1200000", BASH_MAX_TIMEOUT_MS="1200000")     # QC waits its turn on a busy PC
    return env


def finder():
    """The model that searches for bugs: a file of this PC (start, base, model) names a stronger one. It is in the main
    checkout, so that every worktree finds it, and not in JOBS, where every .json is a job."""
    f = memory.main_root(ROOT) / ".local" / "local_ai_finder.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else USUAL


def up(m):
    try:
        with urllib.request.urlopen(m["base"] + "/v1/models", timeout=3) as r:
            return m["model"] in r.read().decode("utf-8", "replace")
    except OSError:
        return False


def serve(m=USUAL, busy=lambda: ""):
    """(program we started or None, error). A server that already runs is used and left running."""
    if up(m):
        return None, ""
    exe = shutil.which(m["start"][0])
    if not exe:
        return None, "%s is not installed on this PC" % m["start"][0]
    p = subprocess.Popen([exe, *m["start"][1:]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                         creationflags=NO_WINDOW)
    ready = False
    try:
        for _ in range(120):
            if up(m):
                ready = True
                return p, ""
            if p.poll() is not None:
                break
            time.sleep(1)
            why = busy()
            if why:
                return None, why
    finally:
        if not ready:            # also when the look at the PC fails: nobody else would stop it
            stop(p)
    return None, "%s did not start, or does not have the model %s (`magnitude models list`)" % (m["start"][0], m["model"])


def release(server, m=USUAL):
    """Give the graphics memory back. Magnitude's service may run all day (any `magnitude` command starts it): then only the
    model goes, in under a second."""
    if server:
        stop(server)
    elif m is USUAL and shutil.which("magnitude"):
        subprocess.run([shutil.which("magnitude"), "models", "stop"], capture_output=True, creationflags=NO_WINDOW)


def stop(p):
    """Our own server and its workers, by process id; that also frees the graphics memory."""
    if p and p.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, creationflags=NO_WINDOW)
        else:
            p.terminate()


def piece(target):
    """The text of FILE or of FILE:function,function (Python only; the longest one when a name comes twice)."""
    path, _, names = target.rpartition(":") if re.search(r":\w+(,\w+)*$", target) else (target, "", "")
    text = Path(path).read_text(encoding="utf-8")
    if not names:
        return text
    parts = []
    for name in names.split(","):
        found = [n for n in ast.walk(ast.parse(text)) if getattr(n, "name", "") == name and hasattr(n, "end_lineno")]
        if not found:
            raise ValueError("no function %s in %s" % (name, path))
        n = max(found, key=lambda n: n.end_lineno - n.lineno)
        parts.append("\n".join(text.splitlines()[n.lineno - 1:n.end_lineno]))
    return "\n\n".join(parts)


def earlier(target):
    """What `find` said before about the same target: the model itself remembers nothing between two calls."""
    f = JOBS / "suspects.md"
    head = r"^## %s  \d{4}-\d\d-\d\d \d\d:\d\d$"
    said = re.findall("(?ms)" + head % re.escape(target) + r"\n(.*?)(?=" + head % r"[^\n]+" + r"|\Z)", f.read_text(encoding="utf-8")) if f.is_file() else []
    return "\n".join(s.strip() for s in said if not s.startswith("no answer: "))


def suspects(target, text, m, before=""):
    body = {"model": m["model"], "messages": [{"role": "system", "content": FIND_SYSTEM}, {"role": "user", "content": FIND % (target, text) + (AGAIN + before if before else "")}],
            "temperature": 1.0, "top_p": 0.95, "top_k": 64, "max_tokens": 16000, "reasoning_effort": "low"}
    ask = urllib.request.Request(m["base"] + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer local"})
    with urllib.request.urlopen(ask, timeout=MINUTES * 60) as r:
        said = json.load(r)["choices"][0]["message"].get("content")
    if not said:
        raise ValueError("the model sent an empty text")
    return said


def find(targets, about="", again=False):
    """Suspicions, not findings: most of them are wrong, so a stronger AI checks each one against the code."""
    try:
        todo, m = [(t, piece(t)) for t in targets], finder()
    except (OSError, ValueError, SyntaxError) as e:
        print("not started: %s" % e)
        return 1
    server, why = serve(m)
    if why:
        print(why)
        return 1
    bad = 0
    JOBS.mkdir(parents=True, exist_ok=True)
    try:
        for target, text in todo:
            try:
                said = suspects(target + (": " + about if about else ""), text, m, earlier(target) if again else "")
            except (OSError, ValueError, KeyError) as e:
                said, bad = "no answer: %s" % e, 1
            out = "## %s  %s\n%s\n" % (target, time.strftime("%Y-%m-%d %H:%M"), said)
            with open(JOBS / "suspects.md", "a", encoding="utf-8") as f:
                f.write(out + "\n")
            print(out, flush=True)
    finally:
        release(server, m)
    return bad


def load(name):
    return json.loads((JOBS / (name + ".json")).read_text(encoding="utf-8"))


def save(job):
    """Whole or not at all: a power cut in the middle must not leave a broken file that stops the board and every later job."""
    JOBS.mkdir(parents=True, exist_ok=True)
    f = JOBS / (job["name"] + ".json")
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    for left in range(20, -1, -1):
        try:
            return os.replace(tmp, f)
        except PermissionError:             # Windows: the board reads it at this moment
            if not left:
                raise
            time.sleep(0.05)


def jobs():
    return [load(p.stem) for p in sorted(JOBS.glob("*.json"), key=lambda p: p.stat().st_mtime)] if JOBS.is_dir() else []


def watched(cmd, busy, **how):
    """(output, error text, exit code, why it was ended early or '') of a program that is ended, with everything it started,
    when its time is over or the PC is needed."""
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="replace", creationflags=NO_WINDOW, **how)
    end = time.monotonic() + MINUTES * 60
    try:
        while True:
            try:
                return (*p.communicate(timeout=max(0.1, min(3, end - time.monotonic()))), p.returncode, "")
            except subprocess.TimeoutExpired:
                if time.monotonic() >= end:
                    return "", "", None, LATE
                why = busy()
                if why:
                    return "", "", None, why
    finally:
        stop(p)                # a check it started would wait for the QC lock for ever


def work(job, exe, busy=lambda: ""):
    """One job. The verdict is the check run by this program, never what the model says."""
    why = refuse(job["cwd"], job["checks"], job.get("session")) if job["checks"] else \
        "" if Path(job["cwd"]).is_dir() else "its folder is gone"
    if not why and job["checks"] and job.get("mark") and job["mark"] != mark(job["cwd"]):
        why = "somebody changed its folder while it was paused"
    if not why and job["checks"] and job.get("begun") and not job.get("mark") and git(job["cwd"], "status", "--porcelain"):
        why = "the PC was stopped in the middle of it, so nobody knows who made the changes in its folder: read them"
    if not why and job["checks"] and not job.get("session") and job.get("head") and job["head"] != git(job["cwd"], "rev-parse", "HEAD"):
        why = "somebody committed in its folder after it was added: look, then add it again"
    if why:
        return dict(job, state="failed", why=why)
    job = dict(job, state="paused", why="at work now, or the PC was stopped in the middle", mark="",
               session=job.get("session") or str(uuid.uuid4()))
    save(dict(job, begun=True))          # first: after a power cut the next start goes on instead of starting over
    began = time.monotonic()

    def pause(why):
        return dict(job, begun=True, why=why, mark=mark(job["cwd"]), seconds=(job.get("seconds") or 0) + round(time.monotonic() - began))

    said, err, _, ended = watched(command(exe, job), busy, cwd=job["cwd"], env=model_env())
    if ended and ended != LATE:
        return pause(ended)
    if "No conversation found" in said + err:          # it was stopped before the program wrote its first line
        return work(dict(job, session="", begun=False, state="waiting"), exe, busy) if not job["checks"] or not git(job["cwd"], "status", "--porcelain") else \
            dict(job, state="failed", why="its conversation is lost and its folder has changes: read them")
    try:
        out = json.loads(said)
    except ValueError:
        out = {"result": ended or (err or said or "no answer")[-500:]}
    job = dict(job, begun=True, seconds=(job.get("seconds") or 0) + round(time.monotonic() - began), turns=out.get("num_turns"),
               said=str(out.get("result"))[:1500], tokens=(out.get("usage") or {}).get("output_tokens"))
    if out.get("is_error", True) and ("InsufficientMemory" in job["said"] or "enough GPU memory" in job["said"]):
        return dict(job, mark=mark(job["cwd"]), retry_at=time.time() + RETRY_MINUTES * 60,
                    why="not enough free graphics memory now: close a game or the voice model, then run again")
    if not job["checks"]:
        if ended or out.get("is_error") or not out.get("result"):
            return dict(job, state="failed", why=ended or "no answer")
        (JOBS / (job["name"] + ".md")).write_text(str(out["result"]), encoding="utf-8")
        return dict(job, state="answered", why="")
    changed = [f for f in git(job["cwd"], "status", "--porcelain").splitlines() if f]
    if not changed:
        return dict(job, state="failed", why="it changed nothing")
    if any("qc/" in f for f in changed):
        return dict(job, state="failed", why="it changed the tests: read the diff before you use anything")
    _, _, code, ended = watched(test(job["checks"]), busy, cwd=job["cwd"])
    if ended and ended != LATE:
        return pause(ended)
    return dict(job, state="passed" if code == 0 else "failed", why="" if code == 0 else ended or "the check is red", files=len(changed))


def test(checks):
    return [sys.executable, "qc/run_qc.py", "--no-build", *checks]


def to_read():
    """Finished jobs that nobody took yet: a commit or a removed worktree means somebody did; an answer is taken by `read`."""
    return [j for j in jobs() if j["state"] not in OPEN and (j["state"] != "read" if not j["checks"] else
                                                             j.get("head") and git(j["cwd"], "rev-parse", "HEAD") == j["head"])]


def summary():
    """Lines for the board."""
    return ["LOCAL MODEL  " + line(j) for j in jobs() if j["state"] in OPEN] + ["LOCAL MODEL  " + line(j) for j in to_read()]


def rows():
    """The same jobs as data, for the board that Prasan shows (`handoff.py board --json`)."""
    return [{"task": j["name"], "title": j["text"][:120], "summary": "", "state": state, "pr": None, "next": line(j), "waiting": "",
             "owner": "Muse", "updated": "", "eta": ""}
            for state, some in (("queued", [j for j in jobs() if j["state"] in OPEN]), ("review", to_read())) for j in some]


def waiting(folder):
    """True when the jobs folder of a main checkout holds work for the local model. AI Watch stays on for it."""
    try:
        return any(json.loads(p.read_text(encoding="utf-8")).get("state") in OPEN for p in Path(folder).glob("*.json"))
    except (OSError, ValueError):
        return True                         # a job is being written at this moment


def start_when_free(cfg, python, flags):
    """AI Watch asks this at every look: start `run --free` when a job can go on, nothing runs yet and the PC is free."""
    if not any(j["state"] in OPEN and j.get("retry_at", 0) < time.time() for j in jobs()):
        return ""
    needed = JOBS / "pc_needed"             # without a rest the model is loaded again and again between two short looks of another program
    if needed.is_file() and time.time() - needed.stat().st_mtime < cfg["idle_minutes"] * 60:
        return ""
    with dispatch_lock(JOBS) as nobody_else:
        if not nobody_else:
            return ""
        import pc_free
        why = pc_free.why_not(cfg)
    if why:
        return ""
    with open(JOBS / "runner.log", "a", encoding="utf-8") as log:
        subprocess.Popen([python, str(Path(__file__).resolve()), "run", "--free"], cwd=ROOT, creationflags=flags,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=os.name != "nt")
    return "the PC is free: local model jobs go on"


def run_jobs(name="", free=False):
    todo = [j for j in jobs() if (j["name"] == name if name else j["state"] in OPEN and (not free or j.get("retry_at", 0) < time.time()))]
    if not todo:
        print("nothing to do")
        return 0
    exe = shutil.which("claude")
    if not exe:
        print("Claude Code is not installed on this PC")
        return 1
    busy = lambda: ""                                                                                 # noqa: E731
    if free:
        import pc_free
        busy = pc_free.Busy(settings(), int(BASE.split(":")[2].split("/")[0]))
    server, why = serve(busy=busy)
    if why:
        if free:
            (JOBS / "pc_needed").touch()
        print(why)
        return 1
    bad = 0
    try:
        for job in todo:
            job = work(job, exe, busy)
            save(job)
            print(line(job), flush=True)
            bad += job["state"] not in ("passed", "answered")
            if job["state"] in OPEN:
                if free:
                    (JOBS / "pc_needed").touch()
                break
    finally:
        release(server)
    return 1 if bad else 0


def line(job):
    took = " %ss" % job["seconds"] if job.get("seconds") else ""
    note = job.get("why") or ("read it, new files too: git -C \"%s\" status, then diff" % job["cwd"] if job["state"] == "passed" else
                             "nobody checked it: python tools/local_ai.py read %s" % job["name"] if job["state"] == "answered" else "")
    return "%-8s %s%s%s" % (job["state"], job["name"], took, "  " + note if note else "")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("text")
    a.add_argument("--cwd", default=".")
    a.add_argument("--check", nargs="+", default=[])
    r = sub.add_parser("run")
    r.add_argument("name", nargs="?")
    r.add_argument("--free", action="store_true")
    sub.add_parser("list")
    sub.add_parser("read").add_argument("name")
    f = sub.add_parser("find")
    f.add_argument("target", nargs="+")
    f.add_argument("--about", required=True)      # without it the model missed bugs that it had found before
    f.add_argument("--again", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "find":
        with dispatch_lock(JOBS) as nobody_else:
            if not nobody_else:
                print("the local model is busy with a job: python tools/local_ai.py list")
                return 1
            return find(args.target, args.about, args.again)
    if args.cmd == "list":
        print("\n".join(map(line, jobs())) or "no jobs")
        return 0
    if args.cmd == "read":
        job = load(args.name)
        if job["state"] not in ("answered", "read"):
            print("no answer: " + line(job))
            return 1
        print((JOBS / (args.name + ".md")).read_text(encoding="utf-8"))
        save(dict(job, state="read"))
        return 0
    if args.cmd == "add":
        checks = [c if c.startswith("check_") else "check_" + c for c in args.check]
        cwd = str(Path(args.cwd).resolve())
        why = "a name is small letters, digits and -" if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.name) else refuse(cwd, checks) if checks else ""
        if not why and any(j["name"] == args.name and j["state"] in (*OPEN, "answered") for j in jobs()):
            why = "a job with this name is not finished, or nobody read its answer"
        if not why and checks:
            now = subprocess.run(test(checks), cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", creationflags=NO_WINDOW)
            if now.returncode == 0:
                why = "its check is already green. Write and commit a test that fails until the job is done"
            elif not re.search(r"[1-9]\d* failed", now.stdout):          # refused, crashed: that says nothing about the job
                why = "its check does not come to a line that fails: " + (now.stdout + now.stderr).strip()[-300:]
        if why:
            print("not added: " + why)
            return 1
        save({"name": args.name, "text": args.text, "cwd": cwd, "checks": checks, "state": "waiting", "head": git(cwd, "rev-parse", "HEAD")})
        print("waiting: %s. AI Watch starts it when nobody uses the PC; now: python tools/local_ai.py run %s" % (args.name, args.name))
        return 0
    with dispatch_lock(JOBS) as nobody_else:          # the card holds one model
        if not nobody_else:
            print("the local model is busy with another job")
            return 1
        return run_jobs(args.name, args.free)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
