"""The decision loop: limit notice -> resume later, or hand the work to another AI.

    short limit, AI resumes itself (Claude)  -> note only
    short limit, AI does not (Codex, Gemini) -> resume job at reset + resume_delay_seconds
    weekly / reset further than handoff_if_reset_over_hours
                                             -> handoff job to the first free AI in
                                                handoff_order; it gets more rounds
                                                until its task files say done

State (offsets, jobs, which AI is limited until when) is one JSON file under
_out/ai_watch, so the watcher can stop and start without losing a scheduled job.
"""
import datetime as dt
import json
import os
import re
import uuid
from pathlib import Path

from . import brief
from .agents import AgentRegistry
from .jobs import Launcher, session_running
from .lease_dispatch import LeaseDispatcher
from .pinger import AgentPinger
from .reset_time import ResetClock
from .sources import KINDS

UTC = dt.timezone.utc


def _iso(t):
    return t.astimezone(UTC).isoformat() if t else None


def _t(s):
    return dt.datetime.fromisoformat(s) if s else None


class Matcher:
    def __init__(self, providers):
        self.limit = {n: [re.compile(p) for p in p_cfg.get("limit_patterns", [])]
                      for n, p_cfg in providers.items()}
        self.long = {n: [re.compile(p) for p in p_cfg.get("long_patterns", [])]
                     for n, p_cfg in providers.items()}

    def is_limit(self, provider, text):
        return any(p.search(text) for p in self.limit.get(provider, []))

    def is_long(self, provider, text):
        return any(p.search(text) for p in self.long.get(provider, []))


