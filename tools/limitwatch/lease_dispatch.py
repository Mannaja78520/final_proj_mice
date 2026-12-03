"""Lease-aware single dispatcher for handoff/tasks/*.md (user 2026-12-02).

Implements the watcher's four lease actions on top of tools/handoff_lease.py:
- DONE: verified only when Last commit is on origin (handoff_lease.on_origin).
- REASSIGN: when a task's owner goes LOST or its AI is unavailable, claim via
  create-exclusive lock + git commit/push (refused push = retain local evidence + back off),
  update the board, and dispatch the next available AI with a short prompt.
- RETURN: when the original AI is back and nobody holds a live lease, hand the
  task back the same way (never while a live lease exists).
- UNCLEAR: use an injected read-only status probe, without resuming the chat
  or editing the live owner's task. Without a probe, wait.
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
from . import brief
from .jobs import session_running  # noqa: E402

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
                 popen_fn=None, git_fn=None, session_alive_fn=None, event_fn=None,
                 reserve_conversation_fn=None, status_probe_fn=None, launch_reserved_fn=None,
                 branch_verified_fn=None, handoff_tracker_fn=None):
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
        self.reserve_conversation_fn = reserve_conversation_fn
        self.status_probe_fn = status_probe_fn
        self.launch_reserved_fn = launch_reserved_fn
        self.branch_verified_fn = branch_verified_fn or brief.remote_head_matches
        self.handoff_tracker_fn = handoff_tracker_fn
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

    def refresh_board(self, now=None):
        now = now or self.now()
        if not self.tasks_dir.exists():
            return
        tasks = [L.Task(f.stem, f.read_text(encoding="utf-8")) for f in sorted(self.tasks_dir.glob("*.md"))]
        out = self.repo_root / ".local" / "handoff_board.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        block = L.board(tasks, now, verify=self.is_done)
        out.write_bytes((block + "\n").encode("utf-8"))

    def _claim_and_push(self, path, new_owner, conversation, now,
                        expected_owner=None, expected_conversation=None, expected_branch=None):
        """Claim under a lock; retain local evidence if publication fails."""
        if path.parent.resolve() != self.tasks_dir.resolve():
            return False, "task is outside this worktree"
        lock = self.repo_root / ".local" / "handoff_locks" / (path.stem + ".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False, "lock held"
        try:
            old = path.read_text(encoding="utf-8")
            task = L.Task(path.stem, old)
            if ((expected_owner is not None and task.owner != expected_owner)
                    or (expected_conversation is not None and task.f.get("Conversation", "") != expected_conversation)
                    or (expected_branch is not None and task.branch != expected_branch)
                    or task.status != "doing"):
                return False, "task identity or status changed"
            if task.live(now):
                return False, "HANDS_OFF - live lease"
            if not self.branch_verified_fn(str(self.repo_root), task.branch):
                return False, "worktree branch, clean state or remote head not verified"
            done = self.is_done(task) if task.status == "done" else None
            code, why = task.verdict(new_owner, now, done_on_origin=done)
            if code not in ("CLAIM", "CONTINUE"):
                return False, "%s - %s" % (code, why)
            if self._git_rc("diff", "--cached", "--quiet") != 0:
                return False, "staged changes need reconciliation"
            updated = L.claim(old, new_owner, now, conversation, self.registry.lease_minutes)
            path.write_bytes(updated.encode("utf-8"))
            if self._git_rc("add", "--", str(path)) != 0:
                return False, "git add failed; local task needs reconciliation"
            if self._git_rc("commit", "-m", "claim %s for %s" % (path.stem, new_owner)) != 0:
                return False, "commit failed; local task needs reconciliation"
            if self._git_rc("push") != 0:
                return False, "push refused; local claim retained for reconciliation"
            return True, "claimed"
        finally:
            os.close(fd)
            lock.unlink(missing_ok=True)

    def _worktree_ready(self, path, task):
        try:
            return path.parent.resolve() == self.tasks_dir.resolve() and self.branch_verified_fn(str(self.repo_root), task.branch)
        except (OSError, ValueError, TypeError):
            return False

    def _conversation_idle(self, agent, conversation, task_name):
        cid = _conv_id(conversation)
        if not cid or not self.status_probe_fn:
            return False
        try:
            return self.status_probe_fn(agent, cid, task_name) == "idle"
        except Exception as e:
            self.event("WAIT %s: session status failed (%s)" % (task_name, e))
            return False

    def _try_reassign(self, path, task, owner_agent, now):
        if self.pinger.is_available(owner_agent, now) or task.live(now):
            return False
        if not self._conversation_idle(owner_agent, task.f.get("Conversation", ""), task.name):
            self.event("WAIT %s: original conversation is active or unverified" % task.name)
            return False
        candidates = [c for c in self.registry.fallback_candidates(exclude=[owner_agent])
                      if self.pinger.is_available(c, now)]
        if not candidates:
            self.event("WAIT %s: %s unavailable and no fallback AI is free" % (task.name, owner_agent))
            return False
        target = candidates[0]
        new_owner = "%s:ai-watch" % target
        if not self.reserve_conversation_fn or not self.launch_reserved_fn:
            self.event("WAIT %s: no verified conversation reservation and launcher" % task.name)
            return False
        if not self._worktree_ready(path, task):
            self.event("WAIT %s: task worktree or branch is not verified" % task.name)
            return False
        try:
            conv = self.reserve_conversation_fn(target, task)
        except Exception as e:
            self.event("WAIT %s: conversation reservation failed (%s)" % (task.name, e))
            return False
        if not isinstance(conv, str) or not conv.strip() or conv.strip().lower().endswith(" dispatch"):
            self.event("WAIT %s: conversation id unavailable" % task.name)
            return False
        ok, why = self._claim_and_push(path, new_owner, conv, now,
                                       expected_owner=task.owner,
                                       expected_conversation=task.f.get("Conversation", ""),
                                       expected_branch=task.branch)
        if not ok:
            self.event("BACKOFF %s: claim for %s failed (%s)" % (task.name, target, why))
            return False
        rec = self.state["reassigned"].setdefault(task.name, {
            "original_agent": owner_agent,
            "original_owner": task.owner,
            "original_conversation": task.f.get("Conversation", ""),
        })
        rec["current_agent"] = target
        rec["moved_at"] = _iso(now)
        rel = "handoff/tasks/%s.md" % task.name
        prompt = self.registry.prompt(
            "reassign", task=task.name, task_file=rel, agent=new_owner, head=task.last_commit or "HEAD"
        )
        if not self._conversation_idle(owner_agent, rec["original_conversation"], task.name):
            rec["launch_error"] = "original conversation active or unverified after claim"
            self.event("WAIT %s: original conversation changed; lease retained" % task.name)
            return False
        try:
            self.launch_reserved_fn(target, task.name, conv, prompt, str(self.repo_root), "reassign")
        except Exception as e:
            rec["launch_error"] = str(e)
            self.event("WAIT %s: reserved launch failed; lease retained" % task.name)
            return False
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
        current_agent = self.registry.resolve(task.owner)
        if not current_agent or not self._conversation_idle(current_agent, task.f.get("Conversation", ""), task.name):
            self.event("WAIT %s: current conversation is active or unverified" % task.name)
            return False
        new_owner = rec.get("original_owner") or ("%s:ai-watch" % orig)
        conv = rec.get("original_conversation", "")
        if not self.launch_reserved_fn or not self._conversation_idle(orig, conv, task.name):
            self.event("WAIT %s: original conversation is active or unverified" % task.name)
            return False
        if not self._worktree_ready(path, task):
            self.event("WAIT %s: task worktree or branch is not verified" % task.name)
            return False
        ok, why = self._claim_and_push(path, new_owner, conv, now,
                                       expected_owner=task.owner,
                                       expected_conversation=task.f.get("Conversation", ""),
                                       expected_branch=task.branch)
        if not ok:
            self.event("BACKOFF RETURN %s -> %s (%s)" % (task.name, orig, why))
            return False
        rel = "handoff/tasks/%s.md" % task.name
        prompt = self.registry.prompt(
            "return", task=task.name, task_file=rel, agent=new_owner, head=task.last_commit or "HEAD"
        )
        if (not self._conversation_idle(orig, conv, task.name)
                or not self._conversation_idle(current_agent, task.f.get("Conversation", ""), task.name)):
            rec["launch_error"] = "conversation active or unverified after claim"
            self.event("WAIT %s: conversation changed; lease retained" % task.name)
            return False
        try:
            self.launch_reserved_fn(orig, task.name, conv, prompt, str(self.repo_root), "return")
        except Exception as e:
            rec["launch_error"] = str(e)
            self.event("WAIT %s: reserved return failed; lease retained" % task.name)
            return False
        self.state["reassigned"].pop(task.name, None)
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
        # Never resume an active conversation just to ask for status, and do
        # not write into its owner's task. A read-only probe may be injected.
        if not self.status_probe_fn:
            return False
        try:
            answer = self.status_probe_fn(owner_agent, cid, task.name)
        except Exception as e:
            self.event("UNCLEAR %s: read-only status failed: %s" % (task.name, e))
            return False
        if not answer:
            return False
        self.state["status_asked"][task.name] = _iso(now)
        self.event("UNCLEAR %s: read-only status for %s (%s): %s" %
                   (task.name, owner_agent, cid, str(answer)[:240]))
        return True
