# Press-and-go non-camera lab tests

Owner: claude (project thread ds151n)
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: doing
Updated: 2026-12-02 14:44 +0000
Branch: claude/project-thread-ds151n
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
User 2026-12-02: everything ready tonight; tomorrow in the lab press one button and test at once, no 2-3 h wait. Non-camera: OTA, RS485, ESP-NOW, gachapon, dance, Android TV, net-drop.

## Doing now
Writing tools/lab_core.py + tools/lab_noncam.py + config/lab_noncam.json + config/lab_tests.d/noncam.json + QC check_lab_noncam (dry-run against fake board).

## File status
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
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
