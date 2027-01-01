"""Split a long task once into small tasks, each for its own short AI session (user 2026-12-11).

    python tools/handoff.py split <task> [--dry-run] [--plan plan.json]

A hard-tier AI reads the task file and answers with a short JSON list; it edits nothing. Every part
gets its own branch from origin/main with a task file marked Queue: auto, so AI Watch starts the
independent parts side by side on different AIs. A part with `After:` waits until those are merged.
Who plans: config/ai_agents.json `plan` argv per agent, in tier_prefer "hard" order.
"""
import datetime as dt
import json
import re
import subprocess
from pathlib import Path

import handoff_lease as L
import objection

from .jobs import NO_WINDOW
from .pinger import _resolve_exe
from .worktrees import ensure_worktree

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,30}$")


def parse_plan(answer, tiers, max_parts):
    """The JSON list inside the answer, checked; raises ValueError with the reason."""
    parts, at, decoder = [], 0, json.JSONDecoder()      # object by object: AIs often drop the commas
    while (at := (answer or "").find("{", at)) >= 0:
        try:
            obj, at = decoder.raw_decode(answer, at)
        except ValueError:
            at += 1
            continue
        if "slug" in obj:
            parts.append(obj)
    if not parts or (max_parts and len(parts) > max_parts):
        raise ValueError("%d parts; allowed 1 to %d" % (len(parts), max_parts))
    seen = []
    for p in parts:
        slug, after = str(p.get("slug", "")), p.get("after") or []
        if not SLUG.match(slug) or slug in seen:
            raise ValueError("bad or repeated slug %r" % slug)
        if not (p.get("goal") and p.get("done")):
            raise ValueError("%s needs goal and done" % slug)
        if p.get("tier") not in tiers:
            raise ValueError("%s: tier must be one of %s" % (slug, ", ".join(tiers)))
        if not set(after) <= set(seen):
            raise ValueError("%s: after may only name earlier parts" % slug)
        seen.append(slug)
    return order_shared(parts)


def _paths(part):
    return [re.sub(r"^(\./)+", "", str(f).strip().replace("\\", "/")).rstrip("/").casefold() for f in part.get("files") or []]


def _overlap(a, b):
    """True when both name the same file, or one names a folder that holds the other's file."""
    return any(x and y and (x == y or x.startswith(y + "/") or y.startswith(x + "/"))
               for x in _paths(a) for y in _paths(b))


def order_shared(parts):
    """Two parts on one file may not run side by side: the later one waits for the earlier (user 2026-12-23)."""
    before = {}
    for i, part in enumerate(parts):
        after = list(part.get("after") or [])
        waits = set(after).union(*(before[a] for a in after))
        for prev in reversed(parts[:i]):                 # nearest first: it may already wait for the others
            if prev["slug"] not in waits and _overlap(prev, part):
                after.append(prev["slug"])
                waits |= {prev["slug"]} | before[prev["slug"]]
        before[part["slug"]] = waits
        if after:
            part["after"] = after
    return parts


class Planner:
    def __init__(self, registry, repo_root, run_fn=None):
        self.registry = registry
        self.repo_root = Path(repo_root)
        self.run_fn = run_fn or self._run
        cfg = registry.cfg.get("split") or {}
        self.max_parts = int(cfg.get("max_parts", 0))
        self.timeout = int(cfg.get("timeout_seconds", 600))

    def _run(self, argv, cwd):
        exe = _resolve_exe(argv[0])
        if not exe:
            return 127, "%s not found" % argv[0]
        try:
            p = subprocess.run([exe] + argv[1:], cwd=str(cwd), stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=self.timeout, creationflags=NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, str(e)
        return p.returncode, p.stdout or p.stderr

    def plan(self, task_file, agents):
        """(agent, parts) from the first AI that answers with a usable plan."""
        why = []
        for aid in agents:
            if not self.registry.enabled(aid) or "plan" not in (self.registry.get(aid) or {}):
                continue
            prompt = self.registry.prompt("split", task_file=task_file, max_parts=self.max_parts)
            # run where the task file is, so a sandboxed AI may read it and the code beside it
            rc, answer = self.run_fn(self.registry.format_argv(aid, "plan", prompt=prompt),
                                     Path(task_file).resolve().parents[2])
            try:
                if rc != 0:
                    raise ValueError("exit %s: %s" % (rc, (answer or "")[-200:]))
                return aid, parse_plan(answer, self.registry.tiers, self.max_parts)
            except ValueError as e:
                why.append("%s: %s" % (aid, e))
        raise ValueError("no AI gave a usable plan; " + "; ".join(why))

    @staticmethod
    def task_text(parent, part, name, branch, now):
        after = ", ".join("%s-%s" % (parent, a) for a in part.get("after") or [])
        files = "\n".join("- `%s`" % f for f in part.get("files") or []) or "- not named"
        return ("# %s\n\nOwner:\nConversation:\nLease-until:\nStatus: doing\nQueue: auto\nTier: %s\n%s"
                "Updated: %s\nBranch: %s\nLast commit: -\nPlan: -\n\n## Goal\n%s\n\nPart of `%s`. Done when: %s\n\n"
                "%s## Doing now\n%s\n\nChecked by: %s\n\nOnly these files:\n%s\n\n## Next\n1. %s\n"
                % (name, part["tier"], ("After: %s\n" % after) if after else "", L.stamp(now), branch,
                   part["goal"], parent, part["done"], objection.SECTION, part["goal"], part["done"], files, part["goal"]))

    def _git(self, cwd, *args):
        p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True,
                           creationflags=NO_WINDOW)
        if p.returncode:
            raise ValueError("git %s: %s" % (args[0], p.stderr.strip()[-200:]))
        return p.stdout

    def create(self, parent, parts, now=None, base=None):
        """One branch + pushed task file per part. Existing parts are left as they are."""
        now = now or dt.datetime.now().astimezone()
        made = []
        self._git(self.repo_root, "fetch", "-q", "origin")
        start_ref = "origin/main"
        # Children start clean from origin/main; dependencies are merged before dispatch.
        for part in parts:
            name = "%s-%s" % (parent, part["slug"])
            branch = "claude/" + name
            if self._git(self.repo_root, "branch", "--list", branch).strip():
                continue
            self._git(self.repo_root, "branch", "--no-track", branch, start_ref)
            wt, err = ensure_worktree(self.repo_root, branch)
            if err or not wt:
                raise ValueError("worktree for %s: %s" % (branch, err))
            path = Path(wt) / "handoff" / "tasks" / (name + ".md")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self.task_text(parent, part, name, branch, now).encode("utf-8"))
            self._git(wt, "add", str(path))
            self._git(wt, "commit", "-qm", "task %s: part of %s" % (name, parent))
            self._git(wt, "push", "-q", "-u", "origin", branch)
            made.append(name)
        return made
