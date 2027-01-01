"""Own a dispatched task until it is finished: progress, resend, hand-over, resume (user 2026-12-11).

A job stays tracked until verified delivery, explicit pause, or a concrete blocker. A process ending is NOT done: a headless AI often answers once and exits.
- running, but no work change for stall_minutes -> save work and start a fresh session
  (start_stall_minutes before activity begins, and fixed grace for a known running test)
- running and talking, but no commit or file change over 2 checkpoints, or over the token budget
  -> stop it, hand to another AI with the strongest model (a loop, not work)
- ended with the same error twice -> do not give it to the same AI again
- running, quota runs out before the WIP could be saved (left / speed, burn.py) -> stop it,
  keep its WIP, hand to the next AI
- ended without done -> start again at once (a second empty round on the same AI waits, doubling);
  after exhausted approaches, record the obstacle and preserve the task for new evidence
- no AI free -> the job waits (pid empty) and starts by itself after a limit reset
Settings: config/ai_agents.json `completion`; `stall_minutes` per agent overrides.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path

import escalate
import handoff_lease as L

from . import one_shot as OS
from . import owner_proof
from . import token_budget as TB
from .activity import CheckpointStore, drop_cached_job, in_test_grace, judge_read_loop, observe_job, parse_ts, write_atomic_json
from .burn import BurnRate
from .direct_gate import BUSY_CODE, BUSY_MSG
from .pinger import mark_limit
from .review_gate import ReviewGate
from .worktrees import is_protected_branch

UTC = dt.timezone.utc


def _iso(t):
    return t.astimezone(UTC).isoformat() if t else None


def _t(s):
    return dt.datetime.fromisoformat(s) if s else None


def _tokens(path):
    """Output tokens the job has used, from a stream-json log (Claude); 0 when the log does not say."""
    seen = {}
    for line in _tail(path, 2_000_000).splitlines():
        try:
            msg = json.loads(line)["message"]
            seen[msg["id"]] = int(msg["usage"]["output_tokens"])
        except (ValueError, KeyError, TypeError):
            continue
    return sum(seen.values())


def _tail(path, size=8000, offset=0):
    try:
        with Path(path).open("rb") as stream:
            end = stream.seek(0, 2)
            stream.seek(max(end - size, offset))
            return stream.read(size).decode("utf-8", errors="replace")
    except (OSError, TypeError):
        return ""


class Processes:
    """The watcher's own jobs only. A pid is trusted only with the same start time (Windows reuses pids)."""

    def __init__(self, pid_alive_fn):
        self.pid_alive_fn = pid_alive_fn

    def _proc(self, pid):
        try:
            import psutil
            return psutil.Process(int(pid))
        except Exception:                                    # noqa: BLE001 - no psutil, or gone
            return None

    def born(self, pid):
        p = self._proc(pid)
        try:
            return p.create_time() if p else None
        except Exception:                                    # noqa: BLE001
            return None

    def alive(self, job, popen=None):
        if popen is not None and hasattr(popen, "poll"):
            return popen.poll() is None
        if not job.get("pid") or not self.pid_alive_fn(job["pid"]):
            return False
        born = self.born(job["pid"])
        return not (born and job.get("born") and abs(born - job["born"]) > 1)

    def _tree(self, pid):
        p = self._proc(pid)
        if not p:
            return []
        try:
            return p.children(recursive=True) + [p]
        except Exception:                                    # noqa: BLE001
            return [p]

    def stop(self, job, popen=None):
        """Stop the job and its children. Without a Popen, only when the start time proves it is ours."""
        mine = popen is not None or (job.get("born") and self.born(job.get("pid")) is not None
                                     and abs(self.born(job["pid"]) - job["born"]) <= 1)
        if not mine:
            return False
        tree = self._tree(job.get("pid"))
        for p in tree:
            try:
                p.kill()
            except Exception:                                # noqa: BLE001
                pass
        if popen is not None and hasattr(popen, "kill"):
            try:
                popen.kill()
                popen.wait(timeout=10)
            except Exception:                                # noqa: BLE001
                pass
        for p in tree:
            try:
                p.wait(timeout=3)
            except Exception:
                if p.is_running():
                    return False
        return not self.alive(job, popen)


