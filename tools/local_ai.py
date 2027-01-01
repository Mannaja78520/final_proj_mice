"""Give small coding jobs to the model on this PC, for the hours when the PC is idle or the cloud AIs are at their limit.

python tools/local_ai.py add <name> "<what to do>" --cwd <worktree> --check <qc check> [<qc check> ...]
python tools/local_ai.py run [name]      work the waiting jobs one after the other (loads the model, unloads it again)
python tools/local_ai.py list            what waits, what passed, what failed
python tools/local_ai.py find <file>[:<function>[,<function>...]] ... --about "<what the code is for>"
                                         the three most likely bugs of each piece, kept in .local/local_ai/suspects.md;
                                         functions that work together belong in one piece

WHY (user 2027-01-01): "leave the machine on for long and it keeps working, without waiting for the cloud reset". Measured
that day (docs/experiments/experiment-records.md): Muse Glimmer 1.5 30B on the 12 GB card fixed real bugs of this repo.
It costs no quota and is slower than the cloud models, so it is for small, well described jobs that a QC check can judge.

It never commits, pushes or merges: the change stays in the worktree until a stronger AI has read the diff. The model may read
and edit files in that folder and run QC there, nothing else. Pick checks without a browser: those wait for the PC's one
big QC place, and the model holds the graphics memory while it waits. Needs Magnitude with the model and the Claude Code program.
"""
import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import memory

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / ".local" / "local_ai"
BASE = "http://127.0.0.1:10100/inference"
MODEL = "hf:magnitudedev/Muse-Glimmer-1.5-30B-Magnitude/EQ2/Muse-Glimmer-1.5-30B-EQ2.gguf"
USUAL = {"start": ["magnitude", "serve"], "base": BASE, "model": MODEL}
MINUTES = 40                   # longest time for one job; the measured ones took 1 to 4 minutes
# The two texts that were measured. Asked only for bugs it is sure of, the model keeps quiet about some that it did notice.
FIND_SYSTEM = "You review code for a small team. You report only real bugs."
FIND = """Below is a piece of a real project. Somebody reported that it goes wrong for a user. List the 3 most likely real bugs, the most likely first. A stronger reviewer checks your list afterwards, so a good suspicion counts even when you are not sure.
For each: the line of code, the situation, what goes wrong, how sure you are in percent. Be short.

```
# %s
%s
```"""
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SYSTEM = ("You are a careful programmer working in a Python and JavaScript repository on Windows. Use the tools to look at the code, "
          "change it and run the check. Search before reading; read only the part you need. Make the smallest change that fully "
          "solves the task. Do not edit files in qc/. Finish only when the check passes, or say plainly what stops you.")


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=NO_WINDOW)
    return r.stdout.strip() if r.returncode == 0 else ""


def refuse(cwd, checks):
    """Why this folder must not be given to the model; '' when it may."""
    branch = git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    if not branch:
        return "%s is not a git folder" % cwd
    if branch in ("main", "master", "HEAD"):
        return "%s is on %s: give the job its own worktree and branch" % (cwd, branch)
    if git(cwd, "status", "--porcelain"):
        return "%s has changes that are not committed: the model's own change could not be told apart" % cwd
    missing = [c for c in checks if not (Path(cwd) / "qc" / "checks" / (c + ".py")).is_file()]
    return "no such check: %s" % ", ".join(missing) if missing else ""