class Watcher:
    def __init__(self, cfg, out_dir, repo_root, now=None, home=None,
                 agents_cfg=None, pinger=None, dispatcher=None):
        self.cfg = cfg
        self.out = Path(out_dir)
        self.repo_root = str(repo_root)
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.home = home or os.path.expanduser("~")
        self.providers = {k: v for k, v in cfg["providers"].items() if not k.startswith("_")}
        self.matcher = Matcher(self.providers)
        self.clock = ResetClock(cfg)
        self.launcher = Launcher(self.out / "logs")
        self._lock_owner = uuid.uuid4().hex
        self.state_path = self.out / "state.json"
        self.state = self._load()
        self.sources = [KINDS[s["kind"]](name, s, self.matcher, self._expand)
                        for name, p in self.providers.items() for s in p.get("sources", [])]
        self.registry = AgentRegistry(agents_cfg) if agents_cfg else None
        self.pinger = pinger or (
            AgentPinger(self.registry, self.clock, self.repo_root, self.state, now=self.now, event_fn=self.event)
            if self.registry else None
        )
        self.dispatcher = dispatcher or (
            LeaseDispatcher(self.registry, self.pinger, self.repo_root, self.state, now=self.now, event_fn=self.event)
            if self.registry and self.pinger else None
        )

    # ---- state ---------------------------------------------------------------
    def _load(self):
        try:
            st = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        for k, v in (("offsets", {}), ("meta", {}), ("seen", {}), ("jobs", []), ("limited", {}),
                     ("goals", {}), ("events", []), ("availability", {}), ("reassigned", {}),
                     ("status_asked", {}), ("pending_handoffs", {})):
            st.setdefault(k, v)
        return st

    def save(self):
        self.out.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            json.dump(self.state, f, indent=1)
        os.replace(tmp, self.state_path)

    def event(self, text):
        line = "%s %s" % (self.now().astimezone().strftime("%Y-%m-%d %H:%M:%S"), text)
        self.state["events"] = (self.state["events"] + [line])[-200:]
        with open(self.out / "events.log", "a", encoding="utf-8", newline="") as f:
            f.write(line + "\n")

    def _expand(self, s):
        s = s.replace("{out}", str(self.out)).replace("{repo}", self.repo_root)
        if s.startswith("~"):
            s = self.home + s[1:]
        return s

    # ---- one pass --------------------------------------------------------------
    def tick(self):
        self.out.mkdir(parents=True, exist_ok=True)
        now = self.now()
        oldest = now - dt.timedelta(hours=self.cfg["ignore_hits_older_than_hours"])
        for src in self.sources:
            for hit in src.scan(self.state["offsets"], self.state["meta"], oldest):
                if hit.key in self.state["seen"] or hit.written_at < oldest:
                    continue
                self.state["seen"][hit.key] = _iso(now)
                self.on_hit(hit, now)
        self._check_running(now)
        self._fire_due(now)
        if self.pinger:
            self.pinger.tick(now)
        if self.dispatcher:
            self._dispatch_pending(now)
        self.save()

    # ---- decide ---------------------------------------------------------------
    def on_hit(self, hit, now):
        p = self.providers[hit.provider]
        reset = self.clock.parse(hit.text, hit.written_at)
        far = dt.timedelta(hours=self.cfg["handoff_if_reset_over_hours"])
        long = self.matcher.is_long(hit.provider, hit.text) or bool(reset and reset - hit.written_at > far)
        goal = self._goal_of(hit)
        self.event("LIMIT %s %s reset=%s long=%s session=%s :: %s" % (
            hit.provider, "(handed-off work)" if goal else "", _iso(reset), long, hit.session,
            hit.text[:160]))
        if reset and reset <= now:
            self.event("  limit already over, nothing to do")
            return
        until = reset or now + dt.timedelta(minutes=self.cfg["unknown_reset_retry_minutes"])
        previous = _t(self.state["limited"].get(hit.provider))
        if previous is None or previous < until:
            self.state["limited"][hit.provider] = _iso(until)
        if long:
            # Bind the event to exactly one conversation and checked-out task.
            match = brief.session_task(self.repo_root, hit.session, hit.provider, hit.source)
            guard = brief.capture_source_guard(hit.source, hit.size_after)
            if not match or not guard:
                self.event("  no unique task or unchanged transcript; not handing off")
                return
            from handoff_lease import Task
            try:
                task = Task(Path(match[1]).stem, Path(match[1]).read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                self.event("  task cannot be read; not handing off")
                return
            key = os.path.normcase(match[1])
            pending = self.state.setdefault("pending_handoffs", {})
            pending[key] = {"repo": match[0], "task_file": match[1], "session": hit.session,
                            "provider": hit.provider, "guard": guard, "owner": task.owner,
                            "conversation": task.f.get("Conversation", ""), "branch": task.branch,
                            "status": "pending", "dispatcher_state": {}}
            self.event("  handoff bound to %s; waiting for lease and verified status" % task.name)
            if reset and not p.get("auto_resume") and p.get("resume"):
                self._queue_resume(hit, now, reset, match, guard, goal, handoff_key=key)
            return
        if p.get("auto_resume"):
            self.event("  %s resumes by itself" % hit.provider)
            return
        match = brief.session_task(self.repo_root, hit.session, hit.provider, hit.source)
        if not match:
            self.event("  no unique task for this conversation; not scheduling a resume")
            return
        guard = brief.capture_source_guard(hit.source, hit.size_after)
        if not guard:
            self.event("  transcript changed or is unavailable; not scheduling a resume")
            return
        self._queue_resume(hit, now, reset, match, guard, goal)

    def _queue_resume(self, hit, now, reset, match, guard, goal, handoff_key=None):
        due = (reset + dt.timedelta(seconds=self.cfg["resume_delay_seconds"])) if reset else \
            now + dt.timedelta(minutes=self.cfg["unknown_reset_retry_minutes"])
        prompt = self.cfg["prompts"]["resume"]
        job = self._job("resume", hit.provider, self.providers[hit.provider]["resume"],
                        match[0], hit.session, prompt, due)
        job["task_file"] = match[1]
        job["guard"] = guard
        if handoff_key:
            job["handoff_key"] = handoff_key
        job["goal"] = goal and goal["id"]
        self.state["jobs"].append(job)
        self.event("  RESUME %s scheduled %s" % (job["id"], job["due_local"]))

    def _scoped_dispatcher(self, root, state, guard):
        launch = self.dispatcher.launch_reserved_fn
        def guarded_launch(*args):
            if not brief.source_unchanged(guard):
                raise RuntimeError("original transcript changed during claim")
            return launch(*args)
        return LeaseDispatcher(self.registry, self.pinger, root, state, now=self.now, event_fn=self.event,
                               reserve_conversation_fn=self.dispatcher.reserve_conversation_fn,
                               launch_reserved_fn=guarded_launch if launch else None,
                               status_probe_fn=self.dispatcher.status_probe_fn,
                               branch_verified_fn=self.dispatcher.branch_verified_fn)

    def _dispatch_pending(self, now):
        from handoff_lease import Task
        if (not self.registry or not self.pinger or not self.dispatcher
                or not self.dispatcher.handoff_tracker_fn):
            # Until a verified lifecycle tracker exists, this route cannot
            # safely hold the activity lock across a worker's entire run.
            if self.state.get("pending_handoffs") and not self.state.get("handoff_tracker_warning"):
                self.event("WAIT handoff: verified worker lifecycle tracker is unavailable")
                self.state["handoff_tracker_warning"] = True
            return
        self.state.pop("handoff_tracker_warning", None)
        for item in self.state.get("pending_handoffs", {}).values():
            if item.get("status") != "pending":
                continue
            if not brief.source_unchanged(item.get("guard")):
                item["status"] = "skipped"
                self.event("SKIP handoff: original transcript changed or vanished")
                continue
            path = Path(item["task_file"])
            try:
                task = Task(path.stem, path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                item["status"] = "skipped"
                continue
            if task.status != "doing" or task.branch != item["branch"]:
                item["status"] = "skipped"
                continue
            scope = item.setdefault("dispatcher_state", {})
            dispatcher = self._scoped_dispatcher(item["repo"], scope, item["guard"])
            rec = scope.get("reassigned", {}).get(task.name)
            if rec:
                if task.owner != rec.get("current_agent", "") + ":ai-watch":
                    item["status"] = "skipped"
                    continue
                try:
                    returned = self.dispatcher.handoff_tracker_fn(item, lambda: dispatcher._try_return(path, task, now))
                except Exception as e:
                    self.event("WAIT %s: handoff lifecycle tracking failed (%s)" % (task.name, e))
                    continue
                if returned:
                    item["status"] = "returned"
            else:
                match = brief.session_task(self.repo_root, item["session"], item["provider"], item["guard"]["path"])
                if (not match or os.path.normcase(match[1]) != os.path.normcase(str(path))
                        or task.owner != item["owner"] or task.f.get("Conversation", "") != item["conversation"]):
                    item["status"] = "skipped"
                    continue
                owner_agent = self.registry.resolve(task.owner)
                if owner_agent:
                    try:
                        self.dispatcher.handoff_tracker_fn(item, lambda: dispatcher._try_reassign(path, task, owner_agent, now))
                    except Exception as e:
                        self.event("WAIT %s: handoff lifecycle tracking failed (%s)" % (task.name, e))

    def _goal_of(self, hit):
        """The handed-off work a limited worker was doing, so it carries over."""
        for j in reversed(self.state["jobs"]):
            if j["provider"] == hit.provider and j.get("goal") and \
                    hit.session in (j.get("session"), j.get("log")):
                return self.state["goals"][j["goal"]]
        return None

    def _free(self, name, now):
        until = _t(self.state["limited"].get(name))
        return name in self.providers and (until is None or until <= now)

    def _handoff(self, hit, reset, goal, now):
        if goal is None:
            repo = brief.repo_of(hit.cwd, self.repo_root)
            for g in self.state["goals"].values():  # one goal per repo while it is open
                if g["repo"] == repo and not g.get("finished"):
                    self.event("  repo already handed off (goal %s)" % g["id"])
                    return True
            tasks = brief.find_tasks(repo, self.cfg["handoff_task_glob"], hit.source,
                                     hit.provider, self.cfg["task_scope_hours"])
            goal = {"id": uuid.uuid4().hex[:6], "repo": repo, "tasks": tasks, "from": hit.provider,
                    "rounds": 0, "last_text": brief.last_words(hit.source), "reset": _iso(reset)}
            self.state["goals"][goal["id"]] = goal
        tried = {hit.provider, goal["from"]}
        worker = next((w for w in self.cfg["handoff_order"]
                       if w not in tried and self._free(w, now)), None)
        if worker is None:
            return False
        names = ", ".join(os.path.relpath(t, goal["repo"]) for t in goal["tasks"]) or \
            "(none named: pick the open ones in handoff/tasks/ that %s owns)" % goal["from"]
        prompt = self.cfg["prompts"]["handoff"].format(
            from_provider=hit.provider, reason="weekly" if self.matcher.is_long(hit.provider, hit.text)
            else "long wait", reset=self._local(reset), repo=goal["repo"], tasks=names,
            agent=self.cfg["handoff_agent_id"].format(provider=worker), last_text=goal["last_text"])
        if self.providers[worker].get("scope") == "small":
            # regular Gemini models only do small safe steps (user 2026-11-27); Argon, Codex and Claude do the hard work
            prompt = prompt + chr(10) * 2 + self.cfg["prompts"]["scope_small"]
        goal["worker"] = worker
        job = self._job("handoff", worker, self.providers[worker]["start"], goal["repo"], "", prompt, now)
        job["goal"] = goal["id"]
        self.state["jobs"].append(job)
        self.event("  HANDOFF %s -> %s job %s tasks: %s" % (hit.provider, worker, job["id"], names))
        return True

    def _local(self, t):
        return t.astimezone().strftime("%Y-%m-%d %H:%M") if t else "unknown"

    def _job(self, kind, provider, cmd, cwd, session, prompt, due):
        fill = {"cwd": cwd or self.repo_root, "session": session, "prompt": prompt}
        fmt = lambda s: re.sub(r"\{(cwd|session|prompt)\}", lambda m: fill[m.group(1)], s)
        return {"id": "%s-%s" % (self.now().astimezone().strftime("%m%d%H%M"), uuid.uuid4().hex[:4]),
                "kind": kind, "provider": provider, "status": "pending",
                "due": _iso(due), "due_local": self._local(due), "session": session,
                "cwd": fmt(cmd.get("cwd", "{cwd}")), "argv": [fmt(a) for a in cmd["argv"]],
                "stdin": fmt(cmd["stdin"]) if cmd.get("stdin") else None}

    # ---- act ----------------------------------------------------------------
    def _claim_resume(self, root, path, task, now):
        if not self.registry or not self.pinger:
            return False, "lease dispatcher unavailable"
        dispatcher = LeaseDispatcher(self.registry, self.pinger, root, self.state,
                                     now=self.now, event_fn=self.event)
        conversation = task.f.get("Conversation", "")
        return dispatcher._claim_and_push(Path(path), task.owner, conversation, now,
                                          expected_owner=task.owner, expected_conversation=conversation,
                                          expected_branch=task.branch)

    def _fire_due(self, now):
        for job in self.state["jobs"]:
            if job["status"] != "pending" or _t(job["due"]) > now:
                continue
            task_file = job.get("task_file")
            if job["kind"] != "resume" or not task_file:
                job["status"] = "skipped"
                self.event("SKIP %s: old job has no verified task binding" % job["id"])
                continue
            g = job.get("guard")
            if job.get("handoff_key"):
                handoff = self.state.get("pending_handoffs", {}).get(job["handoff_key"])
                if (not handoff or handoff.get("guard") != g or handoff.get("status") != "pending"
                        or handoff.get("dispatcher_state", {}).get("reassigned")):
                    job["status"] = "skipped"
                    self.event("SKIP %s: original resume is superseded by handoff" % job["id"])
                    continue
            if not brief.source_unchanged(g):
                job["status"] = "skipped"
                self.event("SKIP %s: transcript changed or cannot be verified" % job["id"])
                continue
            current_limit = _t(self.state.get("limited", {}).get(job.get("provider", "")))
            if current_limit and current_limit > now:
                job["due"] = _iso(current_limit + dt.timedelta(seconds=self.cfg["resume_delay_seconds"]))
                job["due_local"] = self._local(_t(job["due"]))
                self.event("WAIT %s: provider has a later reset" % job["id"])
                continue
            match = brief.session_task(self.repo_root, job.get("session", ""), job.get("provider", ""),
                                       (g or {}).get("path", ""))
            if not match or os.path.normcase(match[1]) != os.path.normcase(task_file):
                job["status"] = "skipped"
                self.event("SKIP %s: conversation or task no longer matches" % job["id"])
                continue
            from handoff_lease import Task, vendor
            try:
                task = Task(Path(task_file).stem, Path(task_file).read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                job["status"] = "skipped"
                self.event("SKIP %s: task cannot be read" % job["id"])
                continue
            if (task.status != "doing" or not task.owner
                    or vendor(task.owner) != vendor(job.get("provider", ""))
                    or job.get("session", "") not in task.f.get("Conversation", "").split()):
                job["status"] = "skipped"
                self.event("SKIP %s: task identity or status changed" % job["id"])
                continue
            if task.live(now):
                self.event("WAIT %s: task has a live lease" % job["id"])
                continue
            if not brief.resumable_cli_source(job.get("provider", ""), (g or {}).get("path", "")):
                self.event("WAIT %s: session activity cannot be verified" % job["id"])
                continue
            if not brief.remote_head_matches(match[0], task.branch):
                self.event("WAIT %s: branch is dirty, stale, or its remote is unavailable" % job["id"])
                continue
            if job["kind"] == "resume" and session_running(job["session"]):
                job["status"] = "skipped"
                self.event("SKIP %s: session %s is already running" % (job["id"], job["session"]))
                continue
            other = self._editing_other(job)
            if other:                                  # ONE AI edits at a time: wait, the job stays pending
                if job.get("waiting_for") != other:
                    job["waiting_for"] = other
                    self.event("WAIT %s: %s is editing; one AI at a time" % (job["id"], other))
                continue
            if not self._acquire_activity(job):
                self.event("WAIT %s: activity lock is unavailable" % job["id"])
                continue
            try:
                claimed, why = self._claim_resume(match[0], task_file, task, now)
            except Exception as e:
                claimed, why = False, "lease publication failed: %s" % e
            if not claimed:
                self._lock_sync()
                self.event("WAIT %s: could not publish a lease (%s)" % (job["id"], why))
                continue
            if not brief.source_unchanged(g) or session_running(job["session"]):
                job["status"] = "skipped"
                self._lock_sync()
                self.event("SKIP %s: conversation resumed during claim; lease needs reconciliation" % job["id"])
                continue
            job["status"] = "launching"
            try:
                self.save()
            except OSError as e:
                job["status"] = "pending"
                self._lock_sync()
                self.event("WAIT %s: launch intent could not be saved (%s)" % (job["id"], e))
                continue
            try:
                self.launcher.start(job)
            except FileNotFoundError as e:
                job["status"] = "failed"
                job["error"] = str(e)
                self._lock_sync()
                self.event("FAIL %s: %s" % (job["id"], e))
                continue
            except Exception as e:
                # The launcher may have spawned a worker before throwing.
                job["error"] = str(e)
                self.event("WAIT %s: launch outcome is unknown; reconcile before retrying" % job["id"])
                continue
            job["status"] = "running"
            job["started"] = _iso(now)
            self.save()
            self._lock_sync()
            if job.get("goal"):
                g = self.state["goals"][job["goal"]]
                g["snap"] = brief.snapshot(g["repo"], g["tasks"])
            self.event("START %s %s %s pid=%s log=%s" % (job["kind"], job["id"], job["provider"],
                                                        job["pid"], job["log"]))

    def _check_running(self, now):
        for job in list(self.state["jobs"]):
            if job["status"] != "running":
                continue
            pat = self.providers[job["provider"]].get("session_from_log")
            if pat and not job.get("session") and os.path.exists(job.get("log", "")):
                m = re.search(pat, open(job["log"], encoding="utf-8", errors="replace").read(20000))
                if m:
                    job["session"] = m.group(1)
            alive, rc = self.launcher.running(job)
            if alive:
                continue
            # After restart a vanished PID has no known exit code; it is not
            # evidence of success and must not trigger another handoff round.
            job["status"] = "unknown" if rc is None else ("done" if rc == 0 else "failed")
            job["rc"] = rc
            job["ended"] = _iso(now)
            self.event("END %s status=%s rc=%s" % (job["id"], job["status"], rc))
            if job["status"] == "done" and job.get("goal"):
                self._next_round(job, now)
        self._lock_sync()

    def _editing_other(self, job):
        """An unknown or foreign lock blocks work; never infer release."""
        for j in self.state["jobs"]:
            if j is not job and j["status"] in ("running", "launching"):
                return j["provider"]
        rel = self.cfg.get("active_lock")
        path = Path(self.repo_root) / rel if rel else None
        if path and path.exists():
            try:
                lock = json.loads(path.read_text(encoding="utf-8"))
                if lock.get("watcher_instance") != self._lock_owner:
                    return lock.get("tool") or "another owner"
            except (OSError, ValueError, AttributeError):
                return "unknown owner"
        return None

    def _acquire_activity(self, job):
        rel = self.cfg.get("active_lock")
        if not rel:
            return False
        path = Path(self.repo_root) / rel
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"tool": job["provider"], "since": _iso(self.now()),
                           "watcher_instance": self._lock_owner}, f)
            return True
        except OSError:
            return False

    def _lock_sync(self):
        """Only create or remove this watcher's own diagnostic lock."""
        rel = self.cfg.get("active_lock")
        if not rel:
            return
        path = Path(self.repo_root) / rel
        running = [j["provider"] for j in self.state["jobs"] if j["status"] in ("running", "launching")]
        try:
            if running:
                path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    return
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump({"tool": running[0], "since": _iso(self.now()),
                               "watcher_instance": self._lock_owner}, f)
            elif path.exists():
                lock = json.loads(path.read_text(encoding="utf-8"))
                if lock.get("watcher_instance") == self._lock_owner:
                    path.unlink()
        except (OSError, ValueError, AttributeError):
            pass

    def _next_round(self, job, now):
        g = self.state["goals"][job["goal"]]
        if g.get("finished"):
            return
        if self.cfg.get("handback_on_reset") and self._free(g["from"], now) and self.providers.get(g["from"], {}).get("auto_resume"):
            g["finished"] = "handed back"          # the AI that stopped is free again: no new round, the task files carry the hand-over
            self.event("HANDBACK %s: %s is free again; no new round" % (g["repo"], g["from"]))
            return
        limited = _t(self.state["limited"].get(job["provider"]))
        if limited and limited > now and any(
                j["status"] in ("pending", "running") and j.get("goal") == g["id"]
                for j in self.state["jobs"]):
            return  # its limit already scheduled a resume / next handoff
        if limited and limited > _t(job["started"]):
            return
        left = brief.open_tasks(g["tasks"]) if g["tasks"] else ["?"]
        if not left:
            g["finished"] = "done"
            self.event("GOAL DONE %s: every task file says done" % g["repo"])
            return
        if brief.snapshot(g["repo"], g["tasks"]) == g.get("snap"):
            g["finished"] = "stalled"
            self.event("GOAL STALLED %s: the last round changed nothing; stopping" % g["repo"])
            return
        if g["rounds"] >= self.cfg["handoff_max_rounds"]:
            g["finished"] = "max rounds"
            self.event("GOAL STOP %s: %d rounds" % (g["repo"], g["rounds"]))
            return
        g["rounds"] += 1
        names = ", ".join(os.path.relpath(t, g["repo"]) for t in g["tasks"]) or "the same tasks"
        prompt = self.cfg["prompts"]["handoff_round"].format(tasks=names)
        p = self.providers[job["provider"]]
        cmd = p["resume"] if job.get("session") or "{session}" not in " ".join(p["resume"]["argv"]) \
            else p["start"]
        nxt = self._job("round", job["provider"], cmd, g["repo"], job.get("session", ""), prompt, now)
        nxt["goal"] = g["id"]
        self.state["jobs"].append(nxt)
        self.event("ROUND %d for %s -> job %s" % (g["rounds"], g["repo"], nxt["id"]))
