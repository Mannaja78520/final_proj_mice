"""Lease-aware single dispatcher for handoff/tasks/*.md (user 2026-12-02).

Implements the watcher's four lease actions on top of tools/handoff_lease.py:
- DONE: verified only when Last commit is on origin (handoff_lease.on_origin).
- REASSIGN: when a task's owner goes LOST or its AI is unavailable, claim via
  create-exclusive lock + git commit/push (refused push = rollback + back off),
  update the board, and dispatch the next available AI with a short prompt.
- RETURN: when the original AI is back and nobody holds a live lease, hand the
  task back the same way (never while a live lease exists).
- UNCLEAR: when heartbeat is stale but the owner's conversation process is alive,
  ask one short status question inside the SAME conversation at cheapest effort
  and write the answer into the task file instead of guessing.
"""
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import handoff_lease as L  # noqa: E402
from .failover import FailoverPolicy  # noqa: E402
from .jobs import NO_WINDOW, pid_alive, session_running  # noqa: E402

UTC = dt.timezone.utc


def _iso(t):
    return t.astimezone(UTC).isoformat() if t else None


def _t(s):
    return dt.datetime.fromisoformat(s) if s else None


def _text(chunk):
    if chunk is None:
        return ""
    return chunk.decode("utf-8", errors="replace") if isinstance(chunk, bytes) else str(chunk)


def _conv_id(value):
    """Extract conversation id from 'codex 019a...', 'agy 146e...', or bare id."""
    parts = (value or "").strip().split()
    return parts[-1] if parts else ""


def _append_status_note(text, stamp_str, agent_id, answer):
    note = "- %s (%s): %s\n" % (stamp_str, agent_id, answer.strip().replace("\n", " / ")[:240])
    if re.search(r"^## Status check\b", text, re.M):
        return re.sub(r"(^## Status check[^\n]*\n)", lambda m: m.group(1) + note, text, count=1, flags=re.M)
    sep = "" if text.endswith("\n") else "\n"
    return text + sep + "\n## Status check\n" + note


