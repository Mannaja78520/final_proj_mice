"""One small improvement a day, by itself, when nobody needs the AIs (user 2026-12-23).

When AI Watch has nothing left to do, it asks this file for one job. A job comes only from fresh evidence on this
PC or in the last merged pull requests, never from an old task file:
- a way of working that failed twice or more lately and never worked since (tools/worked.py), or
- a check or tool that a merged pull request says was not run, and that this PC can run.
It says no while a person needs the AIs, plays a full-screen game, or no AI has quota to spare. The job runs one
round of one AI with a token limit and a clock (tools/limitwatch/one_shot.py) and lands by the normal PR and QC.

python tools/idle_improve.py show    what it would pick now and why not; starts nothing
python tools/idle_improve.py run     what tools/rc_watchdog.ps1 calls once `idle_next` is in the past
Settings: config/ai_watch.json `idle_improve`.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import handoff_lease as L  # noqa: E402
import handoff_live as HL  # noqa: E402
import timings  # noqa: E402
import worked  # noqa: E402
from limitwatch import one_shot, share  # noqa: E402
from limitwatch.worktrees import dispatch_lock, ensure_worktree  # noqa: E402

DEFAULTS = {"enabled": True, "max_units": 600000, "max_minutes": 40, "min_5h_left": 40, "hours_after_job": 20,
            "hours_after_no": 1, "retry_days": 14, "evidence_days": 14, "pr_days": 7, "open_pr_days": 3}
NOT_RUN = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?Not run(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.*)$", re.M | re.I)
TOKEN = re.compile(r"\bcheck_[a-z0-9_]+\b|\b(?:tools|qc)/[\w/]+\.py\b")
# a clause with one of these is not something this PC can do alone, or it already ran on GitHub
NOT_HERE = re.compile(r"\b(nothing|github|full[- ]qc|ci|robots?|lab|cameras?|person|people|user|boards?|nuc|hardware|real|vm|"
                      r"virtual|deploy\w*|gpu|vram|voice|admin|laptop|phone|quota|external|provider|login)\b", re.I)


def settings(cfg):
    return dict(DEFAULTS, **{k: v for k, v in (cfg.get("idle_improve") or {}).items() if k in DEFAULTS})


def _t(stamp):
    try:
        got = dt.datetime.fromisoformat((stamp or "").strip())
    except (ValueError, AttributeError):
        return None
    return got if got.tzinfo else got.astimezone()


def _read(path, empty):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty


# ---- what could be done --------------------------------------------------

def from_memory(root, now, days):
    out = []
    for ls in worked.group(worked.load(root)):
        at = _t(ls.get("at"))
        if ls["failed"] >= 2 and not ls["worked"] and at and now - at <= dt.timedelta(days=days):
            out.append({"key": "way:%s|%s" % (ls["key"], ",".join(ls["files"][:2])), "kind": "way", "n": ls["failed"],
                        "way": " ".join(ls["way"].split())[:200], "why": " ".join((ls.get("why") or "").split())[:200],
                        "files": list(ls["files"])[:6], "evidence": [str(e)[:80] for e in ls["evidence"][:4]]})
    return sorted(out, key=lambda c: -c["n"])


def from_timings(root, days):
    """What the apps on this PC measured as failing or slow (main_python/timelog.py)."""
    out = timings.summary(timings.rows(timings.folders(Path(root)), days))
    return [dict(g, key="perf:%s %s" % (g["app"], g["what"]), kind="perf") for g in timings.problems(out)]


def exists(root, token):
    path = ("qc/checks/%s.py" % token) if token.startswith("check_") else token
    return path if (Path(root) / path).is_file() else ""


def from_not_run(root, prs):
    """Only the number of the pull request and the name of a file of this repo go on: the text is not ours."""
    out, seen = [], set()
    for pr in prs:
        for line in NOT_RUN.findall((pr.get("body") or "").replace("\r\n", "\n")):
            for clause in re.split(r";|\.\s", line):
                if NOT_HERE.search(clause):
                    continue
                for token in TOKEN.findall(clause):
                    path = exists(root, token)
                    if path and path not in seen:
                        seen.add(path)
                        out.append({"key": "run:" + path, "kind": "run", "path": path, "pr": int(pr["number"])})
    return out


def merged_prs(root, now, days, run=HL.run):
    """(pull requests merged lately, error). A repo that is not on GitHub has none and no error."""
    repo = HL.origin_slug(root)
    if not repo:
        return [], ""
    since = (now - dt.timedelta(days=days)).date().isoformat()
    rc, out, err = run(["gh", "pr", "list", "-R", repo, "--state", "merged", "--search", "merged:>=" + since,
                        "--limit", "100", "--json", "number,body"], str(root))
    try:
        if rc == 0:
            return json.loads(out), ""
    except ValueError as e:
        err = str(e)
    return [], (err.strip().splitlines() or ["gh failed"])[0][:120]


def candidates(root, now, s, run=HL.run):
    prs, err = merged_prs(root, now, s["pr_days"], run)
    return (from_memory(root, now, s["evidence_days"]) + from_timings(root, s["evidence_days"])
            + from_not_run(root, prs)), err


def pick(found, history, now, days):
    lately = {h.get("key") for h in history if _t(h.get("at")) and now - _t(h["at"]) < dt.timedelta(days=days)}
    return next((c for c in found if c["key"] not in lately), None)


# ---- may it run ----------------------------------------------------------

def fullscreen():
    """True while a full-screen game, film or presentation has the screen (Windows says so itself)."""
    if os.name != "nt":
        return False
    import ctypes
    state = ctypes.c_int(0)
    if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) != 0:
        return False
    return state.value in (2, 3, 4)


def spare_agent(d, now, s, quotas):
    """The AI with the most quota to spare, or ''. Quota that cannot be read is a no."""
    best = []
    for i, agent in enumerate(d.registry.prefer_order("normal")):
        q = (quotas or {}).get(agent)
        if not q or q.status != "ok" or not d._is_ready(agent, now, quotas):
            continue
        live = q.active_buckets(now)
        short = [b.left_percent for b in live if b.window == "5h"]
        week = [share.surplus(b, now) for b in live if b.window == "week"]
        if not short or min(short) < s["min_5h_left"] or not week or None in week or min(week) < 0:
            continue
        best.append((-min(week), i, agent))
    return min(best)[2] if best else ""


def last_job_open(d, entries, history, now, days):
    """Why the last job still counts as open, or ''. One that ended by itself does not hold the next one back."""
    if not history:
        return ""
    last = history[-1]
    if last["task"] in d.state.get("auto_jobs", {}):
        return "the last job still runs: " + last["task"]
    if any(n == last["task"] and t.f.get("Waiting-for", "").strip().lower() == one_shot.ENDED for n, t, _ in entries):
        return ""
    at = _t(last.get("at"))
    if last["branch"] in d._open_prs and at and now - at <= dt.timedelta(days=days):
        return "the pull request of the last job is open: " + last["task"]
    return ""


def decide(w, now, run=HL.run, screen=fullscreen, clock=True):
    """(why not, agent, candidate). Reads only. clock=False: the caller has already looked at `idle_next`."""
    s, d = settings(w.cfg), w.dispatcher
    if not s["enabled"]:
        return "switched off in config/ai_watch.json", "", None
    due = _t(_text(w.out / "idle_next")) if clock else None
    if due and now < due:
        return "too early, next try " + due.astimezone().strftime("%d %b %H:%M"), "", None
    if screen():
        return "a full-screen program is on", "", None
    if not d:
        return "no dispatcher", "", None
    entries = d.discover_tasks(now, do_fetch=True)
    if d._unsure_reason:
        return "the board cannot be read: " + d._unsure_reason, "", None
    history = _read(w.out / "idle_history.json", [])
    why = last_job_open(d, entries, history, now, s["open_pr_days"])
    if why:
        return why, "", None
    if w.has_active_work(now):
        return "there is other work", "", None
    agent = spare_agent(d, now, s, w.quota_reader.read_all(now) if w.quota_reader else None)
    if not agent:
        return "no AI has quota to spare", "", None
    found, err = candidates(w.repo_root, now, s, run)
    one = pick(found, history, now, s["retry_days"])
    if one:
        return "", agent, one
    return ("GitHub cannot be read: " + err) if err else NOTHING, "", None


NOTHING = "nothing with fresh evidence"


def _text(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


# ---- the job -------------------------------------------------------------

def brief(c):
    """(title, goal, first step, how it is checked, evidence lines) of a candidate."""
    if c["kind"] == "run":
        test = c["path"].startswith("qc/checks/")
        cmd = ("python qc/run_qc.py " + Path(c["path"]).stem) if test else "python " + c["path"]
        return ("Run what a merged pull request left out: " + Path(c["path"]).name,
                "Pull request %d was merged and says `%s` was not run. Run it on this PC and fix what it finds." % (c["pr"], c["path"]),
                "Read how `%s` is used, run it (`%s`, with its own test or dry option when it has one) and fix the cause of "
                "a failure in the code it tests." % (c["path"], cmd),
                "`%s` passes" % c["path"], ["pull request %d, line `Not run:`" % c["pr"]])
    if c["kind"] == "perf":
        name = "%s: %s" % (c["app"], c["what"])
        return ("Make it faster or stop it failing: " + name,
                "`%s` ran %d times lately, failed %d times, middle time %s ms. Fix the cause." % (name, c["n"], c["errors"], c["p50"]),
                "Find the code for this route or step, measure it, fix the cause. Take any real gain with no loss of quality.",
                "a check or a measurement that is better after the fix than before it",
                ["`python tools/timings.py` on this PC: p95 %s ms, last error: %s" % (c["p95"], c["error"] or "none")])
    files = ", ".join("`%s`" % f for f in c["files"]) or "no file was recorded"
    return ("Find why one way of working keeps failing",
            "This way failed %d times lately and never worked: \"%s\". Find the cause and fix it, so the next AI does not "
            "lose time on it." % (c["n"], c["way"]),
            "Read the evidence and these files: %s. Reproduce the failure, then fix the cause, not the symptom." % files,
            "a check that fails before the fix and passes after it",
            ["last reason given: \"%s\"" % (c["why"] or "none")] + ["evidence: %s" % e for e in c["evidence"]])


def task_text(c, agent, branch, sha, now, s):
    title, goal, step, check, evidence = brief(c)
    return "\n".join([
        "# " + title, "", "Owner:", "Conversation:", "Lease-until:", "Status: doing", "Waiting-for:",
        "Updated: " + L.stamp(now), "Branch: " + branch, "Last commit: " + sha, "Tier: normal", "Kind: project",
        "Queue: auto", "Queue-reason: idle improvement", "One-shot: %s %d %d" % (agent, s["max_units"], s["max_minutes"]), "",
        "## Goal", goal, "",
        "## Requirements and decisions",
        "- User 2026-12-23: improve the system in idle time by itself, inside a token limit, by normal PR and QC.",
        "- One coherent change, at most 3 code files. Finish it in this one round of %d minutes; nobody sends it again." % s["max_minutes"],
        "- Write each changed file in the table under `## File status` before you edit it: when the time is up only those are saved to GitHub.",
        "- Do not touch rule files, `.github/`, guards, `tools/limitwatch/`, secrets, friend repos, real hardware, or "
        "experiment and thesis data. Delete nothing.",
        "- When the problem is already gone, or the fix would break a line above: write that under `## Done` and set Status: done. "
        "That is a good result.", "",
        "## Doing now",
        "- " + step, "- Files: only the ones the cause is in. Checked by: %s, then `python qc/run_qc.py --changed --quiet`." % check, "",
        "## Facts found"] + ["- " + e for e in evidence] + [
        "", "## File status", "Baseline: " + sha, "", "| File | Change | State | Verification | Commit |",
        "| --- | --- | --- | --- | --- |", "", "## Done", "", "## Next", "1. The step under Doing now.", ""])


def make_task(root, c, agent, now, s, run=HL.run):
    """(name, branch, error): one new branch from origin/main with one task file, committed there."""
    word = Path(c["path"]).stem if c["kind"] == "run" else c["what"] if c["kind"] == "perf" else c["way"]
    slug = "-".join(re.findall(r"[a-z0-9]+", word.lower())[:4])[:32].strip("-") or "fix"
    name = "idle-%s-%s" % (slug, now.astimezone().strftime("%m%d"))
    branch = "claude/" + name

    def git(*args, cwd=root):
        rc, out, err = run(["git"] + list(args), str(cwd))
        return rc, (out if rc == 0 else err).strip()
    rc, sha = git("rev-parse", "--short=8", "origin/main")
    if rc:
        return "", "", "origin/main is not here: " + sha[:120]
    rc, out = git("branch", "--no-track", branch, "origin/main")
    if rc:
        return "", "", "no new branch: " + out[:120]
    wt, err = ensure_worktree(root, branch)
    if not wt:
        git("branch", "-D", branch)              # made just above and empty; left there it blocks every later try today
        return "", "", err
    path = Path(wt) / "handoff" / "tasks" / (name + ".md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(task_text(c, agent, branch, sha, now, s).encode("utf-8"))
    rel = "handoff/tasks/%s.md" % name
    rc, out = git("add", rel, cwd=wt)
    if rc == 0:
        rc, out = git("commit", "-m", "WIP: idle job %s" % name, "--", rel, cwd=wt)
    if rc:
        path.unlink(missing_ok=True)             # an uncommitted task file would still be started
        git("worktree", "remove", "--force", str(wt))       # both made just above: nothing of anyone is in them
        git("branch", "-D", branch)
        return "", "", "the task file could not be committed: " + out[-120:]
    return name, branch, ""


def _next(w, now, hours):
    w.out.mkdir(parents=True, exist_ok=True)
    (w.out / "idle_next").write_text((now + dt.timedelta(hours=hours)).isoformat(timespec="seconds"), encoding="utf-8")


def run(w, now=None, gh=HL.run, screen=fullscreen):
    """True when a job was made. Whatever goes wrong here is a no, never a reason to stay awake."""
    now = now or w.now()
    s = settings(w.cfg)
    try:
        if not s["enabled"]:
            return False
        with dispatch_lock(w.out) as mine:
            if not mine:
                return False
            due = _t(_text(w.out / "idle_next"))
            if due and now < due:
                return False
            _next(w, now, s["hours_after_no"])       # first: a crash below must not try again at once
            why, agent, c = decide(w, now, gh, screen, clock=False)
            if not c:
                if why == NOTHING:
                    _next(w, now, s["hours_after_job"])
                w.event("IDLE no job: " + why)
                return False
            name, branch, err = make_task(w.repo_root, c, agent, now, s)
            if err:
                w.event("IDLE no job: " + err)
                return False
            _next(w, now, s["hours_after_job"])
            history = _read(w.out / "idle_history.json", [])[-99:]
            history.append({"at": now.isoformat(timespec="seconds"), "task": name, "key": c["key"], "branch": branch, "agent": agent})
            (w.out / "idle_history.json").write_text(json.dumps(history, indent=1), encoding="utf-8")
            w.event("IDLE job %s for %s: %s" % (name, agent, c["key"]))
            return True
    except Exception as e:                           # noqa: BLE001
        w.event("IDLE ERROR %r" % e)
        return False



# ---- commands ------------------------------------------------------------

def cmd_run(aw, w):
    """For rc_watchdog.ps1. The watcher is only started when there is a job for it."""
    if aw.watcher_pid(w) or (w.out / "stop").exists():
        print("nothing to do: the watcher runs (it asks by itself) or it was told to stop")
        return 0
    if not run(w):
        print("no job")
        return 0
    return aw.cmd_start(argparse.Namespace(config=None, out=None)) or 0


def cmd_show(aw, w):
    now = w.now()
    why, agent, c = decide(w, now)
    print("now: %s" % (why or "would start `%s` with %s" % (c["key"], agent)))
    for h in reversed(_read(w.out / "idle_history.json", [])[-10:]):
        print("  %s  %s  %s" % (h["at"][:16], h["task"], h["key"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "show"])
    args = ap.parse_args(argv)
    import ai_watch as aw
    w = aw.make(argparse.Namespace(config=None, out=None))
    return (cmd_run if args.cmd == "run" else cmd_show)(aw, w)


if __name__ == "__main__":
    sys.exit(main())
