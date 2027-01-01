# Measure speed and errors of every app, fix them when idle, always report gaps

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 19:10 +0700
Branch: claude/timings-0101
Last commit: -
Plan: -

## Goal
Measure speed and errors of every app, list gaps every time, fix them when idle, a daily digest in chat; every new feature or fix ships with its test (user 2027-01-01).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
QC `--changed`, then push and PR. Left after it: old merged work without tests (PR 766), browser-side errors, app startup and board connect times.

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
1. `python qc/run_qc.py --changed --quiet`, then push, PR, auto-merge label.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