class LeaseDispatcher:
    def __init__(self, registry, pinger, repo_root, state, now=None,
                 popen_fn=None, git_fn=None, session_alive_fn=None, event_fn=None, pid_alive_fn=None,
                 quota_reader=None, failover=None):
        self.registry = registry
        self.pinger = pinger
        self.repo_root = Path(repo_root)
        self.tasks_dir = self.repo_root / "handoff" / "tasks"
        self.state = state
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.popen_fn = popen_fn or subprocess.Popen
        self.git_fn = git_fn or self._default_git
        self.session_alive_fn = session_alive_fn or session_running
        self.event = event_fn or (lambda msg: None)
        self.pid_alive_fn = pid_alive_fn or pid_alive
        self.quota_reader = quota_reader
        self.failover = failover or FailoverPolicy(registry, state, clock=getattr(pinger, "clock", None))
        self._procs = {}
        self.state.setdefault("auto_jobs", {})
        self.state.setdefault("reassigned", {})
        self.state.setdefault("status_asked", {})

    def _default_git(self, *args):
        p = subprocess.run(["git"] + list(args), cwd=str(self.repo_root), capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    def _git_rc(self, *args):
        res = self.git_fn(*args)
        return res[0] if isinstance(res, tuple) else int(res)

    def is_done(self, task):
        """Rule 5: DONE only when Status is done AND Last commit is on origin."""
        return task.status == "done" and L.on_origin(task.last_commit, task.branch, git=self._git_rc)

    def tick(self, now=None):
        now = now or self.now()
        if not self.tasks_dir.exists():
            return []
        actions = []
        for path in sorted(self.tasks_dir.glob("*.md")):
            task = L.Task(path.stem, path.read_text(encoding="utf-8"))
            if self.is_done(task):
                self.state["reassigned"].pop(task.name, None)
                continue
            if self._try_return(path, task, now):
                actions.append(("return", task.name))
                continue
            if not self._in_flight(task, now):
                continue
            owner_agent = self.registry.resolve(task.owner)
            if not owner_agent:
                continue
            if self._try_reassign(path, task, owner_agent, now):
                actions.append(("reassign", task.name))
                continue
            if self._check_unclear(path, task, owner_agent, now):
                actions.append(("unclear", task.name))
        self.refresh_board(now)
        return actions

    def _in_flight(self, task, now):
        """Only queued work, or work whose lease ended recently, may be handed on. The watcher now starts by
        itself, and old unfinished task files must not all wake up (and spend quota) the first time it runs."""
        if task.f.get("Queue", "").strip().lower() == "auto":
            return True
        end = task.lease_end()
        hours = self.registry.reassign_max_age_hours
        return end is not None and now - end.astimezone() <= dt.timedelta(hours=hours)

    def refresh_board(self, now=None):
        now = now or self.now()
        if not self.tasks_dir.exists():
            return
        tasks = [L.Task(f.stem, f.read_text(encoding="utf-8")) for f in sorted(self.tasks_dir.glob("*.md"))]
        out = self.repo_root / ".local" / "handoff_board.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        block = L.board(tasks, now, verify=self.is_done)
        out.write_bytes((block + "\n").encode("utf-8"))

    def _claim_and_push(self, path, new_owner, conversation, now, force_release_limited=False):
        """handoff.py claim --push semantics: create-exclusive lock + push; refused push rolls back."""
        task = L.Task(path.stem, path.read_text(encoding="utf-8"))
        done = self.is_done(task) if task.status == "done" else None
        if done:
            return False, "already done on origin"
        if not force_release_limited:
            code, why = task.verdict(new_owner, now, done_on_origin=done)
            if code not in ("CLAIM", "CONTINUE"):
                return False, "%s - %s" % (code, why)
        lock = self.repo_root / ".local" / "handoff_locks" / (path.stem + ".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False, "lock held"
        try:
            old = path.read_text(encoding="utf-8")
            updated = L.claim(old, new_owner, now, conversation, self.registry.lease_minutes)
            path.write_bytes(updated.encode("utf-8"))
            self._git_rc("add", str(path))
            self._git_rc("commit", "-m", "claim %s for %s" % (path.stem, new_owner))
            if self._git_rc("push") != 0:
                self._git_rc("reset", "--soft", "HEAD~1")
                path.write_bytes(old.encode("utf-8"))
                return False, "push refused"
            return True, "claimed"
        finally:
            os.close(fd)
            lock.unlink(missing_ok=True)

    def _launch(self, agent_id, task_name, prompt, section="dispatch", **extra):
        log = str(self.repo_root / ".local" / "ai_watch" / ("%s-%s.log" % (agent_id, task_name)))
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        argv = self.registry.format_argv(
            agent_id, section,
            cwd=str(self.repo_root), log=log, prompt=prompt, **extra,
        )
        kwargs = {
            "cwd": str(self.repo_root),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = NO_WINDOW
        return self.popen_fn(argv, **kwargs)

    def _try_reassign(self, path, task, owner_agent, now):
        if self.pinger.is_available(owner_agent, now):
            return False
        candidates = [c for c in self.registry.fallback_candidates(exclude=[owner_agent])
                      if self.pinger.is_available(c, now)]
        if not candidates:
            self.event("WAIT %s: %s unavailable and no fallback AI is free" % (task.name, owner_agent))
            return False
        target = candidates[0]
        new_owner = "%s:ai-watch" % target
        conv = "%s %s" % (self.registry.get(target).get("cli", target), "dispatch")
        ok, why = self._claim_and_push(path, new_owner, conv, now, force_release_limited=True)
        if not ok:
            self.event("BACKOFF %s: claim for %s failed (%s)" % (task.name, target, why))
            return False
        rec = self.state["reassigned"].setdefault(task.name, {
            "original_agent": owner_agent,
            "original_owner": task.owner,
        })
        rec["current_agent"] = target
        rec["moved_at"] = _iso(now)
        rel = "handoff/tasks/%s.md" % task.name
        prompt = self.registry.prompt(
            "reassign", task=task.name, task_file=rel, agent=new_owner, head=task.last_commit or "HEAD"
        )
        self._launch(target, task.name, prompt)
        self.event("REASSIGN %s: %s -> %s" % (task.name, owner_agent, target))
        return True

    def _try_return(self, path, task, now):
        rec = self.state["reassigned"].get(task.name)
        if not rec:
            return False
        orig = rec["original_agent"]
        if not self.pinger.is_available(orig, now):
            return False
        if task.live(now):
            return False  # Rule 3: never return while a live lease exists
        new_owner = rec.get("original_owner") or ("%s:ai-watch" % orig)
        conv = "%s %s" % (self.registry.get(orig).get("cli", orig), "dispatch")
        ok, why = self._claim_and_push(path, new_owner, conv, now, force_release_limited=False)
        if not ok:
            self.event("BACKOFF RETURN %s -> %s (%s)" % (task.name, orig, why))
            return False
        self.state["reassigned"].pop(task.name, None)
        rel = "handoff/tasks/%s.md" % task.name
        prompt = self.registry.prompt(
            "return", task=task.name, task_file=rel, agent=new_owner, head=task.last_commit or "HEAD"
        )
        self._launch(orig, task.name, prompt)
        self.event("RETURN %s: back to %s" % (task.name, orig))
        return True

    def _check_unclear(self, path, task, owner_agent, now):
        if not self.pinger.is_available(owner_agent, now):
            return False
        updated = L.parse_stamp(task.f.get("Updated", ""))
        if not updated or (now - updated) < dt.timedelta(minutes=self.registry.unclear_heartbeat_minutes):
            return False
        asked = _t(self.state["status_asked"].get(task.name))
        if asked and (now - asked) < dt.timedelta(minutes=self.registry.unclear_cooldown_minutes):
            return False
        cid = _conv_id(task.f.get("Conversation", ""))
        if not cid or not self.session_alive_fn(cid):
            return False
        prompt = self.registry.prompt("status_check", task=task.name)
        argv = self.registry.format_argv(owner_agent, "ask_same", conversation=cid, prompt=prompt)
        kwargs = {
            "cwd": str(self.repo_root),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
        }
        if os.name == "nt":
            kwargs["creationflags"] = NO_WINDOW
        try:
            proc = self.popen_fn(argv, **kwargs)
            out, err = proc.communicate(timeout=self.registry.ping_timeout)
            answer = _text(out).strip() or _text(err).strip() or ("exit %s" % proc.returncode)
        except Exception as e:
            answer = "status query failed: %s" % e
        self.state["status_asked"][task.name] = _iso(now)
        text = path.read_text(encoding="utf-8")
        path.write_bytes(_append_status_note(text, L.stamp(now), owner_agent, answer).encode("utf-8"))
        self.event("UNCLEAR %s: asked %s (%s)" % (task.name, owner_agent, cid))
        return True

    def fresh_resume_board(self, now=None):
        """After a reset, start a fresh lean session for every unfinished/lost task."""
        if not self.registry.fresh_resume or not self.tasks_dir.exists():
            return []
        now = now or self.now()
        actions = []
        for path in sorted(self.tasks_dir.glob("*.md")):
            task = L.Task(path.stem, path.read_text(encoding="utf-8"))
            if self.is_done(task) or task.live(now):
                continue
            owner_agent = self.registry.resolve(task.owner)
            if owner_agent and self.pinger.is_available(owner_agent, now):
                target = owner_agent
            else:
                cands = [c for c in self.registry.fallback_candidates(exclude=[owner_agent] if owner_agent else ())
                         if self.pinger.is_available(c, now)]
                if not cands:
                    continue
                target = cands[0]
            board_line = L.board([task], now, verify=self.is_done).splitlines()[-1]
            rel = "handoff/tasks/%s.md" % task.name
            prompt = self.registry.prompt(
                "fresh_resume", task=task.name, task_file=rel,
                board_line=board_line, agent=target, head=task.last_commit or "HEAD",
            )
            spec = self.registry.get(target) or {}
            section = "fresh_dispatch" if "fresh_dispatch" in spec else "dispatch"
            self._launch(target, task.name, prompt, section=section)
            actions.append(("fresh_resume", task.name, target))
            self.event("FRESH_RESUME %s -> %s" % (task.name, target))
        return actions

    # ---- auto-dispatch: no human in the loop (user 2026-12-02) -------------------
    # Codex sat idle after its 21:46 reset until the user asked (cmsg ...Y4tVYKz).
    # Every tick: each AI that is available and under its max_parallel cap gets the
    # next unclaimed task (board order), on the tier its task file names. The claim
    # (lease + push) comes first, so a task is never started twice.

    def task_tier(self, task):
        tier = (task.f.get("Tier") or "").strip().lower()
        return tier if tier in self.registry.tiers else self.registry.default_tier

    def _is_ready(self, agent_id, now, quotas=None):
        if not self.pinger.is_available(agent_id, now):
            return False
        if self.failover.is_paused(agent_id, now):
            return False
        if quotas is not None:
            q = quotas.get(agent_id)
            if q and q.is_low(self.registry.min_left_percent, now):
                return False
        return True

    def _read_log_tail(self, log_path):
        if not log_path:
            return ""
        try:
            return Path(log_path).read_text(encoding="utf-8", errors="replace")[-8000:]
        except OSError:
            return ""

    def _requeue_task(self, path, agent_id, reason, now):
        if not path.is_file():
            return
        text = path.read_text(encoding="utf-8")
        task = L.Task(path.stem, text)
        if self.registry.resolve(task.owner) == agent_id:
            text = L.release(text, now, done=False)
        text = L.set_field(L.set_field(text, "Queue", "auto"), "Queue-reason", reason)
        path.write_bytes(text.encode("utf-8"))

    def _dispatch_task(self, path, task, target, tier, now, jobs, counts):
        ok, why = self._claim_and_push(path, target, "auto-%s" % now.strftime("%Y%m%d%H%M"), now)
        if not ok:
            self.event("AUTO_SKIP %s -> %s: %s" % (task.name, target, why))
            return None
        prompt = self.registry.prompt(
            "fresh_resume", task=task.name, task_file="handoff/tasks/%s.md" % task.name,
            board_line=L.board([task], now, verify=self.is_done).splitlines()[-1],
            agent=target, head=task.last_commit or "HEAD",
        )
        spec = self.registry.get(target) or {}
        section = "tier_dispatch" if "tier_dispatch" in spec else "dispatch"
        log = str(self.repo_root / ".local" / "ai_watch" / ("%s-%s.log" % (target, task.name)))
        proc = self._launch(target, task.name, prompt, section=section, tier=tier,
                            tier_model=self.registry.tier_model(target, tier))
        self._procs[task.name] = proc
        jobs[task.name] = {"agent": target, "tier": tier, "at": _iso(now),
                           "pid": getattr(proc, "pid", None), "log": log}
        counts[target] = counts.get(target, 0) + 1
        return proc

    def running_jobs(self):
        """{agent: count} of auto-dispatched jobs whose process is still alive."""
        jobs = self.state.setdefault("auto_jobs", {})
        counts = {}
        for name, job in list(jobs.items()):
            proc = self._procs.get(name)
            alive = (proc.poll() is None) if (proc is not None and hasattr(proc, "poll")) else self.pid_alive_fn(job.get("pid"))
            if alive:
                counts[job["agent"]] = counts.get(job["agent"], 0) + 1
        return counts

    def check_auto_jobs(self, now=None, quotas=None):
        """Inspect finished auto jobs: retry transient errors, failover on limit, pause after N failures."""
        now = now or self.now()
        jobs = self.state.setdefault("auto_jobs", {})
        counts = self.running_jobs()
        actions = []
        for name, job in list(jobs.items()):
            proc = self._procs.get(name)
            rc = None
            if proc is not None and hasattr(proc, "poll"):
                rc = proc.poll()
                alive = rc is None
            else:
                alive = self.pid_alive_fn(job.get("pid"))
            if alive:
                continue
            jobs.pop(name, None)
            self._procs.pop(name, None)
            agent = job.get("agent", "")
            tier = job.get("tier") or self.registry.default_tier
            log_text = self._read_log_tail(job.get("log"))
            if rc is None:
                rc = job.get("rc")
            res = self.failover.record_outcome(
                agent, name, rc, log_text, now, tier=tier,
                is_available_fn=lambda a, t: self._is_ready(a, t, quotas) and counts.get(a, 0) < self.registry.max_parallel(a),
            )
            if res["action"] == "done":
                self.event("AUTO_DONE %s (%s)" % (name, agent))
                continue
            path = self.tasks_dir / (name + ".md")
            self._requeue_task(path, agent, res.get("reason") or res["kind"], now)
            nxt = res.get("next_agent")
            if res["action"] in ("retry", "failover") and nxt and path.is_file():
                task = L.Task(name, path.read_text(encoding="utf-8"))
                if not self.is_done(task) and self._dispatch_task(path, task, nxt, tier, now, jobs, counts):
                    tag = "AUTO_RETRY" if res["action"] == "retry" else "AUTO_FAILOVER"
                    self.event("%s %s: %s -> %s (%s)" % (tag, name, agent, nxt, res.get("reason", "")))
                    actions.append((res["action"], name, nxt, tier))
                    continue
            self.event("AUTO_REQUEUE %s: %s (%s)" % (name, agent, res.get("reason", res["kind"])))
            actions.append(("requeue", name, agent, tier))
        return actions

    def auto_dispatch(self, now=None):
        if not self.registry.auto_dispatch or not self.tasks_dir.exists():
            return []
        now = now or self.now()
        quotas = self.quota_reader.read_all(now) if self.quota_reader else None
        actions = self.check_auto_jobs(now, quotas=quotas)
        counts = self.running_jobs()
        jobs = self.state["auto_jobs"]
        for path in sorted(self.tasks_dir.glob("*.md")):
            task = L.Task(path.stem, path.read_text(encoding="utf-8"))
            if task.f.get("Queue", "").strip().lower() != "auto":
                continue                     # only queued tasks start without a person (handoff.py queue)
            if task.name in jobs or task.live(now) or self.is_done(task):
                continue
            tier = self.task_tier(task)
            owner = self.registry.resolve(task.owner)
            order = ([owner] if owner else []) + self.registry.prefer_order(tier, exclude=[owner] if owner else ())
            free = [a for a in order if self._is_ready(a, now, quotas)
                    and counts.get(a, 0) < self.registry.max_parallel(a)]
            if not free:
                continue
            target = free[0]
            if self._dispatch_task(path, task, target, tier, now, jobs, counts):
                actions.append(("auto_dispatch", task.name, target, tier))
                self.event("AUTO_DISPATCH %s -> %s (%s)" % (task.name, target, tier))
        return actions