def command(exe, job):
    """Claude Code as the hands of the local model. --bare: no plugins, hooks or rule files, they would fill its small memory."""
    check = "python qc/run_qc.py --no-build %s" % " ".join(job["checks"])
    text = "%s\n\nThe check for this: run exactly  %s  in the current folder. It must pass." % (job["text"], check)
    return [exe, "--bare", "-p", text, "--model", MODEL, "--system-prompt", SYSTEM, "--tools", "Read,Edit,Write,Grep,Glob,Bash",
            "--allowedTools", "Read", "Edit", "Write", "Grep", "Glob", "Bash(python qc/run_qc.py:*)",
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


def serve(m=USUAL):
    """(program we started or None, error). A server that already runs is used and left running."""
    if up(m):
        return None, ""
    exe = shutil.which(m["start"][0])
    if not exe:
        return None, "%s is not installed on this PC" % m["start"][0]
    p = subprocess.Popen([exe, *m["start"][1:]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                         creationflags=NO_WINDOW)
    for _ in range(120):
        if up(m):
            return p, ""
        if p.poll() is not None:
            break
        time.sleep(1)
    stop(p)
    return None, "%s did not start, or does not have the model %s (`magnitude models list`)" % (m["start"][0], m["model"])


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


def suspects(target, text, m):
    body = {"model": m["model"], "messages": [{"role": "system", "content": FIND_SYSTEM}, {"role": "user", "content": FIND % (target, text)}],
            "temperature": 1.0, "top_p": 0.95, "top_k": 64, "max_tokens": 16000, "reasoning_effort": "low"}
    ask = urllib.request.Request(m["base"] + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer local"})
    with urllib.request.urlopen(ask, timeout=MINUTES * 60) as r:
        said = json.load(r)["choices"][0]["message"].get("content")
    if not said:
        raise ValueError("the model sent an empty text")
    return said


def find(targets, about=""):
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
                said = suspects(target + (": " + about if about else ""), text, m)
            except (OSError, ValueError, KeyError) as e:
                said, bad = "no answer: %s" % e, 1
            out = "## %s  %s\n%s\n" % (target, time.strftime("%Y-%m-%d %H:%M"), said)
            with open(JOBS / "suspects.md", "a", encoding="utf-8") as f:
                f.write(out + "\n")
            print(out, flush=True)
    finally:
        stop(server)
    return bad


def load(name):
    return json.loads((JOBS / (name + ".json")).read_text(encoding="utf-8"))


def save(job):
    JOBS.mkdir(parents=True, exist_ok=True)
    (JOBS / (job["name"] + ".json")).write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")


def jobs():
    return [load(p.stem) for p in sorted(JOBS.glob("*.json"), key=lambda p: p.stat().st_mtime)] if JOBS.is_dir() else []


def work(job, exe):
    """One job. The verdict is the check run by this program, never what the model says."""
    why = refuse(job["cwd"], job["checks"])
    if why:
        return dict(job, state="failed", why=why)
    began = time.monotonic()
    p = subprocess.Popen(command(exe, job), cwd=job["cwd"], env=model_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    try:
        said, err = p.communicate(timeout=MINUTES * 60)
        out = json.loads(said)
    except subprocess.TimeoutExpired:
        out = {"result": "stopped after %d minutes" % MINUTES}
    except ValueError:
        out = {"result": (err or said or "no answer")[-500:]}
    finally:
        stop(p)                # with its children: a check it started would wait for the QC lock for ever
    job = dict(job, seconds=round(time.monotonic() - began), turns=out.get("num_turns"), said=str(out.get("result"))[:1500],
               tokens=(out.get("usage") or {}).get("output_tokens"))
    if "InsufficientMemory" in job["said"] or "enough GPU memory" in job["said"]:
        return dict(job, state="waiting", why="not enough free graphics memory now: close a game or the voice model, then run again")
    changed = [f for f in git(job["cwd"], "status", "--porcelain").splitlines() if f]
    if not changed:
        return dict(job, state="failed", why="it changed nothing")
    if any("qc/" in f for f in changed):
        return dict(job, state="failed", why="it changed the tests: read the diff before you use anything")
    q = subprocess.run([sys.executable, "qc/run_qc.py", "--no-build", *job["checks"]], cwd=job["cwd"], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    return dict(job, state="passed" if q.returncode == 0 else "failed", why="" if q.returncode == 0 else "the check is red",
                files=len(changed))


def line(job):
    took = " %ss" % job["seconds"] if job.get("seconds") else ""
    note = job.get("why") or ("read it, new files too: git -C \"%s\" status, then diff" % job["cwd"] if job["state"] == "passed" else "")
    return "%-8s %s%s%s" % (job["state"], job["name"], took, "  " + note if note else "")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("text")
    a.add_argument("--cwd", required=True)
    a.add_argument("--check", nargs="+", required=True)
    sub.add_parser("run").add_argument("name", nargs="?")
    sub.add_parser("list")
    f = sub.add_parser("find")
    f.add_argument("target", nargs="+")
    f.add_argument("--about", required=True)      # without it the model missed bugs that it had found before
    args = ap.parse_args(argv)
    if args.cmd == "find":
        return find(args.target, args.about)
    if args.cmd == "list":
        print("\n".join(map(line, jobs())) or "no jobs")
        return 0
    if args.cmd == "add":
        checks = [c if c.startswith("check_") else "check_" + c for c in args.check]
        cwd = str(Path(args.cwd).resolve())
        why = "a name is small letters, digits and -" if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.name) else refuse(cwd, checks)
        if why:
            print("not added: " + why)
            return 1
        save({"name": args.name, "text": args.text, "cwd": cwd, "checks": checks, "state": "waiting"})
        print("waiting: %s. Start it with: python tools/local_ai.py run" % args.name)
        return 0
    todo = [j for j in jobs() if (j["name"] == args.name if args.name else j["state"] == "waiting")]
    if not todo:
        print("nothing to do")
        return 0
    exe = shutil.which("claude")
    if not exe:
        print("Claude Code is not installed on this PC")
        return 1
    server, why = serve()
    if why:
        print(why)
        return 1
    bad = 0
    try:
        for job in todo:
            job = work(job, exe)
            save(job)
            print(line(job), flush=True)
            bad += job["state"] != "passed"
    finally:
        stop(server)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
