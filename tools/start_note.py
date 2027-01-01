"""What an AI must know before it starts: are its rules old, and where is the shared memory.

    python tools/start_note.py            print it (handoff.py check and claim print it too)

WHY (user 2026-12-23): work did not carry over well between AIs. A checkout behind origin/main
gave a session old rules without a word, and only Claude could see the notes Claude had saved.
Claude gets this text from the SessionStart hook (tools/resume_hint.py); Codex and Gemini get it
from `handoff.py check` and `claim`, the first commands of every task.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULE_PATHS = ("AI_RULES.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "HANDOFF.md", "docs/ai_rules", "handoff/memory")
MAIN = "origin/main"
# The task rules are not in the always-loaded file (user 2027-01-01), so the first command of a task says where they are.
PACK_NOTE = ("TASK RULES: read docs/ai_rules/packs/task_work.md before you change a file, take, resume, dispatch, merge or end a "
             "task, start a subagent or ask another AI.")


def _git(root, *args, timeout=20):
    try:
        p = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def rules_note(root=ROOT, fetch=False):
    """One line when origin/main has newer rules or memory than this checkout, else ""."""
    fetched = _git(root, "fetch", "-q", "origin", "main", timeout=8) is not None if fetch else True
    changed = _git(root, "diff", "--name-only", "HEAD..." + MAIN, "--", *RULE_PATHS)
    if changed is None:
        return "RULES: could not compare with origin/main; their age is not known."
    if changed:
        names = changed.splitlines()
        return ("RULES ARE OLD: origin/main has newer %s%s. Update this checkout if that is safe, or read "
                "`git show origin/main:AI_RULES.md` before you work."
                % (", ".join(names[:4]), " and %d more" % (len(names) - 4) if len(names) > 4 else ""))
    return "" if fetched else "RULES: GitHub did not answer; compared with the last fetch only."


def memory_note(root=ROOT):
    """Where the facts are, with the notes that stay on this PC."""
    import memory
    here = memory.pc_folders(root)
    text = "MEMORY: run `python tools/memory.py list` and open the facts that match your task"
    if here:
        text += " (it also lists %d notes kept on this PC only)" % sum(len(memory.files(d)) for d in here)
    return text + "."


def note(root=ROOT, fetch=False):
    return " ".join(x for x in (rules_note(root, fetch), PACK_NOTE, memory_note(root)) if x)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(note(fetch=True))
