"""Allow a multi-app PR only with an explicit coupled-change justification."""
import json
import os
import re
from pathlib import Path

import qc as F
from check_web_skills import git, read

AREA = "tools"
TITLE = "one app per PR unless a coupled change is justified"
SLOW = False
REASON = re.compile(r"^Cross-app reason:\s*\S.{19,}$", re.M)
PARENT = re.compile(r"^Part of `([a-z0-9][a-z0-9-]+)`\.", re.M)


def scope(files):
    return {f.split("/")[1] for f in files if f.startswith("apps/") and f.count("/") >= 2}


def allowed(files, labels, notes, parent_exists):
    if len(scope(files)) <= 1:
        return True
    if not any(REASON.search(note) for note in notes):
        return False
    if {"batch", "batch-ready"} & set(labels):
        return True
    return any(parent_exists(m.group(1)) for note in notes for m in PARENT.finditer(note))


def event():
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        return {}
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")).get("pull_request", {})
    except (OSError, ValueError):
        return {}


def parent_exists(name):
    path = "handoff/tasks/" + name + ".md"
    if (F.CODE / path).is_file():
        return True
    for prefix in ("origin/main", "origin/codex/" + name, "origin/claude/" + name, "origin/gemini/" + name):
        if git("show", prefix + ":" + path):
            return True
    return False


def run(t):
    files = ["apps/voice/index.html", "apps/faces/index.html"]
    reason = "Cross-app reason: Both clients depend on the same interface contract."
    parent = "Part of `parent-task`.\n" + reason
    t.ok(allowed(files[:1], [], [], lambda _: False), "one app passes")
    t.ok(not allowed(files, [], [], lambda _: False), "unexplained multi-app change fails")
    t.ok(not allowed(files, ["batch"], [], lambda _: False), "batch label alone fails")
    t.ok(allowed(files, ["batch"], [reason], lambda _: False), "batch and reason pass")
    t.ok(allowed(files, [], [parent], lambda name: name == "parent-task"), "existing parent and reason pass")
    t.ok(not allowed(files, [], [parent], lambda _: False), "invented parent fails")
    base = git("merge-base", "origin/main", "HEAD")
    if base:
        files = (git("diff", "--name-only", base, "HEAD") or "").splitlines()
        pr = event()
        notes = [read(f) for f in files if f.startswith(("handoff/tasks/", "docs/changelog/entries/"))]
        notes.append(pr.get("body") or "")
        labels = [label["name"] for label in pr.get("labels", [])]
        t.ok(allowed(files, labels, notes, parent_exists), "branch changes one app or has a justified exception",
             "apps: " + ", ".join(sorted(scope(files))) + "; record Cross-app reason: ... with batch label or an existing parent task")