class CompletionTracker:
    def __init__(self, dispatcher):
        self.d = dispatcher
        cfg = dispatcher.registry.cfg.get("completion") or {}
        self.stall_minutes = float(cfg.get("stall_minutes", 10))
        self.start_stall = float(cfg.get("start_stall_minutes", 0))
        self.max_no_progress = int(cfg.get("max_no_progress", 3))
        self.max_rounds = int(cfg.get("max_rounds", 20))
        self.margin_minutes = float(cfg.get("handoff_margin_minutes", 8))
        self.floor_percent = float(cfg.get("handoff_floor_percent", 1))
        self.window_minutes = float(cfg.get("burn_window_minutes", 20))
        self.backoff_seconds = float(cfg.get("backoff_seconds", 15))
        self.checkpoint_minutes = float(cfg.get("checkpoint_minutes", 20))
        self.max_flat = int(cfg.get("max_flat_checkpoints", 2))
        self.max_same_error = int(cfg.get("max_same_error", 2))
        self._last_errors = {}
        self.token_budget = int(cfg.get("output_token_budget", 0))
        self.activity_settings = cfg
        self.test_grace = float(cfg.get("test_grace_minutes", 45))
        self.checkpoints = CheckpointStore(dispatcher.repo_root)
        self.budget = TB.settings(cfg.get("task_tokens"))
        self.procs = Processes(lambda pid: dispatcher.pid_alive_fn(pid))
        self.review = ReviewGate(dispatcher, self.procs)

    # ---- what counts as progress -------------------------------------------------
    def work_signature(self, job, include_task=True):
        """Commits and files of the job's worktree: real work, not chatter."""
        h = hashlib.sha1()
        cwd = Path(job.get("cwd") or self.d.repo_root)
        task = cwd / "handoff" / "tasks" / (job.get("task", "") + ".md")
        if include_task and task.is_file():
            body = task.read_text(encoding="utf-8", errors="replace")
            # The lease lines change on every claim by the watcher itself.
            keep = [ln for ln in body.splitlines() if not ln.startswith(
                ("Owner:", "Conversation:", "Lease-until:", "Updated:", "Queue", "Last commit:"))]
            h.update("\n".join(keep).encode("utf-8"))
        if self.d.has_git:
            rc, out, _ = self.d._default_git("log", "--format=%H %s", "-30", cwd=cwd)
            if rc == 0:                                      # the watcher's own claim commits are not work
                h.update("\n".join(ln for ln in out.splitlines()
                                   if " claim " not in ln).encode("utf-8"))
        self._hash_open_files(h, cwd, task)
        return h.hexdigest()

    def _hash_open_files(self, h, cwd, task):
        """Changed files that are not committed yet, without the task file."""
        if not self.d.has_git:
            return
        rc, out, _ = self.d._default_git("status", "--porcelain", "-uall", cwd=cwd)
        for line in out.splitlines() if rc == 0 else []:
            relative = Path(line[3:].strip().strip('"'))
            path = cwd / relative
            if path == task or ".local" in relative.parts:
                continue
            try:
                h.update(("%s %s" % (line, path.stat().st_mtime_ns)).encode("utf-8"))
            except OSError:
                h.update(line.encode("utf-8"))

    def code_signature(self, job):
        """Commits and non-task files only: ignores task.md chatter."""
        return self.work_signature(job, include_task=False)

    def log_size(self, job):
        total = 0
        for p in (job.get("log"), "%s.err" % job.get("log")):
            try:
                total += Path(p).stat().st_size
            except OSError:
                pass
        return total

    def start_record(self, job, now):
        job["born"] = self.procs.born(job.get("pid"))
        job.setdefault("rounds", 0)
        job.setdefault("strikes", 0)
        job.pop("waiting", None)
        job.pop("live_usage", None)
        before = (self.d.state.get("token_budget") or {}).get(job.get("task")) or {}
        if before.get("writers"):                            # the review needs another vendor than every writer
            job.setdefault("writers", before["writers"])
        job["progress_at"] = _iso(now)
        job.setdefault("started_at", _iso(now))
        # When this delivery began: the start of the worker, which may be minutes before we see it. It outlives folds and
        # transfers; budget_done ends it.
        begun = min(_t(job["started_at"]) or now, now)
        self.d.state.setdefault("deliveries", {}).setdefault(job.get("task", ""), begun.astimezone().isoformat())
        job["start_work"] = job["work"] = self.work_signature(job)
        job["work_progress_at"] = _iso(begun)
        job["start_code"] = job["code"] = self.code_signature(job)
        path = Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (job.get("task", "") + ".md")
        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        job["start_sign"] = self.moved_signature(job, text)
        if OS.parse(text):                                   # kept on the job: the worker cannot lift its own limit
            job["one_shot"] = list(OS.parse(text))
        job["log_size"] = self.log_size(job)
        job["cpu"] = 0.0
        job.update(flat=0, check_at=job["progress_at"], check_work=job["work"], check_size=job["log_size"])

    def progressed(self, job, now):
        work = self.work_signature(job)
        if work == job.get("work"):
            return False
        counts = job.get("activity", {}).get("counts", {})
        job.update(work=work, work_progress_at=_iso(now), progress_at=_iso(now),
                   reads_at_work=counts.get("reads", 0), repeats_at_work=counts.get("repeat_reads", 0))
        return True

    def stalled(self, job, now):
        spec = self.d.registry.get(job["agent"]) or {}
        limit = float(spec.get("stall_minutes", self.stall_minutes))
        since = _t(job.get("work_progress_at") or job.get("progress_at") or job.get("at"))
        if self.start_stall and not job.get("activity_seen") and job.get("work") == job.get("start_work"):
            limit = min(limit, self.start_stall)
        return bool(since and now - since >= dt.timedelta(minutes=limit))

    def looping(self, job, now):
        """Why a busy-looking job is going nowhere, else None. Only output counts here, not CPU: a job
        waiting on a long test or training run writes little and is left alone."""
        since = _t(job.get("check_at"))
        if not since or now - since < dt.timedelta(minutes=self.checkpoint_minutes):
            return None
        work, size = self.work_signature(job), self.log_size(job)
        flat = work == job.get("check_work") and size > int(job.get("check_size") or 0)
        job.update(flat=int(job.get("flat") or 0) + 1 if flat else 0,
                   check_at=_iso(now), check_work=work, check_size=size)
        if flat and self.token_budget and _tokens(job.get("log")) > self.token_budget:
            return "over the diagnostic token budget with no new evidence"
        if job["flat"] >= self.max_flat:
            return "%d checkpoints of talk with no commit or file change" % job["flat"]
        return None

    # ---- tokens per task ------------------------------------------------------------
    @property
    def usage_path(self):
        return Path(self.d.repo_root) / ".local" / "ai_watch" / "token_usage.jsonl"

    def moved_signature(self, job, text):
        """What counts as getting further: files other than the task file, and boxes ticked. Notes alone do not."""
        cwd = Path(job.get("cwd") or self.d.repo_root)
        h = hashlib.sha1(b"%d" % TB.boxes(text)[0])
        if self.d.has_git:
            rc, out, _ = self.d._default_git("log", "-1", "--format=%H", "--", ".", ":(exclude)handoff/tasks", cwd=cwd)
            h.update(out.encode("utf-8") if rc == 0 else b"")
        self._hash_open_files(h, cwd, cwd / "handoff" / "tasks" / (job.get("task", "") + ".md"))
        return h.hexdigest()

    def budget_step(self, name, job, now, running=True):
        """(go|extend|fold|change, why): what the tokens of this task say. Saves nothing and stops nothing."""
        seen = _t(job.get("spent_at"))
        if running and seen and (now - seen).total_seconds() < self.budget["check_seconds"]:
            return "go", ""
        job["spent_at"] = _iso(now)
        states = self.d.state.setdefault("token_budget", {})
        rec = states.setdefault(name, {})
        rec.pop("done", None)
        if running:
            job["live_usage"] = self._round_usage(job)
        rows = TB.read_rows(self.usage_path)
        spent = TB.total(rows, self.budget, name, rec.get("since", ""), job.get("live_usage") if running else None)["units"]
        base, how = TB.limit(rows, self.budget, job.get("tier"), done=TB.finished(states))
        cap, part = base + rec.get("extra", 0), base * self.budget["extend"]
        path = Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (name + ".md")
        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        rec["share"] = TB.done_share(text)
        sign = self.moved_signature(job, text)
        silent = running and job["live_usage"].get("status") != "reported"
        if sign != rec.setdefault("sign", job.get("start_sign")):
            rec.update(sign=sign, moved_at=spent, unpriced=True)
        if rec.get("unpriced"):                              # some AIs say their tokens only at the end of a round:
            rec["moved_at"] = spent                          # until then, what the change cost is not known
            rec["unpriced"] = silent
        if spent < cap:
            return "go", ""
        near = job.get("branch") in self.d._open_prs or (rec["share"] or 0) >= self.budget["near_done"]
        step = TB.decide(spent, cap, spent - rec.get("moved_at", 0) < part, near)
        why = "%s of %s units (%s), %s ticked off" % (TB.short(spent), TB.short(cap), how,
                                                      "nothing" if rec["share"] is None else "%d%%" % (100 * rec["share"]))
        if step == "extend":
            rec["extra"] = spent - base + part
            self.d.event("BUDGET_MORE %s: %s; nearly finished, goes on" % (name, why))
        return step, why

    def new_budget(self, name, now):
        """A fresh count. The rounds before stay in the log and in the table."""
        rec = self.d.state["token_budget"][name]
        for k in ("sign", "moved_at", "unpriced", "extra"):
            rec.pop(k, None)
        rec["since"] = now.astimezone(dt.timezone.utc).isoformat()
        return rec

    def fold(self, name, job, now, why):
        """Over the limit and not near the end: saved, and it waits its turn in the queue. The next start is a fresh chat."""
        rec = self.new_budget(name, now)
        rec["folds"] = int(rec.get("folds") or 0) + 1
        rec["writers"] = list(dict.fromkeys((job.get("writers") or []) + [job["agent"]]))
        big = rec["folds"] >= self.budget["max_folds"]
        reason = "token limit, turn %d" % (rec["folds"] + 1)
        if big:
            reason = "stopped by its token limit %d times: too big, split it" % rec["folds"]
        ours = False

        def requeue(path):
            nonlocal ours
            ours = self.d._requeue_task(path, job["agent"], reason, now, tier=job.get("tier"), queue="" if big else "auto")
            if big and ours:
                text = path.read_text(encoding="utf-8")
                text = L.set_field(L.set_field(text, "Status", "blocked"), "Waiting-for", "person")
                path.write_bytes((text.rstrip() + "\n\n## Blocked\n"
                                  "- Decision: Approve splitting the task into smaller deliverables.\n"
                                  "- Step: Resume implementation within the task's token budget.\n"
                                  "- Evidence: %s (%s)\n" % (reason, why)).encode("utf-8"))

        checkpoint = self.checkpoint(job, now, "BUDGET_FOLD", update_task=requeue)
        self.d.state["auto_jobs"].pop(name, None)
        if ours is False:                                    # paused, or another AI took it over while this round ran
            self.d.event("BUDGET_STOP %s: %s; saved, its task file is not ours to change" % (name, why))
            return []
        if big:
            rec["folds"] = 0                                 # sent again by a person = a new start
            task = self._task(name, job)
            if task:
                local_path = None if (checkpoint or {}).get("state") == "pushed" else self._task_path(name, job)
                self.d.notice_person(task, local_path=local_path)
            self.d.event("BLOCKED %s: %s; saved (%s)" % (name, reason, why))
            return [("blocked", name, job["agent"], job.get("tier"))]
        self.d.event("BUDGET_QUEUE %s: %s; saved, back in the queue (%s)" % (name, why, reason))
        return [("budget", name, job["agent"], job.get("tier"))]

    def budget_done(self, name, now, ours=True):
        """Finished: now it is history for the limit of later tasks; a task opened again counts from here.
        ours=False: somebody else finished it, so our rounds are only a part of its cost and must not be history."""
        self.d.state.get("deliveries", {}).pop(name, None)
        rec = {"since": now.astimezone(dt.timezone.utc).isoformat()}
        if ours:
            rec["done"] = True
        self.d.state.setdefault("token_budget", {})[name] = rec

    def _stop(self, job, popen, now):
        """Stop the round and write down what it used; a round that is cut off costs tokens too."""
        if not self.procs.stop(job, popen):
            return False
        self._record_round_usage(job, None, now)
        return True

    # ---- quota --------------------------------------------------------------------
    @property
    def burn(self):
        return BurnRate(self.d.state.setdefault("burn", {}), self.window_minutes)

    def near_limit(self, agent, quotas, now):
        """The wait deadline and depleting windows when this AI is near its limit."""
        q = (quotas or {}).get(agent)
        if not q:
            return None
        windows = self.burn.runs_out(agent, q, now, self.margin_minutes, self.floor_percent)
        if not windows:
            return None
        fallback = now + dt.timedelta(minutes=self.d.registry.unknown_retry_minutes)
        return max((b.reset_at for b in windows if b.reset_at), default=fallback), windows

    def pushed_done(self, task, job):
        """Status: done and the worktree's newest commit is on origin (the Last commit line may be empty)."""
        if task.status != "done" or not (self.d.has_git and job.get("cwd")):
            return False
        rc, head, _ = self.d._default_git("rev-parse", "HEAD", cwd=job["cwd"])
        return rc == 0 and bool(L.on_origin(head.strip(), job.get("branch") or task.branch,
                                            git=lambda *a: self.d._default_git(*a, cwd=job["cwd"])[0]))

    # ---- WIP ----------------------------------------------------------------------
    def _legacy_lease_matches(self, job, task):
        """Bind a tracked job without a conversation field to its original lease."""
        conversation = task.f.get("Conversation", "")
        kind = conversation.partition("-")[0]
        if kind in ("auto", "send", "resume"):
            launched = parse_ts(job.get("at"))
            return launched is not None and escalate.start_id(kind, launched) == conversation
        rec = owner_proof.read(self.d.repo_root, task.name) or {}
        pid, born = job.get("pid"), job.get("born")
        return bool(pid and born and not rec.get("unknown") and rec.get("machine") == owner_proof.machine()
                    and rec.get("owner") == task.owner and rec.get("lease_until") == task.f.get("Lease-until")
                    and rec.get("procs") == [[pid, born]])

    def _checkpoint_owner(self, job, task_path):
        """Only the current attempt on the intended branch may publish worker edits."""
        branch = job.get("branch", "")
        cwd = task_path.parents[2]
        if is_protected_branch(branch) or self.d._default_git("branch", "--show-current", cwd=cwd)[1].strip() != branch:
            return False
        if not task_path.is_file():
            return False
        local = L.Task(task_path.stem, task_path.read_text(encoding="utf-8"))
        conversation = local.f.get("Conversation", "")
        if self.d.registry.resolve(local.owner) != job["agent"]:
            return False
        expected = job.get("conversation")
        if expected and conversation != expected:
            return False
        if not expected and not self._legacy_lease_matches(job, local):
            return False
        ref = "refs/heads/" + branch
        rc, out, _ = self.d._default_git("ls-remote", "--exit-code", "origin", ref, cwd=cwd)
        if rc or not out.strip():
            return False
        sha = out.split()[0]
        rc, text, _ = self.d._default_git("show", "%s:handoff/tasks/%s.md" % (sha, task_path.stem), cwd=cwd)
        if rc or self.d._default_git("merge-base", "--is-ancestor", sha, "HEAD", cwd=cwd)[0]:
            return False
        remote = L.Task(task_path.stem, text)
        return remote.owner == local.owner and remote.f.get("Conversation", "") == conversation

    def reviewed_task(self, job, path, reviewed_head):
        """Read the reviewed writer's task, including a committed deletion, without changing the checkout."""
        branch, cwd = job.get("branch", ""), path.parents[2]
        git = self.d._default_git
        if not reviewed_head or is_protected_branch(branch):
            return None
        rc, current, _ = git("symbolic-ref", "--quiet", "--short", "HEAD", cwd=cwd)
        if rc or current.strip() != branch or git("rev-parse", "HEAD", cwd=cwd)[1].strip() != reviewed_head:
            return None
        rc, remote, _ = git("ls-remote", "--exit-code", "origin", "refs/heads/" + branch, cwd=cwd)
        if rc or remote.split()[:1] != [reviewed_head]:
            return None
        text = self._task_from_git(path)
        if text is None:
            return None
        original = path.read_text(encoding="utf-8") if path.is_file() else None
        committed = L.Task(path.stem, text)
        local = L.Task(path.stem, original) if original is not None else committed
        for task in (committed, local):
            if task.waiting or task.f.get("Queue") == "paused":
                return None
            if task.owner and self.d.registry.resolve(task.owner) != job["agent"]:
                return None
            expected = job.get("conversation")
            if expected and task.f.get("Conversation", "") != expected:
                return None
            if not expected and not self._legacy_lease_matches(job, task):
                return None
        return local.text, original

    def checkpoint(self, job, now, reason, update_task=None, reviewed_head=None):
        """Preserve an attempt before its lease changes and record what a fresh session can use."""
        try:
            task_only = self.d.has_git and (bool(reviewed_head) or not job.get("conversation")
                                           or not isinstance(job.get("pre_dirty"), list))
            if task_only:
                if not reviewed_head:
                    self.d.event("WIP_LOCAL %s: no verified pre-launch snapshot" % job["task"])
                if update_task is None:
                    return
            result = self.save_wip(job, update_task=update_task, task_only=task_only, reviewed_head=reviewed_head)
            if not task_only and (result is not None or not self.d.has_git):
                job["activity"] = observe_job(job, now=now)
                self.checkpoints.save(job["task"], job, now, reason, wip_info=result)
            return result
        except OSError:
            self.d.event("WIP_LOCAL %s: checkpoint could not be written" % job["task"])
        finally:
            drop_cached_job(job)

    def save_wip(self, job, update_task=None, task_only=False, reviewed_head=None):
        """Checkpoint only owned task files; retain unrelated staged and local work."""
        cwd = job.get("cwd")
        if not (self.d.has_git and cwd) or is_protected_branch(job.get("branch", "")):
            return
        relative_task = "handoff/tasks/%s.md" % job.get("task", "")
        task_path = Path(cwd) / relative_task
        if reviewed_head:
            reviewed = self.reviewed_task(job, task_path, reviewed_head)
            if reviewed is None:
                self.d.event("WIP_LOCAL %s: reviewed task ownership or head changed" % job["task"])
                return
            if update_task is None or update_task(task_path, *reviewed) is False:
                return
        elif update_task is not None or job.get("conversation"):
            if not self._checkpoint_owner(job, task_path):
                self.d.event("WIP_LOCAL %s: attempt ownership could not be verified" % job["task"])
                return
        if not task_path.is_file():
            return
        if not reviewed_head and update_task is not None and update_task(task_path) is False:
            return
        import handoff_fields as HF
        owned = {relative_task}
        if not task_only:
            body = task_path.read_text(encoding="utf-8")
            table = body.split("## File status", 1)[1].split("\n## ", 1)[0] if "## File status" in body else ""
            owned.update(name for name, (change, _) in HF._written(table).items()
                         if change.strip() and not any(word in change.casefold() for word in ("other-owned", "unowned", "unrelated")))
        rc, tracked, _ = self.d._default_git("diff", "--no-renames", "--name-only", "-z", "HEAD", cwd=cwd)
        rc_new, untracked, _ = self.d._default_git("ls-files", "--others", "--exclude-standard", "-z", cwd=cwd)
        if rc or rc_new:
            self.d.event("WIP_LOCAL %s: cannot inspect Git changes" % job.get("task"))
            return
        changed = set(filter(None, (tracked + untracked).split("\0")))
        paths = sorted(name for name in changed & owned - set(job.get("pre_dirty") or ())
                       if not name.startswith("reports/"))
        if changed - set(paths):
            self.d.event("WIP_LOCAL %s: unowned changes retained on disk" % job.get("task"))
        if not paths:
            return {"state": "unchanged"}
        if self.d._default_git("add", "--", *paths, cwd=cwd)[0] != 0:
            self.d.event("WIP_LOCAL %s: staging failed; files retained" % job.get("task"))
            return {"state": "local_only"}
        rc, _, _ = self.d._default_git("commit", "--only", "-m", "WIP: %s stopped early, saved by ai_watch (%s)"
                                       % (job.get("agent"), job.get("task")), "--", *paths, cwd=cwd)
        if rc == 0:
            pushed = self.d._default_git("push", "-u", "origin", "HEAD", cwd=cwd)[0] == 0
            self.d.event("WIP_SAVED %s (%s)" % (job.get("task"), "pushed" if pushed else "local only"))
            if pushed:
                sha = self.d._default_git("rev-parse", "HEAD", cwd=cwd)[1].strip()
                return {"state": "pushed", "pushed_sha": sha}
        return {"state": "local_only"}

    # ---- tasks that other programs started (handoff.py send) ------------------------
    def inbox(self):
        return Path(self.d.repo_root) / ".local" / "ai_watch" / "inbox"

    def incoming_jobs(self):
        """Actual launches still in the inbox reserve capacity before watcher adoption."""
        jobs = {}
        for path in self.inbox().glob("*.json"):
            try:
                job = json.loads(path.read_text(encoding="utf-8"))
                if not job.get("after") and job.get("pid"):
                    jobs[job["task"]] = job
            except (OSError, ValueError, KeyError, AttributeError):
                continue    # a published lease still accounts for an unreadable inbox item
        return jobs

    def hand_in(self, job):
        """Called by the sender process: the watcher adopts the job on its next pass (no state.json race)."""
        job["born"] = self.procs.born(job.get("pid"))
        self.d._note_holder(job["task"], job)
        write_atomic_json(self.inbox() / (job["task"] + ".json"), job)

    def request(self, job):
        """A send for a task another AI still holds: the watcher keeps it until that AI lets go or hits its limit."""
        job.update(after=True, pid=None)
        write_atomic_json(self.inbox() / "requests" / (job["task"] + ".json"), job)

    def _take_when_free(self, name, job, now, quotas):
        d = self.d
        path = Path(job.get("cwd") or d.repo_root) / "handoff" / "tasks" / (name + ".md")
        if not path.is_file():
            d.state["auto_jobs"].pop(name, None)
            return []
        task = L.Task(name, path.read_text(encoding="utf-8"))
        if self._hold_waiting(name, job, task, now):
            return []
        owner = d.registry.resolve(task.owner)
        if task.owner:
            if not d.owner_stopped(task, owner, quotas, now):
                return []             # quota or lease expiry does not prove termination
            d.event("OWNER_STOPPED %s: %s stopped; %s takes over" % (name, owner, job["agent"]))
            # A send request has no dirty snapshot from the previous attempt.
        job.pop("after", None)
        job["agent"], wanted = owner or job["agent"], job["agent"]
        return self._start_next(name, job, wanted, now, quotas, "TAKEOVER")

    def adopt(self, jobs, now):
        recovered = set()
        inbox = self.inbox()
        for f in sorted(inbox.glob("*.json")) + sorted((inbox / "requests").glob("*.json")):
            try:
                job = json.loads(f.read_text(encoding="utf-8"))
                tracked = jobs.get(job["task"])
                if job.get("after") and tracked is not None and not tracked.get("after"):
                    tracked["pending_send"] = {"agent": job["agent"], "tier": job.get("tier")}
                    self.d.event("TRACK_SEND %s (%s)" % (job["task"], job["agent"]))
                    continue
                born = job.get("born")
                if not job.get("after"):
                    self.start_record(job, now)
                    job["born"] = born
                    proof = job.pop("quota_recovery", None)
                    if proof and self.d.pinger.adopt_recovery(job["agent"], proof):
                        recovered.add(job["agent"])
                jobs[job["task"]] = job
                self.d.event("TRACK %s (%s)" % (job["task"], job["agent"]))
            except (OSError, ValueError, KeyError) as e:
                self.d.event("TRACK_ERROR %s %r" % (f.name, e))
            finally:
                f.unlink(missing_ok=True)
        return recovered

    # ---- one pass -------------------------------------------------------------------
    def check(self, now, quotas=None):
        d = self.d
        jobs = d.state.setdefault("auto_jobs", {})
        recovered = self.adopt(jobs, now)
        if quotas is not None and d.quota_reader:
            # Replace readings taken before adoption for both job checks and this dispatch pass.
            for agent in recovered:
                quotas[agent] = d.quota_reader.read(agent, now)
        self._last_errors = {name: error for name, error in self._last_errors.items() if name in jobs}
        self.burn.note(quotas, now)
        actions = []
        for name, job in list(jobs.items()):
            job.setdefault("task", name)
            job.pop("error", None)  # older watcher versions stored a stderr line here
            # A closed PR ends the job before any repair, rescue or takeover path; a running worker ends first.
            if d.closed_by_person(job.get("branch", "")) and not self.procs.alive(job, d._procs.get(name)):
                self.budget_done(name, now, ours=False)
                jobs.pop(name, None)
                d.state.get("reassigned", {}).pop(name, None)
                d.event("CLOSED %s: a person closed its pull request" % name)
                continue
            if job.get("after"):
                actions += self._take_when_free(name, job, now, quotas)
                continue
            if job.get("awaiting_merge"):
                actions += self._follow_merge(name, job, now, quotas)
                continue
            if job.get("waiting"):
                if self._hold_waiting(name, job, self._task(name, job), now):
                    continue
                if job.get("not_before") and now < _t(job["not_before"]):
                    continue
                actions += self._start_next(name, job, job.get("next") or job["agent"], now, quotas, "WAKE")
                continue
            popen = d._procs.get(name)
            if self.procs.alive(job, popen):
                actions += self._check_running(name, job, popen, now, quotas)
            else:
                rc = popen.poll() if popen is not None and hasattr(popen, "poll") else job.get("rc")
                actions += self._check_ended(name, job, rc, now, quotas)
        return actions

    def _task_path(self, name, job):
        return Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (name + ".md")

    def _task(self, name, job):
        path = self._task_path(name, job)
        local = L.Task(name, path.read_text(encoding="utf-8")) if path.is_file() else None
        branch = job.get("branch")
        if branch and not self.d._unsure_reason and not (local and (local.waiting or local.f.get("Queue") == "paused")):
            for current_name, task, copy in self.d._capacity_entries:
                if current_name == name and task.branch == branch and task.waiting and not copy.get("unsure"):
                    return task
        return local

    def _hold_waiting(self, name, job, task, now, *, ended=False):
        if not task or not task.waiting:
            return False
        d = self.d
        self.review.hold_running(name, job, d._open_prs.get(job.get("branch", "")), now)
        checkpoint = self.checkpoint(job, now, "WAITING") if ended else None
        local_path = None if (checkpoint or {}).get("state") == "pushed" else self._task_path(name, job)
        d.notice_person(task, local_path=local_path)
        review = job.get("review") or {}
        reviewer = d._procs.get(name + "-review")
        alive = self.procs.alive(review, reviewer)
        if alive and _t(review.get("at")) and now - _t(review["at"]) >= dt.timedelta(minutes=self.review.minutes):
            if self.procs.stop(review, reviewer):
                d.event("REVIEW_STOPPED %s: reviewer timed out while the task waits" % name)
                alive = False
        if not alive:
            d._procs.pop(name + "-review", None)
            d.state["auto_jobs"].pop(name, None)
        return True

    def _follow_merge(self, name, job, now, quotas):
        d = self.d
        branch = job.get("branch", "")
        if d.job_merged(job):
            d.state["auto_jobs"].pop(name, None)
            d.failover.record_success(job["agent"], name)
            self.note(name, job, "worked", "merged", now)
            self.budget_done(name, now)
            d.event("AUTO_DONE %s: merged delivery verified" % name)
            return []
        if d._unsure_reason:
            return []
        if self._hold_waiting(name, job, self._task(name, job), now):
            return []
        if OS.waited_too_long(job, now):
            return OS.end(self, name, job, now, "its pull request did not merge within a day")
        pr = d._open_prs.get(branch)
        from .draft_only import is_draft_only
        if pr and is_draft_only(branch):
            self.review.hold_running(name, job, pr, now)          # back to draft if somebody's AI marked it ready
        if pr and d.waits_for_person(branch):
            d.state["auto_jobs"].pop(name, None)
            d.state.get("reassigned", {}).pop(name, None)
            d.failover.record_success(job["agent"], name)
            self.note(name, job, "worked", "draft PR waits for a person", now)
            self.budget_done(name, now)
            d.event("AUTO_DONE %s: draft PR waits for a person to merge" % name)
            return []
        if pr:
            labels = {node.get("name") for node in (pr.get("labels") or {}).get("nodes") or []}
            if "auto-merge" in labels:
                job["saw_auto_merge"] = True
            elif job.get("saw_auto_merge"):
                # An operator removed opt-in, so do not undo the explicit stop.
                d.event("PR_PAUSED %s: auto-merge label removed" % name)
                return []
            if not d.pr_needs_repair(dict(pr, isDraft=False)):      # broken work is repaired before it is read
                held = self.review.step(name, job, pr, now, quotas)
                if held is not None:
                    return held
            if not d.pr_needs_repair(pr):
                return []
        # Recover the task file if the worker removed it before the PR merged.
        if not self._bring_back(name, job).is_file():
            d.event("MISSING_TASK %s: no recoverable task or merged proof" % name)
            return []
        job.pop("awaiting_merge", None)
        return self._start_next(name, job, job["agent"], now, quotas, "REPAIR_PR")

    def _bring_back(self, name, job):
        """The path of the task file; a file that the worker removed is written again from git."""
        path = self._task_path(name, job)
        if not path.is_file():
            text = self._task_from_git(path)
            if text is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode("utf-8"))
        return path

    def _task_from_git(self, path):
        cwd = path.parents[2]
        relative = path.relative_to(cwd).as_posix()
        git = self.d._default_git
        rc, text, _ = git("show", "HEAD:" + relative, cwd=cwd)
        if rc:
            rc, deletion, _ = git("log", "-1", "--diff-filter=D", "--format=%H", "--", relative, cwd=cwd)
            if rc or not deletion.strip():
                return None
            rc, text, _ = git("show", deletion.strip() + "^:" + relative, cwd=cwd)
        return text if rc == 0 else None

    # ---- worked memory --------------------------------------------------------------
    def _task_title(self, cwd, name):
        """The task's "# title", also after handoff.py done deleted its file: then from the commit before that."""
        rel = "handoff/tasks/%s.md" % name
        if (cwd / rel).is_file():
            text = (cwd / rel).read_text(encoding="utf-8", errors="replace")
        else:
            _, gone, _ = self.d._default_git("log", "-1", "--diff-filter=D", "--format=%H", "--", rel, cwd=cwd)
            text = self.d._default_git("show", "%s^:%s" % (gone.strip(), rel), cwd=cwd)[1] if gone.strip() else ""
        return next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")

    def tried(self, name, job, why, now):
        """Write a failed round into the task file (tools/escalate.py), so that the next start is a stronger one and
        two of them block done and QC. An outage, a limit, a stall and a busy PC are no failed try."""
        try:
            cwd, branch = Path(job.get("cwd") or self.d.repo_root), job.get("branch", "")
            if self.d.has_git and (is_protected_branch(branch) or
                                   self.d._default_git("rev-parse", "--abbrev-ref", "HEAD", cwd=cwd)[1].strip() != branch):
                return
            path = self._bring_back(name, job)
            text = path.read_bytes().decode("utf-8")
            text = escalate.fail(text, job["agent"], "a round of work by the program", why, now, tier=job.get("tier") or "")
            path.write_bytes(text.encode("utf-8"))
        except Exception as e:                               # noqa: BLE001 - a missing file never stops the watcher
            self.d.event("TRIED_ERROR %s: not written: %r" % (name, e))

    def note(self, name, job, outcome, why, now):
        """Write what this approach came to into tools/worked.py. Call it before the token count is reset.
        Only a merged delivery (worked) and work that went round in circles (failed) say something about the approach.
        Limits, stalls, a CLI that exits with an error, a pause and a fold do not. A fault here is one event line."""
        try:
            import worked
            cwd, branch = Path(job.get("cwd") or self.d.repo_root), job.get("branch", "")
            rc, here, _ = self.d._default_git("rev-parse", "--abbrev-ref", "HEAD", cwd=cwd)
            if rc != 0 or here.strip() != branch or is_protected_branch(branch):
                return
            mine = [r for r in worked.load(cwd) if r.get("task") == name]
            stamp = now.astimezone().isoformat()             # local time, like every other record
            when = dt.datetime.fromisoformat
            opened = self.d.state.get("deliveries", {}).get(name, "")
            if opened:                                       # a record written in the same second still belongs to it
                opened = (when(opened) - dt.timedelta(seconds=1)).isoformat()
            since = max([r.get("counted") or r.get("at", "") for r in mine if r.get("units") is not None] + ([opened] if opened else []),
                        key=when, default="")
            units = TB.total(TB.read_rows(self.usage_path), self.budget, name, since)["units"]
            # release --done in this delivery said it already; an older success without a cost belongs to an older delivery.
            if outcome == "worked" and any(r["outcome"] == "worked" and r.get("units") is None
                                           and (not opened or when(r.get("at", "")) >= when(opened)) for r in mine):
                worked.confirm(cwd, name, units, stamp)
                return
            files = worked.branch_files(cwd)
            if not files:                                    # it could never match later work
                return
            rc, sha, _ = self.d._default_git("rev-parse", "--short", "HEAD", cwd=cwd)
            title = self._task_title(cwd, name) or name
            worked.record(cwd, task=name, agent=job.get("agent", ""), way=title, outcome=outcome, why=why, files=files,
                          evidence="%s@%s (%s, %s)" % (branch, sha.strip(), job.get("agent", ""), job.get("tier") or "normal"),
                          units=int(units) or None, at=stamp)
        except Exception as e:                               # noqa: BLE001 - the memory never stops the watcher
            self.d.event("WORKED_ERROR %s: not recorded: %r" % (name, e))

    def _check_running(self, name, job, popen, now, quotas):
        d, agent = self.d, job["agent"]
        activity = job["activity"] = observe_job(job, now=now)
        if activity["last_event_at"] or self.log_size(job) > int(job.get("log_offset", 0)) + int(job.get("err_offset", 0)):
            job["activity_seen"] = True
        self.review.hold_running(name, job, d._open_prs.get(job.get("branch", "")), now)
        task = self._task(name, job)
        if task:
            if task.f.get("Queue") == "paused":
                if not self._stop(job, popen, now):
                    return []
                self.checkpoint(job, now, "PAUSED", update_task=lambda path:
                                path.write_bytes(L.release(path.read_text(encoding="utf-8"), now).encode("utf-8")))
                d.state["auto_jobs"].pop(name, None)
                d.event("PAUSED %s: managed worker stopped; work retained" % name)
                return []
            if task.waiting:
                if self._stop(job, popen, now):
                    self._hold_waiting(name, job, task, now, ended=True)
                else:
                    d.notice_person(task, local_path=self._task_path(name, job))
                return []
        if job.get("one_shot"):
            return OS.step(self, name, job, popen, now, quotas)
        if not d.registry.enabled(agent):
            if not self._stop(job, popen, now):
                return []
            d.event("PROVIDER_OFF %s: %s stopped; preserving work and transferring" % (name, agent))
            # Release the stopped lease on origin together with the owned WIP.
            # The waiting path uses this same reason, avoiding conflicting copies.
            self.checkpoint(job, now, "PROVIDER_OFF", update_task=lambda path:
                            d._requeue_task(path, agent, "wait", now, tier=job.get("tier")))
            return self._start_next(name, job, self._other(job, now, quotas), now, quotas, "PROVIDER_OFF")
        reset, windows = self.near_limit(agent, quotas, now) or (None, ())
        reported_limit = _t(d.state.get("limited", {}).get(agent))
        if reported_limit and reported_limit > now:
            reset = reported_limit
        if reset:
            if not self._stop(job, popen, now):
                return []
            if not reported_limit or reported_limit <= now:
                mark_limit(d.state, agent, reset, now, predicted=windows)
            d.event("NEAR_LIMIT %s: %s stopped before its limit (resets %s)" % (name, agent, _iso(reset)))
            self.checkpoint(job, now, "NEAR_LIMIT")
            return self._start_next(name, job, self._other(job, now, quotas), now, quotas, "HANDOFF")
        step, spent = self.budget_step(name, job, now)
        if step == "fold":
            return self.fold(name, job, now, spent) if self._stop(job, popen, now) else []
        moved = self.progressed(job, now)
        read_loop = judge_read_loop(job, activity, self.activity_settings)
        testing = in_test_grace(activity, now, self.test_grace)
        why = read_loop
        if not why and not testing:
            why = self.looping(job, now)
        if not why and step == "change":
            why = "over its token limit and nothing changed: " + spent
        if not why and (moved or testing or not self.stalled(job, now)):
            return []
        if not self._stop(job, popen, now):
            return []
        if why:
            reason = "READ_LOOP" if read_loop else "LOOP"
            d.event("%s %s: %s stopped: %s" % (reason, name, agent, why))
            self.checkpoint(job, now, reason, update_task=lambda _path: self.tried(name, job, why, now))
            self.note(name, job, "failed", why, now)
            if step == "change":
                self.new_budget(name, now)
            return self._again(name, job, now, quotas, False, force_hard=True)
        d.event("STALL %s: %s made no progress since %s; stopped" % (name, agent, job.get("work_progress_at")))
        self.checkpoint(job, now, "STALL")
        return self._again(name, job, now, quotas, job.get("work") != job.get("start_work"))

    @staticmethod
    def _round_usage(job):
        from .jobs import parse_token_usage

        return parse_token_usage(job.get("agent", ""), log_path=job.get("log"), since=job.get("started_at"),
                                 log_offset=job.get("log_offset", 0), err_offset=job.get("err_offset", 0))

    def _record_round_usage(self, job, rc, now):
        from .jobs import record_run_usage

        usage = self._round_usage(job)
        record_run_usage(self.usage_path, dict(job, rc=rc), usage, now=now)
        job["last_usage"] = usage
        rec = self.d.state.get("token_budget", {}).get(job.get("task")) or {}
        if rec.get("unpriced"):                              # the round is over: its cost is known now, or never will be
            spent = TB.total(TB.read_rows(self.usage_path), self.budget, job["task"], rec.get("since", ""))
            rec.update(moved_at=spent["units"], unpriced=False)

    def _how_it_ended(self, job, rc):
        """(worked, output, kind) of a round that is over."""
        # New documented findings and acceptance evidence count, not only code.
        worked = self.work_signature(job) != job.get("start_work")
        log = _tail(job.get("log"), offset=job.get("log_offset", 0))
        err = _tail("%s.err" % job.get("log"), offset=job.get("err_offset", 0))
        output = err + "\n" + (log if rc not in (0, None) else log[-1200:])
        return worked, output, self.d.failover.classify(job["agent"], rc, output)

    def _same_error(self, name, job, rc, worked, kind, now):
        """Count the rounds that end with one and the same error; True, and a failed try, when that is too often."""
        if kind == "limit":
            return False
        err = _tail("%s.err" % job.get("log"), offset=job.get("err_offset", 0))
        lines = [ln.strip() for ln in err.splitlines() if ln.strip()]
        error = lines[-1] if (rc not in (0, None) or (rc is None and not worked)) and lines else ""
        previous = self._last_errors.pop(name, None)
        if error:
            self._last_errors[name] = error
        job["error_kind"] = kind if kind in ("error", "transient") else ""
        job["same_error"] = int(job.get("same_error") or 0) + 1 if error and error == previous else 1
        if not error or job["same_error"] < self.max_same_error or kind == "transient":
            return False
        self.d.event("SAME_ERROR %s: %s failed the same way %d times" % (name, job["agent"], job["same_error"]))
        self.tried(name, job, "%d times the same error" % job["same_error"], now)
        return True

    def _check_ended(self, name, job, rc, now, quotas):
        d, agent = self.d, job["agent"]
        d._procs.pop(name, None)
        job["activity"] = observe_job(job, now=now)
        drop_cached_job(job)
        jobs = d.state["auto_jobs"]
        path = Path(job.get("cwd") or d.repo_root) / "handoff" / "tasks" / (name + ".md")
        task = self._task(name, job)
        if self._hold_waiting(name, job, task, now, ended=True):
            self._record_round_usage(job, rc, now)
            return []
        if rc == BUSY_CODE or (rc is None and BUSY_MSG in _tail("%s.err" % job.get("log"), offset=job.get("err_offset", 0))):
            if job.get("pending_send"):
                return self._start_next(name, job, agent, now, quotas, "TAKEOVER")
            jobs.pop(name, None)
            d._requeue_task(path, agent, "waiting for heavy Codex slot", now, tier=job.get("tier"))
            d.event("AUTO_DEFER %s: %s (heavy Codex slot busy)" % (name, agent))
            return []
        self._record_round_usage(job, rc, now)
        branch = job.get("branch", "")
        if d._cloud_delivery and branch in d._open_prs:
            if task and task.f.get("Queue") == "paused":
                jobs.pop(name, None)
                return []
            worked, output, kind = self._how_it_ended(job, rc)
            if kind == "limit":
                d.failover.record_outcome(agent, name, rc, output, now, tier=job.get("tier"))
                d.event("LIMIT_HIT %s: %s" % (name, agent))
                self.checkpoint(job, now, "LIMIT_HIT")
            elif d.pr_needs_repair(dict(d._open_prs[branch], isDraft=False)):     # it was sent to repair this pull request
                self._same_error(name, job, rc, worked and path.is_file(), kind, now)   # removing its task file is no work
            if job.get("pending_send") and path.is_file():
                if kind != "limit":
                    self.checkpoint(job, now, "TAKEOVER")
                return self._start_next(name, job, agent, now, quotas, "TAKEOVER")
            job.update(awaiting_merge=True, pid=None)
            return self._follow_merge(name, job, now, quotas)
        if not path.is_file():
            if d.job_merged(job):
                jobs.pop(name, None)
                self.note(name, job, "worked", "merged", now)
                self.budget_done(name, now)
                d.event("AUTO_DONE %s (%s): merged branch verified" % (name, agent))
                return []
            d.event("MISSING_TASK %s: task removed without merged proof; attempting recovery" % name)
            kind = self._how_it_ended(job, rc)[2]       # a removed file is no way around the count, and no progress
            self._same_error(name, job, rc, False, kind, now)
            job.update(awaiting_merge=True, pid=None)
            return self._follow_merge(name, job, now, quotas)
        task = L.Task(name, path.read_text(encoding="utf-8"))
        proven = d.is_done(task, {"source": "worktree", "branch": job.get("branch", "")}) or (not d._cloud_delivery and self.pushed_done(task, job))
        # an idle job may find that there is nothing to do: done and pushed, with no pull request
        if proven or (job.get("one_shot") and self.pushed_done(task, job)):
            jobs.pop(name, None)
            d.failover.record_success(agent, name)
            if proven:
                self.note(name, job, "worked", "done and on origin", now)
            else:
                OS.found_nothing(self, job, now)
            self.budget_done(name, now)
            d.event("AUTO_DONE %s (%s)" % (name, agent))
            return []
        if task.f.get("Queue") == "paused":
            jobs.pop(name, None)
            d.event("PAUSED %s: explicit user pause" % name)
            return []
        worked, output, kind = self._how_it_ended(job, rc)
        res = d.failover.record_outcome(agent, name, rc, output, now, tier=job.get("tier"),
                                        is_available_fn=lambda a, t: self._free(a, job, t, quotas))
        if job.get("one_shot"):
            why, failed = OS.over(self, name, job, now)
            return OS.end(self, name, job, now, why or "its round ended without a finished result", failed)
        if kind == "limit":
            d.event("LIMIT_HIT %s: %s" % (name, agent))
            self.checkpoint(job, now, "LIMIT_HIT")
            return self._start_next(name, job, res.get("next_agent") or agent, now, quotas, "FAILOVER")
        if job.get("pending_send"):
            self.checkpoint(job, now, "TAKEOVER")
            return self._start_next(name, job, agent, now, quotas, "TAKEOVER")
        repeated = self._same_error(name, job, rc, worked, kind, now)
        if repeated:
            res, worked = None, False
        elif kind != "transient":
            step, spent = self.budget_step(name, job, now, running=False)
            if step == "fold":
                return self.fold(name, job, now, spent)
            if step == "change":
                d.event("LOOP %s: %s: over its token limit and nothing changed: %s" % (name, agent, spent))
                self.tried(name, job, "over its token limit and nothing changed: " + spent, now)
                self.note(name, job, "failed", "over its token limit and nothing changed: " + spent, now)
                self.new_budget(name, now)
                worked, repeated = False, True
        self.checkpoint(job, now, "EXIT")
        return self._again(name, job, now, quotas, worked, res, force_hard=repeated)

    def _again(self, name, job, now, quotas, worked, res=None, force_hard=False):
        """Continue work; distinguish a weak approach/tier from provider outage."""
        job["rounds"] = int(job.get("rounds") or 0) + 1
        job["strikes"] = 0 if worked else int(job.get("strikes") or 0) + 1
        agent = job["agent"]
        retry = bool(res and res.get("action") == "retry")
        transient = bool(res and res.get("kind") == "transient")
        old_tier = job.get("tier") or self.d.registry.default_tier
        if transient:
            # Network/server failures do not consume the reasoning recovery budget.
            job["strikes"] = 0
            if retry:
                return self._start_next(name, job, agent, now, quotas, "RETRY")
            return self._start_next(name, job, res.get("next_agent") or agent, now, quotas, "FAILOVER")
        upgraded = False
        if not worked and not transient:
            next_tier = ({"simple": "hard", "normal": "hard", "hard": "architect"}.get(old_tier, old_tier) if force_hard else {"simple": "normal", "normal": "hard", "hard": "architect"}.get(old_tier, old_tier))
            if next_tier in self.d.registry.tiers and next_tier != old_tier:
                job["tier"] = next_tier
                job.pop("hard_failed", None)
                upgraded = True
                self.d.event("ESCALATE %s: %s %s -> %s; change approach" % (name, agent, old_tier, next_tier))
        if worked:
            job.pop("hard_failed", None)
        elif old_tier in ("hard", "architect") and not upgraded:
            hard_failed = job.setdefault("hard_failed", [])
            if agent not in hard_failed:
                hard_failed.append(agent)
        # A round budget is a diagnostic checkpoint; progress may continue.
        if self.max_rounds and job["rounds"] > self.max_rounds and not worked:
            self.d.event("REPLAN %s: diagnostic round checkpoint; assess remaining methods" % name)
        if job["strikes"] >= self.max_no_progress and not upgraded:
            # Remaining eligible architect workers get a materially different attempt.
            # Exhausted reasoning attempts and temporarily unavailable capacity differ.
            path = Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (name + ".md")
            fields = L.Task(name, path.read_text(encoding="utf-8")).f if path.is_file() else {}
            remaining = self.untried_providers(job, fields)
            if job.get("tier") in ("hard", "architect") and remaining:
                job["untried_only"] = True
                return self._start_next(name, job, remaining[0], now, quotas, "RESCUE")
            return self._give_up(name, job, now)
        if worked and not retry and not (res and res.get("paused")):
            return self._start_next(name, job, agent, now, quotas, "RESEND")
        if upgraded:
            target = self._other(job, now, quotas) if force_hard else agent
            return self._start_next(name, job, target, now, quotas, "ESCALATE")
        target = agent if retry else self._other(job, now, quotas)
        if target == agent and job["strikes"] > 1:   # the first retry is at once; do not spin after that
            wait = self.backoff_seconds * 2 ** (job["strikes"] - 2)
            path = Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (name + ".md")
            self.d._requeue_task(path, agent, "backoff", now, tier=job.get("tier"))
            job.update(waiting=True, pid=None, next=agent, not_before=_iso(now + dt.timedelta(seconds=wait)))
            self.d.event("BACKOFF %s: %s again in %ds" % (name, agent, wait))
            return []
        return self._start_next(name, job, target, now, quotas, "RETRY" if retry else "FAILOVER")

    def _give_up(self, name, job, now):
        self.d.state["auto_jobs"].pop(name, None)
        attempted = ", ".join(job.get("hard_failed") or ()) or "recorded attempts"
        why = ("ai_watch exhausted evaluated approaches after %d round(s), %d without progress; "
               "task is unfinished; attempted %s; last error: %s; review evidence and change approach before restarting"
               % (job["rounds"], job["strikes"], attempted, job.get("error_kind") or "no new progress"))
        path = Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (name + ".md")
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            task = L.Task(name, text)
            if task.f.get("Queue") == "paused" or (task.owner and self.d.registry.resolve(task.owner) != job["agent"]):
                return [("paused", name, job["agent"], job.get("tier"))]
            if self.d.registry.resolve(task.owner) == job["agent"]:
                text = L.release(text, now, done=False)
            text = L.set_field(L.set_field(text, "Queue", ""), "Queue-reason", why)
            if job.get("tier") in self.d.registry.tiers:
                text = L.set_field(text, "Tier", escalate.keep_tier(text, job["tier"]))
            path.write_bytes(text.encode("utf-8"))
        self.d.event("GIVE_UP %s: %s" % (name, why))
        return [("gave_up", name, job["agent"], job.get("tier"))]

    def _free(self, agent, job, now, quotas, quota_blocks=None):
        tier = job.get("tier")
        if not (self.d._is_ready(agent, now, quotas)
                and self.d.has_capacity(agent, now, quotas, job.get("task"), tier, check_round=False)):
            return False
        if job.get("one_shot"):   # a person's order
            return True
        blockers = self.d.round_blockers(agent, tier, (quotas or {}).get(agent), now)
        if quota_blocks is None:
            return not any(blockers)
        windows = tuple(blockers)
        if windows:
            quota_blocks[agent] = windows
        return not windows

    def _other(self, job, now, quotas, role="", wrote="", exclude=(), quota_blocks=None):
        for a in self.d.registry.prefer_order(job.get("tier"), exclude=[job["agent"], *exclude]):
            if self.d.registry.takes(a, role, wrote) and self._free(a, job, now, quotas, quota_blocks):
                return a
        return job["agent"]

    def untried_providers(self, job, fields):
        return [agent for agent in self.d.registry.prefer_order(job.get("tier"), exclude=job.get("hard_failed") or ())
                if self.d.registry.takes(agent, fields.get("Role"), fields.get("Written-by"))]

    def _start_next(self, name, job, agent, now, quotas, tag):
        d = self.d
        jobs = d.state["auto_jobs"]
        wt = Path(job.get("cwd") or d.repo_root)
        path = wt / "handoff" / "tasks" / (name + ".md")
        task = self._task(name, job)
        if self._hold_waiting(name, job, task, now):
            return []
        text, fields = (task.text, task.f) if task else ("", {})
        if fields.get("Queue") == "paused":
            jobs.pop(name, None)
            d.event("PAUSED %s: explicit user pause" % name)
            return []
        if fields.get("Owner") and job.get("conversation") and fields.get("Conversation") != job["conversation"]:
            jobs.pop(name, None)
            d.event("HANDS_OFF %s: a different attempt owns the lease" % name)
            return []
        if job.get("one_shot"):
            return OS.end(self, name, job, now, "it would have to start again (%s)" % tag.lower())
        pending = job.get("pending_send")
        if pending:
            agent, tag = pending["agent"], "TAKEOVER"
            if pending.get("tier"):
                job["tier"] = escalate.higher(job.get("tier") or d.registry.default_tier, pending["tier"])
        role, wrote = fields.get("Role", ""), fields.get("Written-by", "")
        quota_blocks = {}

        def free(candidate):
            return self._free(candidate, job, now, quotas, quota_blocks)

        tries = escalate.open_tries(text)
        if tries:
            job["tier"] = escalate.keep_tier(text, job.get("tier") or d.registry.default_tier)
            if (not job.get("untried_only")
                    and (tag not in ("RESEND", "RETRY") or len(tries) >= escalate.LIMIT)
                    and not escalate.better(text, agent, job["tier"], d.registry)):
                agent = next((a for a in d.registry.prefer_order(job["tier"])
                              if escalate.better(text, a, job["tier"], d.registry) and d.registry.takes(a, role, wrote)
                              and free(a)), agent)
        if job.get("untried_only"):
            remaining = self.untried_providers(job, fields)
            if not remaining:
                return self._give_up(name, job, now)
            agent = next((candidate for candidate in remaining if free(candidate)), remaining[0])
        elif (agent != job["agent"] and not d.registry.takes(agent, role, wrote)) or not free(agent):
            agent = self._other(job, now, quotas, role, wrote, quota_blocks=quota_blocks)
        if not path.is_file():                               # closed by somebody else while it waited
            self.budget_done(name, now, ours=False)
            jobs.pop(name, None)
            return []
        if not free(agent):
            d.report_quota_wait(name, job, quota_blocks, "candidate")
            if not job.get("waiting"):
                d._requeue_task(path, job["agent"], "wait", now, tier=job.get("tier"))
                d.event("WAIT %s: no AI is free; it starts by itself after a reset" % name)
            job.update(waiting=True, pid=None, next=agent)
            return []
        job.pop("not_before", None)
        if not d._requeue_task(path, job["agent"], tag.lower(), now, tier=job.get("tier")):
            jobs.pop(name, None)
            d.event("HANDS_OFF %s: requeue refused" % name)
            return []
        task = L.Task(name, path.read_text(encoding="utf-8"))
        if d.is_done(task):                                  # somebody else finished it: that delivery is over
            self.budget_done(name, now, ours=False)
            jobs.pop(name, None)
            return []
        old = job["agent"]
        keep = {k: job[k] for k in ("rounds", "strikes", "same_error", "error_kind", "hard_failed", "hard_rescue_used",
                                  "review", "quota_wait_reported") if k in job}
        keep["writers"] = list(dict.fromkeys((job.get("writers") or []) + [old]))
        proc = d._dispatch_task(path, task, agent, job.get("tier") or d.registry.default_tier, now, jobs, {},
                                cwd=wt, branch=job.get("branch") or task.branch, note=job.get("note", ""))
        if not proc:
            # A failed launch did not attempt the work; keep the task queued.
            job.update(waiting=True, pid=None, next=agent,
                       not_before=_iso(now + dt.timedelta(seconds=max(15, self.backoff_seconds))))
            jobs[name] = job
            return []
        jobs[name].update(keep)
        d.event("%s %s: %s -> %s" % (tag, name, old, agent))
        return [(tag.lower(), name, agent, jobs[name]["tier"])]
