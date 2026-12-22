# Lab tests on laptop: Nong, RS485, SD, show, OTA, ESP-NOW

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Queue: auto
Kind: project
Tier: normal
Conversation: send-202612222039
Lease-until: 2026-12-22 21:24 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 20:39 +0700
Branch: claude/lab-test-1219
Last commit: -
Plan: -

## Goal
User 2026-12-19 ("test แลปเลย"): run every open lab test from the laptop (nong id 67, RS485, SD, show, OTA, ESP-NOW, gachapon...), record every raw number, do not touch the NUC.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Waiting for nong to come back (silent on WiFi .4 and RS485 COM15 since ~15:35 +0700 after one /api/files?dir=/moves call). Then OTA, SD, dance, netdrop, TV.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/lab_tests/rs485.py`, `tools/lab_tests/fake.py` | census asks each board PING | done | real nong PASS 5/5; QC --changed PASS 5325 | this checkpoint |
| `docs/experiments/experiment-records.md` | 2 RS485 runs | done | raw | this checkpoint |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- nong 2026-12-19: WiFi .4 (the IP moves), RS485 adapter is now COM15 (CH340). Hub dev for a bus board is `usb:COM15:67`; the hub adds `#67`, so `#* PING` through it fails.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

- 2026-12-22 (project thread): resolve the PR 575 conflict with origin/main. This worktree has local commits that are not on GitHub: keep every one, never reset, rebase-drop or force-push.
