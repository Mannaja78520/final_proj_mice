#!/usr/bin/env python3
"""Tell an AI what kind of work a request is: headers to read, skills, steps and reminders.

    python tools/task_route.py "<request>"          print the brief
    python tools/task_route.py hook claude|codex    UserPromptSubmit hook (JSON on stdin)

The table is config/task_types.json. It only advises: a wrong or missing match must never stop a chat, so a hook
that cannot read something prints nothing. The same text goes to Gemini (tools/gemini_guard.py, PreInvocation) and
into AI Watch worker prompts. check_web_skills is what fails when web skills are skipped.
"""
import json
import os
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent


def table(code=CODE):
    return json.loads((code / "config" / "task_types.json").read_text(encoding="utf-8"))


def classify(text, code=CODE):
    """The matching rows, most matched words first."""
    spec = table(code)
    hits = [(len(re.findall(row["words"], text, re.I)), i, row) for i, row in enumerate(spec["types"])]
    return [row for n, _i, row in sorted(hits, key=lambda h: (-h[0], h[1])) if n][:spec["max_types"]]


def skills_of(row, code=CODE):
    """(skills to open, skills to open only if needed)."""
    packs = json.loads((code / "config" / "skills_packs.json").read_text(encoding="utf-8"))["profiles"]
    p = packs.get(row.get("profile"), {})
    first = list(p.get("must_run", ()))
    first += [s for s in row.get("skills", ()) if s not in first]
    more = [*p.get("skills", ()), *row.get("also", ())]
    seen = first + list(row.get("new_look", ()))
    return first, [s for i, s in enumerate(more) if s not in seen and s not in more[:i]]


def brief(text, code=CODE):
    """The text for the AI; '' when no row matches. No double quotes: it can travel on a command line."""
    out = []
    for row in classify(text, code):
        first, more = skills_of(row, code)
        out.append("Task type: %s" % row["name"])
        if row["systems"]:
            out.append("Read first: %s" % ", ".join("docs/systems/%s.md" % s for s in row["systems"]))
        if first:
            out.append("Open these skills (.agents/skills/<name>/SKILL.md): %s" % ", ".join(first))
        if row.get("new_look"):
            out.append("A new page or a restyle also: %s" % ", ".join(row["new_look"]))
        if more:
            out.append("If needed: %s" % ", ".join(more))
        out += ["- %s" % s for s in row["steps"] + row["notes"]]
    if not out:
        return ""
    return "\n".join(["MICE task route (keyword guess, ignore what does not fit; repo %s):" % code.as_posix()] + out)


def for_task(task_text, code=CODE):
    """The brief for a handoff task file: its title and Goal say what the work is, the rest is history."""
    title = task_text.split("\n", 1)[0]
    goal = re.search(r"^## Goal\r?\n(.*?)(?=^## |\Z)", task_text, re.M | re.S)
    return brief(title + "\n" + (goal[1] if goal else ""), code)


def hook_answer(data):
    # An AI Watch worker already has the brief in its prompt, and an advisor only reads: both set one of these.
    said = str(data.get("prompt") or "")
    if os.environ.get("MICE_DISPATCH_TASK") or os.environ.get("MICE_ADVISOR") or "MICE task route" in said:
        return {}
    got = brief(said)
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": got}} if got else {}


def main(argv):
    if argv[:1] == ["hook"]:
        try:
            got = hook_answer(json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}"))
        except Exception as e:                       # noqa: BLE001 - advice must never stop a chat
            print("task route: %s" % e, file=sys.stderr)
            return 0
        if got:
            print(json.dumps(got))                   # ASCII: a Windows console cannot garble the Thai
        return 0
    if not argv:
        print(__doc__)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    print(brief(" ".join(argv)) or "no task type matched: python tools/systems.py find <words>")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
