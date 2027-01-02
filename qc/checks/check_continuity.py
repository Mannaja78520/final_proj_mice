"""Another Claude account or PC continues from the folder (ADR 0002, user 2027-01-01).

tools/continuity.py copies what only one account or one PC holds into the ignored .local/. This
runs it on a made-up home folder: the notes and last words must arrive, a worker's chat must not,
and a new account with empty folders must not wipe the copy.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "another account or PC can continue from the folder"


def load():
    sys.path.insert(0, str(F.CODE / "tools"))
    try:
        spec = importlib.util.spec_from_file_location("continuity_under_test", str(F.CODE / "tools" / "continuity.py"))
        C = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(C)
        return C
    finally:
        sys.path.pop(0)


def chat(path, *records):
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")


def say(kind, content, entry="claude-desktop"):
    return {"type": kind, "entrypoint": entry, "cwd": "X:/work", "message": {"content": content}}


def run(t):
    C = load()
    with tempfile.TemporaryDirectory() as tmp:
        main = Path(tmp) / "work" / "mice_system"
        main.mkdir(parents=True)
        home = Path(tmp) / "home"
        here = home / "projects" / C.slug(main.parent)
        (here / "memory").mkdir(parents=True)
        (here / "memory" / "lab.md").write_text("---\nname: lab\ndescription: bench\n---\n", encoding="utf-8")
        other = home / "projects" / (C.slug(main.parent) + "x-other")
        (other / "memory").mkdir(parents=True)
        (other / "memory" / "not-ours.md").write_text("other project", encoding="utf-8")
        wake = ('<wake><thread ts="cmsg_A"><message trigger="true" trust="principal" id="cmsg_B">'
                '&gt; our old reply\nfix the camera key sk-' + "a" * 30 + '</message></thread></wake>')
        post = {"type": "tool_use", "name": "mcp__hearthbot__post_message", "input": {"text": "which camera?"}}
        chat(here / "a.jsonl", say("user", wake), say("assistant", [post]),
             say("assistant", [{"type": "text", "text": "unseen closing words"}]))
        chat(here / "b.jsonl", say("user", "worker brief", "sdk-cli"))
        page = C.save(main, home).read_text(encoding="utf-8")
        copy = C.folder(main) / "memory" / here.name / "lab.md"
        t.ok(copy.is_file(), "a Claude note is copied into the folder", "a new PC would not know it")
        t.ok("fix the camera" in page and "which camera?" in page and "cmsg_A" in page,
             "the page has the request, the question still waiting and its thread", page)
        t.ok("sk-aaaa" not in page and "our old reply" not in page and "unseen" not in page,
             "keys, quoted replies and text the user never saw stay out", page)
        t.ok("worker brief" not in page and "not-ours" not in page and not (C.folder(main) / "memory" / other.name).exists(),
             "a worker's chat and another project stay out", page)
        shutil.rmtree(home)                       # a new PC or account: nothing local yet
        (home / "projects" / C.slug(main.parent)).mkdir(parents=True)
        again = C.save(main, home).read_text(encoding="utf-8")
        t.ok(copy.is_file() and again == page, "empty new folders do not wipe what was copied",
             "the move would lose the old account")
    ignored = subprocess.run(["git", "check-ignore", "-q", ".local/continuity/NOW.md"], cwd=str(F.CODE)).returncode
    t.ok(ignored != 1, "git ignores the copy", "the user's own words would reach the public repo")
    hooks = (F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8")
    t.ok("continuity.py" in hooks, "Claude saves it at the end of a turn", "a move would carry an old copy")
    t.ok("continuity.py show" in (F.CODE / "HANDOFF.md").read_text(encoding="utf-8"),
         "HANDOFF.md tells a fresh session to read it", "a new account would not look")
