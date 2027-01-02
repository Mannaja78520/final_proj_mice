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
from .calibration import QuotaCalibrator
from .failover import FailoverPolicy
from .completion import Processes
from .jobs import Launcher, pid_alive, session_running
from .lease_dispatch import LeaseDispatcher
from .pinger import AgentPinger, NOT_FOUND, mark_limit
from .quota import QuotaReader
from .reset_time import ResetClock
from .sources import KINDS
from .worktrees import dispatch_lock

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
                 agents_cfg=None, pinger=None, dispatcher=None, quota_reader=None,
                 calibrator=None):
        self.cfg = cfg
        self.out = Path(out_dir)
        self.repo_root = str(repo_root)
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.home = home or os.path.expanduser("~")
        self.providers = {k: v for k, v in cfg["providers"].items() if not k.startswith("_")}
        self.matcher = Matcher(self.providers)
        self.clock = ResetClock(cfg)
        self.launcher = Launcher(self.out / "logs")
        self.processes = Processes(pid_alive)
        self.state_path = self.out / "state.json"
        self.state = self._load()
        self.sources = [KINDS[s["kind"]](name, s, self.matcher, self._expand)
                        for name, p in self.providers.items() for s in p.get("sources", [])]
        self.registry = AgentRegistry(agents_cfg, control_dir=self.out / "provider_disabled",
                                      picks=Path(__file__).resolve().parents[2]) if agents_cfg else None
        self.quota_reader = quota_reader or (
            QuotaReader(self.registry, home=self.home, now=self.now, watch_state=self.state) if self.registry else None
        )
        self.failover = FailoverPolicy(self.registry, self.state, clock=self.clock) if self.registry else None
        self.pinger = pinger or (
            AgentPinger(self.registry, self.clock, self.repo_root, self.state, now=self.now, event_fn=self.event,
                        quota_fn=getattr(self.quota_reader, "read_live", self.quota_reader.read) if self.quota_reader else None)
            if self.registry else None
        )
        self.dispatcher = dispatcher or (
            LeaseDispatcher(self.registry, self.pinger, self.repo_root, self.state, now=self.now,
                            event_fn=self.event, quota_reader=self.quota_reader, failover=self.failover)
            if self.registry and self.pinger else None
        )
        self.calibrator = calibrator or QuotaCalibrator(self.repo_root, home=self.home, now=self.now)

    # ---- state ---------------------------------------------------------------
    def _load(self):
        try:
            st = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        for k, v in (("offsets", {}), ("meta", {}), ("seen", {}), ("jobs", []), ("limited", {}),
                     ("goals", {}), ("events", []), ("availability", {}), ("reassigned", {}),
                     ("status_asked", {}), ("failover", {})):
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
        with open(self.out / "events.log", "a", encoding="utf-8", newline="") as f:
            f.write(line + "\n")
        self.state["events"] = (self.state["events"] + [line])[-200:]

    def _expand(self, s):
        from .quota import expand_home
        return expand_home(s.replace("{out}", str(self.out)).replace("{repo}", self.repo_root), self.home)

    def has_active_work(self, now=None):
        """True when there is a live lease, a queued task, or a pending/running job on any branch/worktree."""
        now = now or self.now()
        if any(j["status"] in ("pending", "running") for j in self.state.get("jobs", [])):
            return True
        if self.cfg.get("local_jobs", {}).get("enabled"):
            import local_ai
            if local_ai.waiting(Path(self.repo_root) / ".local" / "local_ai"):
                return True          # a job for the model on this PC waits for an hour without anybody at the PC
        if self.dispatcher:
            inbox = self.dispatcher.completion.inbox()
            if self.state.get("auto_jobs") or any(inbox.glob("*.json")) or any((inbox / "requests").glob("*.json")):
                return True          # a job stays ours until its task is done, even while every AI is limited
        if self.dispatcher and self.dispatcher.late.outstanding():
            return True              # stopping now would leave that AI running without its time limit
        if self.dispatcher:
            entries = self.dispatcher.discover_tasks(now)
            if self.dispatcher._unsure_reason:
                return True  # an unavailable board cannot prove no authorized work
        else:
            entries = self._discover_local_tasks(now)
        limits = self.state.get("limited", {})
        recovered = self.state.get("last_quota_recovery", {})
        availability = self.state.get("availability", {})
        for _, task, copy in entries:
            if self.dispatcher and self.dispatcher.is_done(task, copy):
                continue
            if self.dispatcher and not copy.get("unsure") and self.dispatcher.needs_person_notice(task):
                return True
            if task.waiting or task.f.get("Queue") == "paused":
                continue
            if task.status == "done" and (not self.dispatcher or "One-shot" in task.f):
                continue
            if self.dispatcher and (self.dispatcher.closed_by_person(task.branch) or
                                    (self.dispatcher.waits_for_person(task.branch) and not task.live(now))):
                continue          # a healthy or closed draft-report PR: a person's turn, not ours
            if task.live(now) or task.f.get("Queue", "").strip().lower() == "auto":
                return True
            if self.dispatcher and task.owner and not copy.get("unsure") and task.f.get("Queue") != "paused":
                registry = self.dispatcher.registry
                owner = registry.resolve(task.owner)
                ended = task.lease_end()
                record = availability.get(owner, {})
                denied = (record.get("unavailable_until") if record.get("status") == "unavailable"
                          and record.get("reason") != NOT_FOUND else None)
                limit_times = (_t(limits.get(owner)), _t(recovered.get(owner)), _t(denied))
                recent_limit = ended and any(at and at >= ended for at in limit_times)
                if (recent_limit and owner and registry.enabled(owner)
                        and self.dispatcher._in_flight(task, now) and self.dispatcher.owner_stopped(task, owner, None, now)):
                    return True  # a confirmed stopped owner may recover within the existing takeover window
        return False

    def _discover_local_tasks(self, now):
        import handoff_lease as L
        from .worktrees import is_git_repo
        root = Path(self.repo_root)
        if is_git_repo(root):
            import handoff_live as HL
            out = []
            for name, copies in sorted(HL.task_copies(root, now, HL.refs(root, now)).items()):
                live = HL.live_copies(name, copies, now)
                copy = list(live.values())[-1] if live else HL.newest(copies)
                out.append((name, L.Task(name, copy["text"]), copy))
            return out
        tasks_dir = root / "handoff" / "tasks"
        if not tasks_dir.is_dir():
            return []
        out = []
        for path in sorted(tasks_dir.glob("*.md")):
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            task = L.Task(path.stem, text)
            out.append((path.stem, task, {"text": text, "source": "local", "branch": task.branch}))
        return out

    # ---- one pass --------------------------------------------------------------
    def tick(self):
        with dispatch_lock(self.out) as acquired:
            if acquired:
                self._tick()

    def _tick(self):
        now = self.now()
        oldest = now - dt.timedelta(hours=self.cfg["ignore_hits_older_than_hours"])
        for src in self.sources:
            for hit in src.scan(self.state["offsets"], self.state["meta"], oldest):
                if hit.key in self.state["seen"] or hit.written_at < oldest:
                    continue
                self.state["seen"][hit.key] = _iso(now)
                self.on_hit(hit, now)
        self._check_running(now)
        if self.pinger:
            self.pinger.tick(now)
        first_start = not self.state.get("baseline_at")
        if self.dispatcher:
            self.dispatcher.tick(now, observe_only=first_start)
            # No human in the loop: a free AI takes the next unclaimed task (lease_dispatch.auto_dispatch).
            if not first_start:
                self.dispatcher.auto_dispatch(now)
        elif first_start:
            self.state["baseline_at"] = _iso(now)
        self._fire_due(now)
        if self.calibrator:
            qmap = self.quota_reader.read_all(now) if self.quota_reader else None
            self.calibrator.collect(qmap)
        self.save()

    # ---- decide ---------------------------------------------------------------
    def on_hit(self, hit, now):
        if not self.provider_enabled(hit.provider):
            return  # a disabled provider is not resumed from its transcript
        p = self.providers[hit.provider]
        reset = self.clock.parse(hit.text, hit.written_at)
        far = dt.timedelta(hours=self.cfg["handoff_if_reset_over_hours"])
        long = self.matcher.is_long(hit.provider, hit.text) or bool(reset and reset - hit.written_at > far)
        until = reset or now + dt.timedelta(minutes=self.cfg["unknown_reset_retry_minutes"])
        agent = self.registry.resolve(hit.provider) if self.registry else None
        rec = self.state["availability"].get(agent or hit.provider, {})
        latest = _t(self.state.get("limit_observed_at", {}).get(agent or hit.provider))
        last_ok = _t(rec.get("last_ok"))
        newer = any(stamp and stamp > hit.written_at for stamp in (latest, last_ok))
        if not newer:
            mark_limit(self.state, hit.provider, until, hit.written_at)
        if self.dispatcher:
            agent = self.dispatcher.registry.resolve(hit.provider)
            if agent and not newer:
                mark_limit(self.state, agent, until, hit.written_at)
        goal = self._goal_of(hit)
        self.event("LIMIT %s %s reset=%s long=%s session=%s :: %s" % (
            hit.provider, "(handed-off work)" if goal else "", _iso(reset), long, hit.session,
            hit.text[:160]))
        if goal is None and brief.only_asked(hit.source):
            self.event("READ_ONLY_LIMIT %s: question interrupted by quota; retry the original request after recovery (log=%s)"
                       % (hit.provider, hit.source))
            return
        if agent and any(job.get("agent") == agent for job in self.state.get("auto_jobs", {}).values()):
            self.event("LIMIT %s: managed tasks remain tracked; completion handles handoff" % agent)
            return
        if reset and reset <= now and long:
            self.event("  limit already over, nothing to do")
            return
        if long:
            if self._handoff(hit, reset, goal, now):
                return
            self.event("  no free AI to hand off to; waiting for the reset instead")
        if p.get("auto_resume"):
            self.event("  %s resumes by itself" % hit.provider)
            return
        due = (reset + dt.timedelta(seconds=self.cfg["resume_delay_seconds"])) if reset else \
            now + dt.timedelta(minutes=self.cfg["unknown_reset_retry_minutes"])
        fresh = self.cfg.get("fresh_resume", False)
        prompt = self.cfg["prompts"].get("fresh_resume", self.cfg["prompts"]["resume"]) if fresh else self.cfg["prompts"]["resume"]
        cmd = p["start"] if fresh else p["resume"]
        job = self._job("resume", hit.provider, cmd, hit.cwd or (goal or {}).get("repo", ""),
                        "" if fresh else hit.session, prompt, due)
        job["guard"] = {"path": hit.source, "size": hit.size_after}
        job["goal"] = goal and goal["id"]
        self.state["jobs"].append(job)
        self.event("  RESUME %s scheduled %s" % (job["id"], job["due_local"]))

    def _goal_of(self, hit):
        """The handed-off work a limited worker was doing, so it carries over."""
        for j in reversed(self.state["jobs"]):
            if j["provider"] == hit.provider and j.get("goal") and \
                    hit.session in (j.get("session"), j.get("log")):
                return self.state["goals"][j["goal"]]
        return None

    def provider_enabled(self, name):
        if self.registry and self.registry.resolve(name):
            return self.registry.enabled(name)
        return not (self.out / "provider_disabled" / name).exists()

    def _free(self, name, now):
        until = _t(self.state["limited"].get(name))
        return name in self.providers and self.provider_enabled(name) and (until is None or until <= now)

    def _handoff(self, hit, reset, goal, now):
        if goal is None:
            repo = brief.repo_of(hit.cwd, self.repo_root)
            for g in self.state["goals"].values():  # one goal per repo while it is open
                if g["repo"] == repo and not g.get("finished"):
                    self.event("  repo already handed off (goal %s)" % g["id"])
                    return True
            tasks = brief.find_tasks(repo, self.cfg["handoff_task_glob"], hit.source,
                                     hit.provider, self.cfg["task_scope_hours"], brief.merges(repo))
            if not tasks:
                self.event("  no runnable tasks to hand off")
                return True
            goal = {"id": uuid.uuid4().hex[:6], "repo": repo, "tasks": tasks, "from": hit.provider,
                    "rounds": 0, "last_text": brief.last_words(hit.source), "reset": _iso(reset)}
            self.state["goals"][goal["id"]] = goal
        goal["tasks"] = brief.open_tasks(goal["tasks"], brief.merges(goal["repo"]))
        if not goal["tasks"]:
            goal["finished"] = "waiting"
            self.event("  no runnable tasks to hand off")
            return True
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
        fill = {"cwd": cwd or self.repo_root, "session": session, "prompt": prompt,
                "tools": str(Path(__file__).resolve().parent.parent)}
        fmt = lambda s: re.sub(r"\{(cwd|session|prompt|tools)\}", lambda m: fill[m.group(1)], s)
        return {"id": "%s-%s" % (self.now().astimezone().strftime("%m%d%H%M"), uuid.uuid4().hex[:4]),
                "kind": kind, "provider": provider, "status": "pending",
                "due": _iso(due), "due_local": self._local(due), "session": session,
                "cwd": fmt(cmd.get("cwd", "{cwd}")), "argv": [fmt(a) for a in cmd["argv"]],
                "stdin": fmt(cmd["stdin"]) if cmd.get("stdin") else None}

    # ---- act ----------------------------------------------------------------
    def _fire_due(self, now):
        for job in self.state["jobs"]:
            if job["status"] != "pending" or _t(job["due"]) > now:
                continue
            if not self.provider_enabled(job["provider"]):
                continue
            if job["kind"] == "resume" and self.dispatcher:
                # Old session-based jobs have no reliable task identity. The lease
                # dispatcher must select current board work instead of replaying them.
                job["status"] = "skipped"
                self.event("SKIP %s: legacy resume requires board dispatch" % job["id"])
                continue
            if self.dispatcher and not self.dispatcher.legacy_has_capacity(job["provider"], now):
                continue
            g = job.get("guard")
            if g and os.path.exists(g["path"]) and os.path.getsize(g["path"]) > g["size"] + 64 \
                    and not g["path"].startswith(str(self.out)):
                job["status"] = "skipped"
                self.event("SKIP %s: %s already continued (its log grew)" % (job["id"], job["session"]))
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
            try:
                self.launcher.start(job)
                job["born"] = self.processes.born(job.get("pid"))
            except Exception as e:  # missing CLI etc.: say it, do not loop on it
                job["status"] = "failed"
                job["error"] = str(e)
                self.event("FAIL %s: %s" % (job["id"], e))
                continue
            job["status"] = "running"
            job["started"] = _iso(now)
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
                if not self.provider_enabled(job["provider"]):
                    popen = self.launcher.procs.get(job["id"])
                    if self.processes.stop(job, popen):
                        job.update(status="pending", pid=None, born=None)
                        self.event("PROVIDER_OFF %s: legacy worker stopped; pending until enabled" % job["id"])
                continue
            job["status"] = "done"
            job["rc"] = rc
            job["ended"] = _iso(now)
            self.event("END %s rc=%s" % (job["id"], rc))
            if job.get("goal"):
                self._next_round(job, now)
        self._lock_sync()

    def _editing_other(self, job):
        """The other AI that is running right now (the single-editor rule), or None."""
        for j in self.state["jobs"]:
            if j is not job and j["status"] == "running" and j["provider"] != job["provider"]:
                return j["provider"]
        return None

    def _lock_sync(self):
        """.local/ai_active.lock names the AI that is editing; gone when none runs."""
        rel = self.cfg.get("active_lock")
        if not rel:
            return
        path = Path(self.repo_root) / rel
        running = [j["provider"] for j in self.state["jobs"] if j["status"] == "running"]
        try:
            if running:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"tool": running[0], "since": _iso(self.now())}), encoding="utf-8")
            elif path.exists():
                path.unlink()
        except OSError:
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
        left = brief.open_tasks(g["tasks"], brief.merges(g["repo"])) if g["tasks"] else ["?"]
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
        names = ", ".join(os.path.relpath(t, g["repo"]) for t in left)
        prompt = self.cfg["prompts"]["handoff_round"].format(tasks=names)
        p = self.providers[job["provider"]]
        fresh = self.cfg.get("fresh_resume", False)
        cmd = p["start"] if fresh else (
            p["resume"] if job.get("session") or "{session}" not in " ".join(p["resume"]["argv"])
            else p["start"]
        )
        nxt = self._job("round", job["provider"], cmd, g["repo"], "" if fresh else job.get("session", ""), prompt, now)
        nxt["goal"] = g["id"]
        self.state["jobs"].append(nxt)
        self.event("ROUND %d for %s -> job %s" % (g["rounds"], g["repo"], nxt["id"]))
