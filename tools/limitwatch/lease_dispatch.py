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
import escalate  # noqa: E402
import handoff_lease as L  # noqa: E402
import plan_gate  # noqa: E402
import task_route  # noqa: E402
from . import one_shot, owner_proof, share  # noqa: E402
from . import token_budget as TB  # noqa: E402
from .activity import capture_pre_launch  # noqa: E402
from .calibration import QuotaCalibrator  # noqa: E402
from .completion import CompletionTracker  # noqa: E402
from .direct_gate import PASS_ENV, heavy_busy, one_at_a_time, pass_for  # noqa: E402
from .failover import FailoverPolicy  # noqa: E402
from .jobs import NO_WINDOW, pid_alive, session_running  # noqa: E402
from .late_challenge import LateChallenge  # noqa: E402
from .pinger import _resolve_exe  # noqa: E402
from .roles import Roles  # noqa: E402
from .worktrees import branch_known, ensure_worktree, is_git_repo, is_protected_branch, main_worktree  # noqa: E402

UTC = dt.timezone.utc
STARTS = ("reassign", "return", "fresh_resume")   # prompts that begin work; a status question never asks for a plan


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
                 quota_reader=None, failover=None, worktree_fn=None, fetch_fn=None, merged_prs_fn=None):
        self.registry = registry
        self.roles = Roles()
        self.pinger = pinger
        self._custom_git = git_fn is not None
        self.has_git = git_fn is None and is_git_repo(repo_root)
        self.repo_root = (
            main_worktree(repo_root) if (not self._custom_git and is_git_repo(repo_root)) else Path(repo_root)
        )
        self.tasks_dir = self.repo_root / "handoff" / "tasks"
        self.state = state
        self.now = now or (lambda: dt.datetime.now(UTC))
        self.popen_fn = popen_fn or subprocess.Popen
        self.git_fn = git_fn or self._default_git
        self._made = {}                          # worktree -> branch that this run made for queued work
        self.session_alive_fn = session_alive_fn or session_running
        self.event = event_fn or (lambda msg: None)
        self.pid_alive_fn = pid_alive_fn or pid_alive
        self.quota_reader = quota_reader
        self.failover = failover or FailoverPolicy(registry, state, clock=getattr(pinger, "clock", None))
        self.worktree_fn = worktree_fn
        self.fetch_fn = fetch_fn
        self.merged_prs_fn = merged_prs_fn
        self._merged_branches = set()
        self._merged_when = {}
        self._merged_prs = {}
        self._merged_files = None
        self._merged_oids = set()
        self._open_prs = {}
        self._cloud_delivery = False
        self._unsure_reason = ""
        self._procs = {}
        self.state.setdefault("auto_jobs", {})
        self.state.setdefault("reassigned", {})
        self.state.setdefault("status_asked", {})
        self.completion = CompletionTracker(self)
        self.late = LateChallenge(self)
        self._quotas = None
        self._round = (None, {}, {})     # one pass: (now, usual round per AI, percent already handed out)
        self._oversized_rounds = {}
        self._capacity_entries = []

    def _default_git(self, *args, cwd=None):
        p = subprocess.run(["git"] + list(args), cwd=str(cwd or self.repo_root), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode, p.stdout, p.stderr

    def _git_rc(self, *args, cwd=None):
        res = self.git_fn(*args) if self._custom_git else self._default_git(*args, cwd=cwd)
        return res[0] if isinstance(res, tuple) else int(res)

    def is_done(self, task, copy=None):
        """DONE when Status: done is on origin (commit or main file), or the task's branch/PR is merged."""
        if task.branch in self._open_prs:
            return False
        if task.status == "done":
            if copy is not None and (copy.get("source") == "main" or copy.get("on_main")):
                return True
            report_role = task.f.get("Role") in ("explorer", "qa-runner", "reviewer", "planner")
            if (not self._cloud_delivery or report_role) and L.on_origin(task.last_commit, task.branch, git=self._git_rc):
                return True
        branches = {b for b in (task.branch, (copy or {}).get("branch", "")) if b and not is_protected_branch(b)}
        if self._cloud_delivery:
            import handoff_live as HL
            evidence = dict(copy or {}, text=task.text)
            if HL.merged_task(task, evidence, self._merged_when, self._merged_files):
                return True
            # A task updated after its historical merge is new work.
            branches -= set(self._merged_when)
        elif branches & self._merged_branches:
            return True
        if not self._custom_git and is_git_repo(self.repo_root) and branches:
            import handoff_live as HL
            if any(HL.branch_merged_in_git(self.repo_root, b) for b in branches):
                return True
        return False

    def job_checkout_head(self, job):
        if not self.has_git or not job.get("cwd"):
            return ""
        try:
            rc, tip, _ = self._default_git("rev-parse", "HEAD", cwd=job["cwd"])
        except OSError:
            return ""
        return tip.strip() if rc == 0 else ""

    def job_merged(self, job):
        """Verify the tracked PR and exact head before clearing a managed run."""
        branch = job.get("branch", "")
        if self._cloud_delivery:
            import handoff_live as HL
            number = job.get("pr_number")
            pr = self._merged_prs.get(number, {})
            head = job.get("pr_head")
            has_checkout = bool(self.has_git and job.get("cwd") and Path(job["cwd"]).exists())
            tip = self.job_checkout_head(job) if has_checkout else ""
            if (not number or (pr and pr.get("headRefOid") != head)) and tip:
                try:
                    started = _t(job.get("started_at") or job.get("at"))
                except (TypeError, ValueError):
                    started = None
                if started and started.tzinfo:
                    candidates = [pr] if pr else ([] if number else self._merged_prs.values())
                    matches = [p for p in candidates if p["headRefName"] == branch
                               and p["headRefOid"] == tip
                               and _t(p["mergedAt"].replace("Z", "+00:00")) >= started]
                    if len(matches) == 1:
                        pr, head = matches[0], tip
            tip_ok = (not has_checkout) or (bool(tip) and pr.get("headRefOid") == tip)
            if pr and (pr["headRefOid"] != head or not tip_ok) and job.get("unverified_pr_head") != pr["headRefOid"]:
                job["unverified_pr_head"] = pr["headRefOid"]
                self.event("PR_MERGE_UNVERIFIED #%s: merged head %s differs from tracked head %s"
                           % (number, pr["headRefOid"], tip or head))
            return bool(HL.merge_proof(pr) and pr["headRefName"] == branch
                        and pr["headRefOid"] == head and tip_ok)
        if branch in self._open_prs:
            return False
        if not self._cloud_delivery and branch in self._merged_branches:
            return True
        if self.has_git:
            import handoff_live as HL
            return HL.branch_merged_in_git(self.repo_root, branch)
        return False

    def discover_tasks(self, now=None, do_fetch=False):
        """Return [(name, Task, copy)] across all branches and worktrees (or local tasks_dir in non-git tests)."""
        now = now or self.now()
        self._unsure_reason = ""
        if not self._custom_git and is_git_repo(self.repo_root):
            import handoff_live as HL
            if do_fetch:
                fetch_err = (self.fetch_fn or HL.fetch)(self.repo_root) or ""
                if fetch_err:
                    self._unsure_reason = "git fetch failed: %s" % fetch_err
            repo = HL.origin_slug(self.repo_root)
            self._cloud_delivery = bool(repo and not self.merged_prs_fn)
            self._open_prs = {}
            self._merged_when = {}
            self._merged_prs = {}
            self._merged_files = None
            if self._cloud_delivery:
                data, gh_err = HL.github(self.repo_root, [repo])
                record = data.get(repo) or {}
                if not record and not gh_err:
                    gh_err = "GitHub repo not read"
                merged = (record.get("merged") or {}).get("nodes") or []
                self._merged_prs = {pr["number"]: pr for pr in merged if HL.merge_proof(pr)}
                opened = list((record.get("open") or {}).get("nodes") or [])
                seen = self._merged_prs.keys() | {pr["number"] for pr in opened}
                missing = {job.get("pr_number") for job in self.state["auto_jobs"].values()} - seen - {None}
                if missing and not gh_err:
                    exact, exact_err = HL.cloud_github(self.repo_root, [{"repo": repo, "pr": n} for n in sorted(missing)])
                    if exact_err:
                        self.event("PR_LOOKUP_ERROR %s: %s" % (sorted(missing), exact_err))
                    self._merged_prs.update((pr["number"], pr) for pr in exact.values() if pr and HL.merge_proof(pr))
                    opened.extend(pr for pr in exact.values() if pr and pr.get("state") == "OPEN")
                    closed = {pr["number"] for pr in exact.values() if pr and pr.get("state") == "CLOSED"}
                    for name, job in self.state["auto_jobs"].items():
                        if job.get("pr_number") in closed and job.get("closed_pr") != job["pr_number"]:
                            job["closed_pr"] = job["pr_number"]
                            self.event("PR_CLOSED_UNMERGED %s: #%s remains pending" % (name, job["pr_number"]))
                self._open_prs = {n["headRefName"]: n for n in opened if n.get("headRefName")
                                  and n.get("baseRefName") == "main" and n.get("isCrossRepository") is False}
                record = dict(record, merged={"nodes": list(self._merged_prs.values())}, open={"nodes": opened})
                self._merged_when = HL._merged_at(record)
                self._merged_branches = set(self._merged_when)
                self._merged_oids = {n["headRefOid"] for n in self._merged_prs.values()}
                self._merged_branches.difference_update(self._open_prs)
                self._note_closed_drafts((record.get("closed") or {}).get("nodes") or [])
            else:
                m_branches, m_oids, gh_err = (self.merged_prs_fn or HL.merged_prs)(self.repo_root)
                self._merged_branches = set(m_branches or ())
                self._merged_oids = set(m_oids or ())
            if gh_err and not self._unsure_reason:
                self._unsure_reason = "GitHub merged PRs unread: %s" % gh_err
            branches = HL.refs(self.repo_root, now, merged_heads=self._merged_oids)
            all_copies = HL.task_copies(self.repo_root, now, branches)
            if self._cloud_delivery:
                self._merged_files = HL.merged_files(self.repo_root, all_copies, record)
            found = []
            for name, copies in sorted(all_copies.items()):
                copy, unsure = HL.resolve_copy(name, copies)
                task = L.Task(name, copy["text"])
                if self._cloud_delivery and HL.merged_task(task, copy, self._merged_when) and not self.is_done(task, copy):
                    unsure = "published task copy differs from the merge or is unavailable"
                if unsure:
                    copy = dict(copy, unsure=unsure)
                found.append((name, task, copy))
            return found
        if not self.tasks_dir.exists():
            return []
        found = []
        for path in sorted(self.tasks_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            task = L.Task(path.stem, text)
            copy = {"text": text, "source": "local", "branch": task.branch,
                    "path": str(path), "worktree": str(self.repo_root)}
            found.append((path.stem, task, copy))
        return found

    @staticmethod
    def _never_started(task):
        """Queued work with no owner and no commit yet: its branch may be made now. A task that has commits
        but lost its branch stays an error, so nobody restarts it from nothing."""
        return (task.f.get("Queue", "").strip().lower() == "auto" and not task.owner
                and task.status == "doing" and not task.f.get("Last commit", "").strip(" -"))

    def _resolve_task_target(self, task, copy, create=False):
        """Return (worktree_path, task_path, branch) for a job, creating a worktree if needed; never main.

        Only a real start passes `create`: it may make the branch of a queued task that never started."""
        branch = (task.branch or "").strip() or (copy.get("branch") or "").strip()
        if is_protected_branch(branch):
            self.event("SKIP_MAIN %s: refusing to run job on %s" % (task.name, branch or "main"))
            return None, None, branch
        if not self._custom_git and is_git_repo(self.repo_root):
            made = (create and bool(copy.get("text")) and self._never_started(task)
                    and not branch_known(self.repo_root, branch))
            if self.worktree_fn:
                wt_path, err = self.worktree_fn(self.repo_root, branch)
            else:
                wt_path, err = ensure_worktree(self.repo_root, branch, start="origin/main" if made else None)
            if err or not wt_path:
                self.event("WORKTREE_ERROR %s (%s): %s" % (task.name, branch, err or "unknown"))
                return None, None, branch
            wt_path = Path(wt_path)
            task_path = wt_path / "handoff" / "tasks" / (task.name + ".md")
            if made:
                self._made[str(wt_path)] = branch
                # main may hold no copy of the queued file, or an older one
                task_path.parent.mkdir(parents=True, exist_ok=True)
                task_path.write_bytes(copy["text"].replace("\r\n", "\n").encode("utf-8"))
            if not task_path.is_file():
                self.event("WORKTREE_ERROR %s (%s): task file missing in %s" % (task.name, branch, wt_path))
                return None, None, branch
            return wt_path, task_path, branch
        task_path = Path(copy["path"]) if copy.get("path") else (self.tasks_dir / (task.name + ".md"))
        wt_path = Path(copy["worktree"]) if copy.get("worktree") else self.repo_root
        return wt_path, task_path, branch

    def _undo_start(self, wt_path, path):
        """The first claim of a branch we just made failed: remove both, so the next try starts from the queued text.
        Only when they hold nothing but that text."""
        branch = self._made.pop(str(wt_path), None)
        if not branch:
            return
        rc, ahead, _ = self._default_git("rev-list", "--count", "origin/main..HEAD", cwd=wt_path)
        rc2, dirty, _ = self._default_git("status", "--porcelain", "--untracked-files=all", cwd=wt_path)
        if rc or rc2 or ahead.strip() != "0" or any(not x.endswith("/" + path.name) for x in dirty.splitlines()):
            return
        self._default_git("worktree", "remove", "--force", str(wt_path), cwd=self.repo_root)
        self._default_git("branch", "-D", branch, cwd=self.repo_root)

    def tick(self, now=None, observe_only=False):
        now = now or self.now()
        entries = self.discover_tasks(now, do_fetch=True)
        self._capacity_entries = entries
        self._quotas = self.quota_reader.read_all(now) if self.quota_reader else None
        if observe_only:
            self.state["baseline_at"] = _iso(now)
            self.state["seen_tasks"] = {
                name: {
                    "owner": task.owner,
                    "status": task.status,
                    "lease": task.f.get("Lease-until", ""),
                    "updated": task.f.get("Updated", ""),
                    "branch": task.branch,
                }
                for name, task, _ in entries
            }
            self.event("BASELINE %d task(s) recorded; no reassign on first start" % len(entries))
            self.refresh_board(now, entries=entries)
            return []
        if self._unsure_reason:
            self.event("UNSURE skip tick: %s" % self._unsure_reason)
            return []
        if not entries:
            return []
        actions = []
        for _, task, copy in entries:
            if task.f.get("Queue") == "paused" or task.status == "blocked" or task.f.get("Waiting-for", "").strip().lower() == "person":
                continue
            if self.is_done(task, copy):
                self.state["reassigned"].pop(task.name, None)
                continue
            if copy.get("unsure"):
                self.event("UNSURE %s: %s (skip)" % (task.name, copy["unsure"]))
                continue
            if self.closed_by_person(task.branch) or (self.waits_for_person(task.branch) and not task.live(now)):
                self.state["reassigned"].pop(task.name, None)   # healthy draft: never handed back to any AI
                continue
            if self._try_return(task, copy, now):
                actions.append(("return", task.name))
                continue
            if not self._in_flight(task, now):
                continue
            owner_agent = self.registry.resolve(task.owner)
            if not owner_agent:
                continue
            if self._try_reassign(task, copy, owner_agent, now):
                actions.append(("reassign", task.name))
                continue
            if self._check_unclear(task, copy, owner_agent, now):
                actions.append(("unclear", task.name))
        self.refresh_board(now)
        return actions

    def _in_flight(self, task, now):
        """Only queued work, or work whose lease ended recently, may be handed on. The watcher now starts by
        itself, and old unfinished task files must not all wake up (and spend quota) the first time it runs."""
        if task.status == "blocked" or task.f.get("Waiting-for", "").strip().lower() == "person":
            return False
        if "One-shot" in task.f:
            return False             # one fixed AI, one round: never handed on, never resumed
        if task.f.get("Queue", "").strip().lower() == "auto":
            return True
        if task.f.get("Kind", "").strip().lower() == "rules":
            return False             # rule work is only ever sent by hand
        end = task.lease_end()
        hours = self.registry.reassign_max_age_hours
        return end is not None and now - end.astimezone() <= dt.timedelta(hours=hours)

    def refresh_board(self, now=None, entries=None):
        now = now or self.now()
        entries = entries if entries is not None else self.discover_tasks(now)
        if not entries and not self.tasks_dir.exists():
            return
        by_name = {name: copy for name, _, copy in entries}
        tasks = [task for _, task, _ in entries]
        out = self.repo_root / ".local" / "handoff_board.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        block = L.board(tasks, now, verify=lambda t: self.is_done(t, by_name.get(t.name)))
        out.write_bytes((block + "\n").encode("utf-8"))

    def _queued_copy(self, path, local, authoritative, now, cwd):
        """Use a newer released task copy only if the target task file is clean."""
        if (not authoritative or authoritative.name != local.name or authoritative.branch != local.branch
                or authoritative.owner or authoritative.status != "doing"
                or authoritative.f.get("Queue") != "auto" or local.live(now)):
            return local
        old = L.parse_stamp(local.f.get("Updated", ""))
        new = L.parse_stamp(authoritative.f.get("Updated", ""))
        if not old or not new or new <= old or self._custom_git:
            return local
        rc, dirty, _ = self._default_git("status", "--porcelain", "--", str(path), cwd=cwd)
        if rc or dirty.strip():
            self.event("HANDS_OFF %s: target task file has uncommitted edits" % local.name)
            return local
        return authoritative

    def _refuse(self, cwd, path, why):
        """A claim that did not happen: a branch made for it goes away again."""
        self._undo_start(cwd, path)
        return False, why

    def _claim_and_push(self, path, new_owner, conversation, now, force_release_limited=False, cwd=None, tier=None, authoritative=None):
        """handoff.py claim --push semantics: create-exclusive lock + push; refused push rolls back."""
        local = L.Task(path.stem, path.read_text(encoding="utf-8"))
        task = self._queued_copy(path, local, authoritative, now, cwd)
        if task.owner and not self.owner_stopped(task, task.owner, self._quotas, now):
            return self._refuse(cwd, path, "owner termination is unverified")
        done = self.is_done(task) if task.status == "done" else None
        if done:
            return self._refuse(cwd, path, "already done on origin")
        if not force_release_limited:
            code, why = task.verdict(new_owner, now, done_on_origin=done)
            if code not in ("CLAIM", "CONTINUE"):
                return self._refuse(cwd, path, "%s - %s" % (code, why))
        lock = self.repo_root / ".local" / "handoff_locks" / (path.stem + ".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False, "lock held"          # another program is claiming it right now: its folder stays
        try:
            old = path.read_text(encoding="utf-8")
            current = self._queued_copy(path, L.Task(path.stem, old), authoritative, now, cwd)
            if current.f.get("Queue") == "paused" or (current.owner and not self.owner_stopped(current, current.owner, self._quotas, now)):
                return self._refuse(cwd, path, "task paused or ownership changed")
            if self.is_done(current):
                return self._refuse(cwd, path, "already delivered")
            updated = L.claim(current.text, new_owner, now, conversation, self.registry.lease_minutes)
            if tier in self.registry.tiers:
                updated = L.set_field(updated, "Tier", escalate.keep_tier(updated, tier))
            if current.f.get("Kind", "project") == "project" and tier in self.registry.tiers:
                updated = L.set_field(L.set_field(updated, "Kind", "project"), "Queue", "auto")
            path.write_bytes(updated.encode("utf-8"))
            self._git_rc("add", str(path), cwd=cwd)
            if self._git_rc("commit", "-m", "claim %s for %s" % (path.stem, new_owner), "--only", "--", str(path), cwd=cwd) != 0:
                self._git_rc("reset", "HEAD", "--", str(path), cwd=cwd)
                path.write_bytes(old.encode("utf-8"))
                return self._refuse(cwd, path, "commit failed")
            if self._git_rc("push", "-u", "origin", "HEAD", cwd=cwd) != 0:
                self._git_rc("reset", "--soft", "HEAD~1", cwd=cwd)
                self._git_rc("reset", "HEAD", "--", str(path), cwd=cwd)
                path.write_bytes(old.encode("utf-8"))
                return self._refuse(cwd, path, "push refused")
            self._made.pop(str(cwd), None)       # it is a started task now, never undone
            return True, "claimed"
        finally:
            os.close(fd)
            lock.unlink(missing_ok=True)

    def log_path(self, agent_id, task_name):
        return str(self.repo_root / ".local" / "ai_watch" / ("%s-%s.log" % (agent_id, task_name)))

    def _launch(self, agent_id, task_name, prompt, section="dispatch", cwd=None, attempt_start=None, **extra):
        if not self.registry.enabled(agent_id):
            raise PermissionError("%s is disabled by the user" % agent_id)
        job_cwd = str(cwd or self.repo_root)
        log = self.log_path(agent_id, task_name)
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        argv = self.registry.format_argv(
            agent_id, section,
            cwd=job_cwd, log=log, prompt=prompt, **extra,
        )
        rule = self.registry.prompt("unattended")
        if rule and prompt in argv and section != "review":       # a reviewer reads once and answers
            argv[argv.index(prompt)] = "%s %s" % (prompt, rule)
        if self.popen_fn is subprocess.Popen and argv:
            exe = _resolve_exe(argv[0])
            if not exe:
                raise FileNotFoundError("%s is not on PATH or in ~/.local/bin" % argv[0])
            argv = [exe] + argv[1:]
        from drive_root_guard import managed_env
        kwargs = {
            "cwd": job_cwd,
            "env": managed_env(job_cwd),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        kwargs["env"][PASS_ENV] = pass_for(task_name, agent_id)      # this launch already holds the lease
        if attempt_start:
            kwargs["env"]["MICE_AI_ATTEMPT_STARTED_AT"] = attempt_start
        if os.name == "nt":
            kwargs["creationflags"] = NO_WINDOW
        if log in argv:                  # a wrapper tool writes the log itself
            return self.popen_fn(argv, **kwargs)
        with open(log, "wb") as out, open(log + ".err", "wb") as err:
            kwargs.update(stdout=out, stderr=err)
            return self.popen_fn(argv, **kwargs)

    def _can_reassign_live(self, task, owner_agent, now):
        """A live lease is only taken over when the owner AI is confirmed usage-limited and has not updated since."""
        lim = _t((self.state.get("limited") or {}).get(owner_agent))
        if not (lim and lim > now):
            return False
        updated = L.parse_stamp(task.f.get("Updated", ""))
        last_ping = _t(((self.state.get("availability") or {}).get(owner_agent) or {}).get("last_ping"))
        if updated and last_ping and updated > last_ping:
            return False
        return True

    def _out_of_quota(self, task, agent, now):
        """Quota read just now is under min_left and the task file has been still for stall_minutes."""
        q = (self._quotas or {}).get(agent)
        if not q or not q.is_low(self.registry.min_left_percent, now):
            return False
        if not q.observed_at or now - q.observed_at > dt.timedelta(minutes=30):
            return False
        updated = L.parse_stamp(task.f.get("Updated", ""))
        return bool(updated and now - updated >= dt.timedelta(minutes=self.completion.stall_minutes))

    def _busy(self, name):
        job = self.state["auto_jobs"].get(name)
        if job and job.get("after"):
            return True
        return bool(job) and bool(job.get("waiting") or self.completion.procs.alive(job, self._procs.get(name)))

    def owner_stopped(self, task, owner, quotas, now):
        """True only when the processes behind this exact lease are proven gone (owner_proof.py).

        A quota or lease expiry alone is not process-liveness evidence. A live lease gives the
        owner time to come back, unless that AI is confirmed out of quota.
        """
        agent = self.registry.resolve(owner)
        if task.live(now) and not (self._can_reassign_live(task, agent, now) or self._out_of_quota(task, agent, now)):
            return False
        job = self.state["auto_jobs"].get(task.name)
        if job and not job.get("after"):
            return False             # the completion tracker owns this job and ends or continues it
        return owner_proof.stopped(self.repo_root, task.name, task.owner, task.f.get("Lease-until", ""))[0]

    def _try_reassign(self, task, copy, owner_agent, now):
        if self._busy(task.name) or self.closed_by_person(task.branch):
            return False             # the completion tracker owns this job, or a person closed its PR
        if task.owner and not self.owner_stopped(task, owner_agent, self._quotas, now):
            return False
        empty = self._out_of_quota(task, owner_agent, now)
        back = self.pinger.is_available(owner_agent, now) and not empty
        if task.live(now) and not empty and not self._can_reassign_live(task, owner_agent, now):
            return False
        tier = self.task_tier(task)
        if not tier or task.f.get("Queue") == "paused":
            self.event("ASSESSMENT_REQUIRED %s: assess before reassign" % task.name)
            return False
        # The process is gone. The same AI knows the task best, so it goes first when it is free.
        order = ([owner_agent] if back else []) + self.registry.fallback_candidates(exclude=[owner_agent])
        order = escalate.order(task.text, order, tier, self.registry)      # after a failed try a stronger one goes first
        candidates = [c for c in order
                      if self._is_ready(c, now, self._quotas) and self.has_capacity(c, now, self._quotas, task.name, tier)
                      and self.registry.takes(c, task.f.get("Role"), task.f.get("Written-by"))]
        if not candidates:
            self.event("WAIT %s: %s unavailable and no fallback AI is free" % (task.name, owner_agent))
            return False
        wt_path, path, _ = self._resolve_task_target(task, copy)
        if not path:
            return False
        target = candidates[0]
        new_owner = "%s:ai-watch" % target
        conv = escalate.start_id("auto", now)
        ok, why = self._claim_and_push(path, new_owner, conv, now, force_release_limited=True, cwd=wt_path, tier=tier)
        if not ok:
            self.event("BACKOFF %s: claim for %s failed (%s)" % (task.name, target, why))
            return False
        if target != owner_agent:
            rec = self.state["reassigned"].setdefault(task.name, {
                "original_agent": owner_agent,
                "original_owner": task.owner,
            })
            rec["current_agent"] = target
            rec["moved_at"] = _iso(now)
        if self._start_tracked(target, task, "reassign", wt_path, now) is None:
            return False
        self.event("REASSIGN %s: %s -> %s" % (task.name, owner_agent, target))
        return True

    def _try_return(self, task, copy, now):
        rec = self.state["reassigned"].get(task.name)
        if not rec:
            return False
        orig = rec["original_agent"]
        if not self.task_tier(task) or task.f.get("Queue") == "paused":
            return False
        if (self._busy(task.name) or not self._is_ready(orig, now, self._quotas)
                or not self.has_capacity(orig, now, self._quotas, task.name, self.task_tier(task),
                                         check_round="One-shot" not in task.f)):
            return False
        if task.live(now):
            return False  # Rule 3: never return while a live lease exists
        wt_path, path, _ = self._resolve_task_target(task, copy)
        if not path:
            return False
        new_owner = rec.get("original_owner") or ("%s:ai-watch" % orig)
        conv = "%s %s" % (self.registry.get(orig).get("cli", orig), "dispatch")
        ok, why = self._claim_and_push(path, new_owner, conv, now, force_release_limited=False, cwd=wt_path)
        if not ok:
            self.event("BACKOFF RETURN %s -> %s (%s)" % (task.name, orig, why))
            return False
        self.state["reassigned"].pop(task.name, None)
        if self._start_tracked(orig, task, "return", wt_path, now) is None:
            return False
        self.event("RETURN %s: back to %s" % (task.name, orig))
        return True

    def _check_unclear(self, task, copy, owner_agent, now):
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
        wt_path, path, _ = self._resolve_task_target(task, copy)
        if not path:
            return False
        prompt = self.registry.prompt("status_check", task=task.name)
        argv = self.registry.format_argv(owner_agent, "ask_same", conversation=cid, prompt=prompt)
        kwargs = {
            "cwd": str(wt_path),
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
        if not self.registry.fresh_resume:
            return []
        now = now or self.now()
        entries = self.discover_tasks(now, do_fetch=True)
        if self._unsure_reason or not entries:
            return []
        actions = []
        self._capacity_entries = entries
        quotas = self.quota_reader.read_all(now) if self.quota_reader else None
        for _, task, copy in entries:
            if copy.get("unsure") or self.is_done(task, copy) or task.live(now) or not self._in_flight(task, now):
                continue
            pr = self._open_prs.get(task.branch)
            if self._busy(task.name) or not self.deps_met(task, entries) or (pr and not self.pr_needs_repair(pr)) or (not pr and self.waits_for_person(task.branch)):
                continue
            if task.owner and not self.owner_stopped(task, self.registry.resolve(task.owner), quotas, now):
                continue
            if not self.task_tier(task):
                self.event("ASSESSMENT_REQUIRED %s: assess before resume" % task.name)
                continue
            wt_path, path, _ = self._resolve_task_target(task, copy)
            if not path:
                continue
            owner_agent = self.registry.resolve(task.owner)
            role, wrote = task.f.get("Role"), task.f.get("Written-by")
            tier = self.task_tier(task)
            order = ([owner_agent] if owner_agent else []) + self.registry.fallback_candidates(
                exclude=[owner_agent] if owner_agent else ())
            target = next((c for c in escalate.order(task.text, order, tier, self.registry)
                           if self.registry.takes(c, role, wrote) and self._is_ready(c, now, quotas)
                           and self.has_capacity(c, now, quotas, task.name, tier)), None)
            if not target:
                continue
            spec = self.registry.get(target) or {}
            section = "fresh_dispatch" if "fresh_dispatch" in spec else "dispatch"
            claimed, why = self._claim_and_push(path, target, escalate.start_id("resume", now), now, cwd=wt_path, tier=tier)
            if not claimed:
                self.event("RESUME_REFUSED %s: %s" % (task.name, why))
                continue
            if self._start_tracked(target, task, "fresh_resume", wt_path, now, section=section) is None:
                continue
            actions.append(("fresh_resume", task.name, target))
            self.event("FRESH_RESUME %s -> %s" % (task.name, target))
        return actions

    # ---- auto-dispatch: no human in the loop (user 2026-12-02) -------------------
    # Codex sat idle after its 21:46 reset until the user asked (cmsg ...Y4tVYKz).
    # Every tick: each AI that is available and under its max_parallel cap gets the
    # next unclaimed task (board order), on the tier its task file names. The claim
    # (lease + push) comes first, so a task is never started twice.

    def task_prompt(self, key, row, brief_cwd=None, **values):
        """The configured prompt, plus the role text and minimal review brief for reviewers."""
        prompt = self.roles.add_to(self.registry.prompt(key, **values), row)
        gate = getattr(getattr(self, "completion", None), "review", None)
        from .draft_only import is_draft_only          # its task text already says: draft, a person merges
        if gate and not is_draft_only(row.branch) and gate.wanted(self.task_tier(row), row.f.get("Role")):
            prompt = "%s %s" % (prompt, self.registry.prompt("review_hold"))
        route = task_route.for_task(row.text) if key in STARTS and row.f.get("Role") != "reviewer" else ""
        if route:
            prompt = "%s\n\n%s" % (prompt, route)
        missing = key in STARTS and plan_gate.gap(row.text)
        if missing:                      # never left waiting: the worker writes the plan, QC checks it
            prompt = "PLAN FIRST: %s. Write and commit ## Goal, ## Objections and ## Doing now before any code. %s" % (missing, prompt)
        if (row.f.get("Role") or "").strip().lower() == "reviewer":
            target_repo = brief_cwd or getattr(self, "repo_root", None)
            if target_repo:
                from .brief import build_review_brief
                task_file = values.get("task_file") or ("handoff/tasks/%s.md" % row.name)
                brief = build_review_brief(target_repo, task_file)
                if hasattr(self, "event"):
                    self.event("REVIEW_BRIEF %s: %d chars (%d files, truncated=%s)" % (
                        row.name, brief["chars"], len(brief["files"]), brief["truncated"]))
                prompt = "%s\n\n%s" % (prompt, brief["text"])
        return prompt

    def task_tier(self, task):
        tier = (task.f.get("Tier") or "").strip().lower() or self.roles.tier(task)
        tier = escalate.keep_tier(task.text, tier) if tier else tier
        return tier if tier in self.registry.tiers else None

    def _is_ready(self, agent_id, now, quotas=None):
        if not self.registry.enabled(agent_id) or not self.pinger.is_available(agent_id, now):
            return False
        if self.failover.is_paused(agent_id, now):
            return False
        if quotas is not None:
            q = quotas.get(agent_id)
            if q and (q.is_low(self.registry.min_left_percent, now) or self.completion.near_limit(agent_id, quotas, now)):
                return False
        return True

    def _read_log_tail(self, log_path):
        if not log_path:
            return ""
        try:
            return Path(log_path).read_text(encoding="utf-8", errors="replace")[-8000:]
        except OSError:
            return ""

    def _requeue_task(self, path, agent_id, reason, now, tier=None, queue="auto"):
        if not path.is_file():
            return
        text = path.read_text(encoding="utf-8")
        task = L.Task(path.stem, text)
        if task.f.get("Queue") == "paused" or (task.owner and self.registry.resolve(task.owner) != agent_id):
            return False  # do not modify explicitly paused or other-owned tasks
        if self.registry.resolve(task.owner) == agent_id:
            text = L.release(text, now, done=False)
        text = L.set_field(L.set_field(text, "Queue", queue), "Queue-reason", reason)
        if tier in self.registry.tiers:
            text = L.set_field(text, "Tier", escalate.keep_tier(text, tier))
        path.write_bytes(text.encode("utf-8"))
        return True

    def _dispatch_task(self, path, task, target, tier, now, jobs, counts, cwd=None, branch="", note=""):
        job_cwd = Path(cwd) if cwd else self.repo_root
        if not tier or task.f.get("Queue") == "paused" or not self.registry.enabled(target):
            return None
        ok, why = self._claim_and_push(path, target, escalate.start_id("auto", now), now,
                                       cwd=job_cwd, tier=tier, authoritative=task)
        if not ok:
            self.event("AUTO_SKIP %s -> %s: %s" % (task.name, target, why))
            return None
        spec = self.registry.get(target) or {}
        section = "tier_dispatch" if "tier_dispatch" in spec else "dispatch"
        log = self.log_path(target, task.name)
        try:
            prompt, attempt = self.prepare_launch(task, job_cwd, log, target, branch or task.branch, now, note=note)
            effort = self.launch_effort(target, tier, job_cwd, task.name)
            proc = self._launch(target, task.name, prompt, section=section, cwd=job_cwd, tier=tier,
                                attempt_start=attempt["started_at"], tier_effort=effort,
                                tier_model=self.registry.tier_model(target, tier))
        except OSError as e:             # the lease must not stay on a job that never ran
            self._requeue_task(path, target, "launch failed", now)
            self.failover.record_outcome(target, task.name, 127, str(e), now, tier=tier)
            self.event("LAUNCH_FAILED %s -> %s: %s" % (task.name, target, e))
            return None
        self._track(task, target, tier, proc, log, job_cwd, branch or task.branch, now, jobs, attempt, effort)
        counts[target] = counts.get(target, 0) + 1
        return proc

    def prepare_launch(self, task, cwd, log, agent, branch, now, key="fresh_resume", note=""):
        """Use the claimed checkout and capture the boundary before the process writes output."""
        path = Path(cwd) / "handoff" / "tasks" / (task.name + ".md")
        held = L.Task(task.name, path.read_text(encoding="utf-8"))
        head = task.last_commit or "HEAD"
        brief_note = ""
        if (Path(cwd) / ".git").exists():
            rc, sha, _ = self._default_git("rev-parse", "--short=12", "HEAD", cwd=cwd)
            if rc:
                raise OSError("could not identify claimed checkout HEAD")
            head = sha.strip()
            _, brief_note = self.completion.checkpoints.prepare_worktree_brief(task.name, path, cwd, branch=branch)
        prompt = self.task_prompt(key, held, task=task.name, task_file="handoff/tasks/%s.md" % task.name,
                                  board_line=L.board_line(held, now), agent=held.owner, head=head, brief_cwd=cwd)
        if agent != "codex":  # Claude and agy replace their logs; Codex appends.
            Path(log).unlink(missing_ok=True)
            Path(log + ".err").unlink(missing_ok=True)
        attempt = capture_pre_launch(cwd, log, now=now)
        attempt["conversation"] = held.f.get("Conversation", "")
        return " ".join(filter(None, (note, prompt, brief_note))), attempt

    def launch_effort_for(self, agent, tier, task):
        """Effort for a managed start: full tier effort for explicit planning roles, any prior failed try,
        or evidence-triggered escalation; otherwise the agent's first-try effort."""
        text = task.text if task else ""
        role_high = bool(task and self.roles.full_effort(task))
        saved_high = bool(task and (self.state.get("token_budget") or {}).get(task.name, {}).get("high_effort"))
        return self.registry.launch_effort(agent, tier, bool(role_high or saved_high or escalate.ever_failed(text)))

    def launch_effort(self, agent, tier, cwd, name):
        """Effort for this start, from the claimed task file: any `## Tried` line, planner role, or saved
        escalation keeps the tier's higher effort across hand-over and wake (tools/escalate.py)."""
        path = Path(cwd) / "handoff" / "tasks" / (name + ".md")
        task = L.Task(name, path.read_text(encoding="utf-8")) if path.is_file() else None
        return self.launch_effort_for(agent, tier, task)

    def _track(self, task, agent, tier, proc, log, cwd, branch, now, jobs, attempt, effort=None):
        self._procs[task.name] = proc
        model, tier_effort = self.registry.resolve_tier(agent, tier)
        job = {"task": task.name, "agent": agent, "tier": tier, "at": _iso(now),
               "requested_model": model, "requested_effort": effort or tier_effort,
               "pid": getattr(proc, "pid", None), "log": log, "cwd": str(cwd), "branch": branch}
        job.update(attempt)
        self.completion.start_record(job, now)
        jobs[task.name] = job
        self._note_holder(task.name, job)
        self.hold_round(agent, tier, now)

    def _note_holder(self, name, job):
        """Tie the lease just written to the process just launched, so its end can be proven later."""
        if not job.get("cwd"):
            return                   # no worktree, no lease to tie: the holder stays "not proven"
        path = Path(job["cwd"]) / "handoff" / "tasks" / (name + ".md")
        try:
            held = L.Task(name, path.read_text(encoding="utf-8"))
            if self.registry.resolve(held.owner) != job["agent"]:
                return               # another AI took the lease in the meantime
            owner_proof.save(self.repo_root, name, held.owner, held.f.get("Lease-until", ""), [(job.get("pid"), job.get("born"))])
        except OSError as e:
            self.event("OWNER_RECORD %s not saved: %s" % (name, e))

    def _start_tracked(self, agent, task, key, cwd, now, section="dispatch"):
        """Launch a hand-over and keep owning it until the task is done."""
        log = self.log_path(agent, task.name)
        tier = self.task_tier(task)
        # Fresh sessions and returns must honor the task tier just like new dispatches.
        spec = self.registry.get(agent) or {}
        if "tier_dispatch" in spec:
            section = "tier_dispatch"
        try:
            prompt, attempt = self.prepare_launch(task, cwd, log, agent, task.branch, now, key=key)
            effort = self.launch_effort(agent, tier, cwd, task.name)
            proc = self._launch(agent, task.name, prompt, section=section, cwd=cwd,
                                attempt_start=attempt["started_at"], tier_effort=effort,
                                tier=tier, tier_model=self.registry.tier_model(agent, tier))
        except OSError as e:
            path = Path(cwd) / "handoff" / "tasks" / (task.name + ".md")
            self._requeue_task(path, agent, "launch failed", now, tier=tier)
            self.failover.record_outcome(agent, task.name, 127, str(e), now, tier=tier)
            self.event("LAUNCH_FAILED %s -> %s: %s" % (task.name, agent, e))
            return None
        self._track(task, agent, tier, proc, log, cwd, task.branch, now, self.state["auto_jobs"], attempt, effort)
        return proc

    def running_jobs(self, entries=(), now=None, exclude=None):
        """Count active tracked jobs and other live task leases once per task."""
        now = now or self.now()
        counts = {}
        tracked = set()
        for name, job in self.state.setdefault("auto_jobs", {}).items():
            if name == exclude:
                continue
            if self.completion.procs.alive(job, self._procs.get(name)):
                counts[job["agent"]] = counts.get(job["agent"], 0) + 1
                tracked.add(name)
        for name, task, _copy in entries:
            agent = self.registry.resolve(task.owner)
            if name != exclude and name not in tracked and agent and task.status != "done" and task.live(now):
                counts[agent] = counts.get(agent, 0) + 1
        return counts

    def has_capacity(self, agent, now, quotas=None, exclude=None, tier=None, check_round=True):
        """Account once for running tracked jobs and live leases; never stop existing work."""
        active = {}
        jobs = self.state["auto_jobs"] | self.completion.incoming_jobs()
        for name, job in jobs.items():
            if name == exclude or job.get("agent") != agent:
                continue
            if self.completion.procs.alive(job, self._procs.get(name)):
                active[name] = job.get("tier")
        for name, job in jobs.items():
            review = job.get("review") or {}
            if review.get("pid") and review.get("agent") == agent and self.completion.procs.alive(review, self._procs.get(name + "-review")):
                active[name + "-review"] = "normal"
        active.update(("@late/" + name, "normal") for name in self.late.running_on(agent))
        for name, task, copy in self._capacity_entries:
            if name == exclude or name in active or self.registry.resolve(task.owner) != agent:
                continue
            # Merged work uses no AI, and `release` refuses it: its lease must not block others.
            if task.live(now) and not self.is_done(task, copy):
                active[name] = task.f.get("Tier") or self.task_tier(task)
        if one_at_a_time(agent, tier) and (
            any(one_at_a_time(agent, held) for held in active.values()) or heavy_busy(agent, tier)
        ):
            return False
        quota = (quotas or {}).get(agent)
        if check_round and not self.round_fits(agent, tier, quota, now):
            return False
        budget = self.registry.quota_parallel(agent, quota, now)
        weight = self.registry.tier_weight(tier)
        # A legacy handoff can cover several tasks and has no individual tier.
        legacy = sum(job.get("status") == "running"
                     and self.registry.resolve(job.get("provider")) == agent
                     and bool(job.get("pid") and self.pid_alive_fn(job["pid"]))
                     for job in self.state.get("jobs", []))
        load = sum(self.registry.tier_weight(current) for current in active.values())
        load += legacy * self.registry.tier_weight(None)
        # One difficult task may run alone even when the remaining budget is small.
        return (budget > 0 and len(active) + legacy < self.registry.max_parallel(agent)
                and load + weight <= max(budget, weight))

    def round_need(self, agent, tier, now):
        """{window: percent of quota one usual round takes}; empty when tokens or calibration are unknown."""
        needs = self._pass(now)[1]
        key = (agent, tier)
        if key not in needs:                   # the files are read once per AI and tier in one pass
            rows = TB.read_rows(Path(self.repo_root) / ".local" / "ai_watch" / "token_usage.jsonl")
            worker = None
            if tier in ("hard", "architect") and self.registry.model_tiers.get(agent, {}).get("planner"):
                hard = self.registry.resolve_tier(agent, "hard")
                if hard == self.registry.resolve_tier(agent, "architect"):
                    worker = hard[0]
            tokens = TB.round_tokens(rows, agent, tier, worker=worker)
            per = QuotaCalibrator(self.repo_root, now=lambda: now).tokens_per_percent(agent) if tokens else {}
            need = needs[key] = {window: tokens / one for window, one in per.items()}
            oversized = {window for window, percent in need.items() if percent + self.registry.min_left_percent > 100}
            if oversized and oversized != self._oversized_rounds.get(key):
                amounts = "/".join("%.1f%% of %s" % (p, w) for w, p in sorted(need.items()))
                self.event("QUOTA_ESTIMATE_OVERSIZED %s %s: %s; forecast plus the quota floor exceeds a full %s window"
                           % (agent, tier, amounts, "/".join(sorted(oversized))))
            if oversized:
                self._oversized_rounds[key] = oversized
            else:
                self._oversized_rounds.pop(key, None)
        return needs[key]

    def _pass(self, now):
        if self._round[0] != now:
            self._round = (now, {}, {})
        return self._round

    def round_fits(self, agent, tier, quota, now):
        """Can the quota still hold a usual round, after the rounds already started in this pass?"""
        return not any(self.round_blockers(agent, tier, quota, now))

    def round_blockers(self, agent, tier, quota, now):
        if quota is not None and tier:
            yield from share.blocking_windows(quota, self.round_need(agent, tier, now),
                                              self.registry.min_left_percent, now, held=self._pass(now)[2].get(agent))

    def report_quota_wait(self, name, state, quota_blocks, candidate):
        if not quota_blocks or state.get("quota_wait_reported"):
            return
        detail = ", ".join("%s %s needs %.1f%% plus the quota floor, %.1f%% available" % (agent, window, want, left)
                           for agent, windows in quota_blocks.items() for window, want, left in windows)
        self.event("WAIT_QUOTA %s: %s; no %s fits the current quota" % (name, detail, candidate))
        state["quota_wait_reported"] = True

    def hold_round(self, agent, tier, now):
        """A round starts: the quota reading is older than it, so count its share by hand."""
        if not tier:
            return
        held = self._pass(now)[2].setdefault(agent, {})
        for window, percent in self.round_need(agent, tier, now).items():
            held[window] = held.get(window, 0.0) + percent

    def legacy_has_capacity(self, provider, now):
        agent = self.registry.resolve(provider)
        return (not self._unsure_reason and bool(agent) and self._is_ready(agent, now, self._quotas)
                and self.has_capacity(agent, now, self._quotas))

    def check_auto_jobs(self, now=None, quotas=None):
        """Follow every dispatched job until its task is done (limitwatch/completion.py)."""
        return self.completion.check(now or self.now(), quotas)

    def deps_met(self, task, entries):
        """Every `After:` dependency must have verified delivery evidence."""
        names = [n.strip() for n in task.f.get("After", "").split(",") if n.strip()]
        by_name = {n: (t, c) for n, t, c in entries}
        for name in names:
            if name not in by_name:
                # A vanished task file is not proof; require merged branch evidence.
                if not any(b.endswith("/" + name) for b in self._merged_branches):
                    if not self.has_git:
                        return False
                    import handoff_live as HL
                    if not any(HL.branch_merged_in_git(self.repo_root, prefix + "/" + name)
                               for prefix in dict.fromkeys(("codex", "gemini", "claude", *self.registry.ids()))):
                        return False
                continue
            dep, copy = by_name[name]
            if not self.is_done(dep, copy):
                return False
            if self.has_git and not (copy.get("source") == "main" or copy.get("on_main")
                                     or dep.branch in self._merged_branches):
                import handoff_live as HL
                if not HL.branch_merged_in_git(self.repo_root, dep.branch):
                    return False
        return True

    def waits_for_person(self, branch):
        """A draft-report branch whose PR is healthy, or was closed by a person: nothing for any AI to do."""
        from .draft_only import is_draft_only
        pr = self._open_prs.get(branch)
        if self.closed_by_person(branch):
            return True
        if not (pr and is_draft_only(branch) and pr.get("isDraft") and pr.get("mergeable") == "MERGEABLE"):
            return False
        import handoff_live as HL
        commits = (pr.get("commits") or {}).get("nodes") or []
        return bool(commits) and HL.ci_state(commits[-1].get("commit"), HL.REQUIRED)[0] == "GREEN"

    def closed_by_person(self, branch):
        """A draft-report PR a person closed and has not reopened: no AI starts, resumes or takes over that job."""
        return branch not in self._open_prs and branch in self.state.get("closed_drafts", ())

    def _note_closed_drafts(self, closed):
        """A person closed a draft-report PR. Kept in state: it drops out of GitHub's newest 50 later."""
        from .draft_only import is_draft_only
        seen = set(self.state.get("closed_drafts", ()))
        seen.update(n["headRefName"] for n in closed if is_draft_only(n.get("headRefName")))
        self.state["closed_drafts"] = sorted(seen - set(self._open_prs))     # reopened: work again

    @staticmethod
    def pr_needs_repair(pr):
        """A red or conflicting open PR needs a fresh repair; pending CI waits."""
        import handoff_live as HL
        from .draft_only import is_draft_only
        commits = (pr.get("commits") or {}).get("nodes") or []
        commit = (commits[-1].get("commit") or {}) if commits else {}
        # Explicit label removal can mean a pause; do not automatically re-add it.
        return pr.get("mergeable") == "CONFLICTING" or HL.ci_state(commit)[0] == "RED" or (bool(pr.get("isDraft")) and not is_draft_only(pr.get("headRefName")))

    def _late(self, act, *args):
        try:
            act(*args)
        except (OSError, ValueError, KeyError) as e:          # a challenge is extra: it never stops the dispatch
            self.event("LATE_CHALLENGE_ERROR %s" % e)

    def auto_dispatch(self, now=None):
        if not self.registry.auto_dispatch:
            return []
        now = now or self.now()
        quotas = self.quota_reader.read_all(now) if self.quota_reader else None
        self._quotas = quotas
        self._late(self.late.reap, now)          # also when GitHub is away and this round starts nothing
        entries = self.discover_tasks(now, do_fetch=True)
        self._capacity_entries = entries
        if self._unsure_reason:
            self.event("UNSURE skip auto_dispatch: %s" % self._unsure_reason)
            return []
        actions = self.check_auto_jobs(now, quotas=quotas)
        if self._unsure_reason:
            self.event("UNSURE skip auto_dispatch: %s" % self._unsure_reason)
            return actions
        if not entries and not self.tasks_dir.exists():
            return actions
        counts = self.running_jobs(entries, now)
        jobs = self.state["auto_jobs"]
        dependents = {}
        for _, task, _ in entries:
            for dep in task.f.get("After", "").split(","):
                dep = dep.strip()
                if dep:
                    dependents[dep] = dependents.get(dep, 0) + 1
        def queue_priority(entry):
            name, task, _ = entry
            updated = L.parse_stamp(task.f.get("Updated", "")) or now
            age_hours = max(0, (now - updated).total_seconds() / 3600)
            urgency = {"urgent": 24, "normal": 0, "low": -12}.get(task.f.get("Priority"), 0)
            return (-(urgency + 12 * dependents.get(name, 0) + age_hours), name)
        for _, task, copy in sorted(entries, key=queue_priority):
            if task.f.get("Queue", "").strip().lower() != "auto":
                continue                     # only queued tasks start without a person (handoff.py queue)
            if one_shot.finished(task):
                continue
            if copy.get("unsure") or task.name in jobs or task.live(now) or task.status == "blocked" or task.f.get("Waiting-for", "").strip() or self.is_done(task, copy):
                continue
            if not self.deps_met(task, entries):
                continue
            pr = self._open_prs.get(task.branch)
            if (pr and not self.pr_needs_repair(pr)) or (not pr and self.waits_for_person(task.branch)):
                continue
            tier = self.task_tier(task)
            if not tier:
                self.event("ASSESSMENT_REQUIRED %s: missing valid Tier or Role" % task.name)
                continue
            owner = self.registry.resolve(task.owner)
            order = ([owner] if owner else []) + self.registry.prefer_order(tier, exclude=[owner] if owner else ())
            if "One-shot" in task.f:                 # that AI or nobody; an unreadable limit is no permission
                one = one_shot.parse(task.text)
                order = [one[0]] if one else []
            free = [a for a in order if self.registry.takes(a, task.f.get("Role"), task.f.get("Written-by"))
                    and self._is_ready(a, now, quotas)
                    and self.has_capacity(a, now, quotas, task.name, tier, check_round=False)]
            if not free and "One-shot" in task.f:
                one_shot.expire(self, task, copy, now)
                continue
            if not free:
                if (task.f.get("Role") or "").strip().lower() == "reviewer" and task.f.get("Written-by"):
                    # never a pass: the review waits, and a person may hand the brief to Claude Duet instead
                    self.event("NO_INDEPENDENT_REVIEW %s: no AI of another vendor than %s is free; "
                               "it waits, or send the brief to Claude Duet by hand" % (task.name, task.f.get("Written-by")))
                continue
            if "One-shot" not in task.f:             # a one-shot is a person's order for that AI
                fit = [a for a in free if self.round_fits(a, tier, (quotas or {}).get(a), now)]
                if not fit:
                    need = {agent: self.round_need(agent, tier, now) for agent in free}
                    self.event("WAIT_QUOTA %s: a usual %s round needs %s; no candidate fits the current quota" % (
                        task.name, tier, ", ".join("%s %s" % (a, "/".join(
                            "%.1f%% of %s" % (p, w) for w, p in sorted(windows.items()))) for a, windows in need.items())))
                    continue
                free = fit
                free = [a for a in free if escalate.better(task.text, a, tier, self.registry)] or free
            wt_path, path, branch = self._resolve_task_target(task, copy, create=True)
            if not path:
                continue
            target = min(free, key=lambda agent: share.rank(agent, (quotas or {}).get(agent), counts, now))
            note = ""
            if task.f.get("After") and self.has_git:      # the parts it waits for are on main now
                if self._default_git("merge", "--no-edit", "origin/main", cwd=wt_path)[0] != 0:
                    self._default_git("merge", "--abort", cwd=wt_path)
                    self.event("MERGE_CONFLICT %s: %s resolves it first" % (task.name, target))
                    note = ("origin/main does not merge cleanly into this branch. Before anything else run "
                            "git merge origin/main and resolve it, keeping the work of both sides.")
            if self._dispatch_task(path, task, target, tier, now, jobs, counts, cwd=wt_path, branch=branch, note=note):
                actions.append(("auto_dispatch", task.name, target, tier))
                self.event("AUTO_DISPATCH %s -> %s (%s)" % (task.name, target, tier))
        self._late(self.late.step, entries, now, quotas)
        return actions
