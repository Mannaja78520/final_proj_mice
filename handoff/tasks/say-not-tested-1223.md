# A change says what was not tested

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231741
Lease-until: 2026-12-24 01:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:41 +0700
Branch: claude/say-not-tested-1223
Last commit: -
Plan: -

## Goal
The rule says every change reports what was NOT run. Of 142 merged pull requests with code since 2026-12-11 only 32 say it, and 22 of 37 chats that pushed ended with a CHECKLIST. Make the pull request say it.

## Requirements and decisions
- 2026-12-23 (project thread, user): measure whether the AIs really follow the rules, close the gaps, and spread the work over all AIs.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Rule texts (`AI_RULES.md`, `CLAUDE.md`, `docs/ai_rules/`) are not changed here; this is a program for a rule that exists.
- Every gate needs a deliberate failure in its check: the check must go red when the gate is taken out.
- Measured 2026-12-23: change-log entry 142 of 142 (a check enforces it), task file 105 of 142, "not run" 32 of 142. What a program checks is followed; what is only text is not.
- The place is the pull request text, because it stays and every AI uses it. The chat CHECKLIST stays as it is.
- Accepted when: a pull request with code but without a filled `Not run:` line gets a red GitHub check that names the missing line; notes-only changes and changes made before this check are not judged; "Not run: nothing, all of it was run" is a valid answer; QC green and PR merged.

## Doing now
1. `.github/pull_request_template.md`: add `Checks run:` and `Not run:` lines.
2. New `tools/pr_body.py`: `gap(body, files)` returns the missing line, empty and placeholder text count as missing.
3. The quick GitHub workflow (`.github/workflows/`): one step with the pull request body from the event file, never put into a shell line (a pull request text is untrusted input).
4. `tools/limitwatch/` prompts and `tools/end_guard.py`: only when a short pointer is needed so that a worker fills the line at the first try.
5. `qc/checks/check_pr_body.py`: filled, missing, empty, placeholder, notes only, Thai text. Owner in `docs/systems.json`.
6. Change-log entry, `python tools/systems.py build`, `--changed` QC, PR with label auto-merge.
Risk: open pull requests of others must not turn red; judge only branches that contain this check.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Write `tools/pr_body.py` and its check, then the template and the workflow step.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
