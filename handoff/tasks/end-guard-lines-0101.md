# The end-of-turn reminder reads a message with a special line break as one message

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: simple
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 21:41 +0700
Branch: claude/end-guard-lines-0101
Last commit: -
Plan: -

## Goal
`tools/end_guard.py` `_turn_text` must find the newest user message also when that message has U+2028, U+2029 or U+0085 inside. Today `str.splitlines()` cuts the row there, the row is no JSON any more, and the work of an older turn is reported. User 2027-01-01: the model on this PC takes small jobs; this is its first job of the continuous queue.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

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
1. Read local job `end-guard-lines` (`python tools/local_ai.py list`), then its diff here; then QC, PR.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
