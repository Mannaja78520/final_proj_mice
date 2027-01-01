#!/usr/bin/env python3
"""Claude Code hooks of this repo that were written inline in PowerShell, so they run on Linux too.

    python tools/hooks.py plan-note     SessionStart: where the plan stands
    python tools/hooks.py log-prompt    UserPromptSubmit: append the person's words to promt.md (JSON on stdin)
    python tools/hooks.py guard         PreToolUse: no code edit before the task's objection record; a reminder before a risky command
    python tools/hooks.py resume        SessionStart on the Windows PC: the main checkout's tools/resume_hint.py

A hook must never stop the AI: any error means no output.
"""
import datetime as dt
import json
import os
import re
import runpy
import sys
from pathlib import Path

NOT_A_PERSON = re.compile(r"^\s*(<(task-notification|system-reminder|local-command)|\[SYSTEM NOTIFICATION)")
NOTE = ("ACTIVE PLAN: docs/PLAN.html - %d of %d tasks done. Read HANDOFF.md and your one task file in handoff/tasks/ "
        "before acting; grep the plan for your rows, do not read it whole. Update your rows with tools/plan.py as tasks "
        "move. Decisions already written there are settled: ask only about genuinely new choices. Work on one branch and "
        "one worktree per task from fetched origin/main (.staging/<task>), run python qc/run_qc.py --changed --quiet, "
        "push the branch and open a PR with the label auto-merge. Never push main. Next up: %s")


def main_folder():
    """The folder the hook was set in, without the worktree part: plan and prompt log live in the main checkout."""
    return re.sub(r"[\\/]\.(claude[\\/]worktrees|staging).*$", "", os.environ.get("CLAUDE_PROJECT_DIR", ""))


def in_cloud():
    return os.environ.get("CLAUDE_CODE_REMOTE") == "true"


def reminders(command):
    rules = json.loads((Path(__file__).resolve().parent.parent / "config" / "rule_reminders.json").read_text(encoding="utf-8"))
    return " ".join(r["say"] for r in rules["reminders"] if re.search(r["match"], command, re.I))


def guard(data):
    command = (data.get("tool_input") or {}).get("command")
    if command:                                   # context only: no decision, the command still runs
        said = reminders(str(command))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "MICE reminder: " + said}} if said else None
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import objection
    given = data.get("tool_input") or {}
    path = given.get("file_path") or given.get("notebook_path")
    why = objection.edit_refusal(path) if path else ""
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "MICE rule: before changing code, " + why}} if why else None


def plan_note(root):
    plan = Path(root) / "docs" / "PLAN.html"
    rows = re.findall(r"(?m)^([A-Z]\d+-\d+):\s+(todo|doing|done|blocked)\b",
                      plan.read_text(encoding="utf-8")) if plan.is_file() else []
    if not rows:
        return None
    next_up = ", ".join("%s [%s]" % r for r in [r for r in rows if r[1] != "done"][:3])
    said = NOTE % (sum(r[1] == "done" for r in rows), len(rows), next_up)
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": said}}


def log_prompt(root, data, now=None):
    text = data.get("prompt") or ""
    # a cloud checkout IS the task branch of a public repo: the person's words must not ride along in a commit
    if in_cloud() or not root or not text or NOT_A_PERSON.match(text):
        return
    with open(Path(root) / "promt.md", "a", encoding="utf-8") as f:
        f.write("\n### %s\n%s\n" % ((now or dt.datetime.now()).strftime("%Y-%m-%d %H:%M"), text))


def main(argv):
    try:
        if argv[:1] == ["plan-note"]:
            got = plan_note(main_folder())
            if got:
                print(json.dumps(got))
        elif argv[:1] == ["guard"]:
            got = guard(json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}"))
            if got:
                print(json.dumps(got))
        elif argv[:1] == ["resume"]:
            # restart help for the Windows PC only: anywhere else it would send a new chat to resume others' tasks
            script = Path(main_folder()) / "tools" / "resume_hint.py"
            if os.name == "nt" and not in_cloud() and script.is_file():
                runpy.run_path(str(script), run_name="__main__")
        elif argv[:1] == ["log-prompt"]:
            log_prompt(main_folder(), json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}"))
    except Exception as e:                                   # noqa: BLE001 - a broken hook must not stop the AI
        print("mice hook: %s" % e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
