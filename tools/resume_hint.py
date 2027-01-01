#!/usr/bin/env python3
"""SessionStart hint: which tasks are still marked "Doing now", so a session that was dropped and came
back (or was relaunched by tools/rc_watchdog.ps1) knows what to resume without being told.

Prints the JSON a SessionStart hook returns (hookSpecificOutput.additionalContext), or nothing when no
task is in progress. `claude remote-control` has no initial-prompt option (checked 2026-11-27), so this
hint is what a fresh session sees; it still needs a first message (the project thread's wake) to start.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IDLE = re.compile(r"^(paused|nothing|none|done|-|n/a|<)", re.I)     # "<...>" is the unfilled template
CLOSED = re.compile(r"(?im)^Status:[ \t]*(done|blocked)\b")


def doing_tasks(root=ROOT):
    """(file, step) of every open task, the one touched last first (the hint shows only a few)."""
    out = []
    for f in sorted((root / "handoff" / "tasks").glob("*.md")):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m = re.search(r"(?ms)^##\s+Doing now\s*\r?\n+([^\r\n]+)", text)
        if m and not IDLE.match(m.group(1).strip()) and not CLOSED.search(text.split("\n## ", 1)[0]):
            at = re.search(r"(?m)^Updated:[ \t]*(\S.*)$", text)
            out.append((at.group(1) if at else "", f.name, m.group(1).strip()[:160]))
    return [row[1:] for row in sorted(out, reverse=True)]


ENSURE = ("PC assistant: run `python tools/pc_assistant_ensure.py` first (idempotent, no questions): it turns on the keep-running "
          "check unless the user stopped it. After a PC restart or shutdown the user's FIRST message to any AI means 'continue the work': "
          "read HANDOFF.md and handoff/tasks, continue every task marked Doing now, do not ask.")


def start_note(root=ROOT):
    """Old rules and the shared memory (tools/start_note.py); a fault there must not lose the hint."""
    try:
        import start_note as S
        return S.note(root, fetch=True)
    except Exception as e:                                   # noqa: BLE001
        return "RULES and MEMORY were not checked (%r)." % e


def last_sessions(root=ROOT):
    """A new account or PC has no chat history: point it at the page tools/continuity.py keeps (ADR 0002)."""
    try:
        import continuity
        page = continuity.save(root)
        return "CONTINUE: read %s (where the last sessions stopped, any account)." % page if page.is_file() else ""
    except Exception as e:                                   # noqa: BLE001
        return "LAST SESSIONS were not read (%r)." % e


def hint(root=ROOT):
    tasks = doing_tasks(root)
    hb = None
    try:
        hb = json.loads((root / ".local" / "rc_heartbeat.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    start = " ".join(x for x in (last_sessions(root), start_note(root)) if x)
    if not tasks:
        return " ".join(x for x in (start, ENSURE) if x)
    lines = ["RESUME: this session may be a reconnect. Unfinished work is marked 'Doing now' in handoff/tasks: "
             + "; ".join("%s (%s)" % t for t in tasks[:6]) + "."]
    if hb:
        lines.append("Last heartbeat %s: %s / %s." % (hb.get("time"), hb.get("task"), hb.get("step")))
    lines += [x for x in (start, ENSURE) if x]
    lines.append("Read HANDOFF.md and those task files, continue the work, do not ask. Then send ONE line to the "
                 "parent thread (send_message) saying you are back and what you resume.")
    return " ".join(lines)


def main():
    h = hint()
    if h:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": h}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
