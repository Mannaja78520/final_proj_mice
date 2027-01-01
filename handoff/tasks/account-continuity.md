# Any account or PC continues from the folder

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 13:35
Left: changed-files QC, PR
ETA-why: QC waits its turn on a busy PC
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA3Bi4H8aByzKpEyWqu4BZWg9
Lease-until: 2027-01-01 13:51 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 13:06 +0700
Branch: claude/account-continuity
Last commit: 6ac1e2d8
Plan: -

## Goal
Switching Claude account (or PC) and opening the same folder continues the work with no manual steps. ADR for it.

## Requirements and decisions
- 2027-01-01, user via project thread: no setup steps; account notes, open chats and scheduled tasks kept in the folder and updated by themselves; private data never committed; build on HANDOFF/handoff.py; write an ADR.

## Doing now
QC, then a fresh headless session with no prior context, then the PR. Files: tools/continuity.py, memory.py, resume_hint.py, start_note.py, .claude/settings.json, HANDOFF.md, ADR 0002, check_continuity.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c4f1c2c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | 6ac1e2d8 |
| `HANDOFF.md` | - | modified | not run | 6ac1e2d8 |
| `docs/CHANGELOG.md` | - | modified | not run | 6ac1e2d8 |
| `docs/changelog/entries/2027-01-01-account-continuity.md` | - | added | not run | 6ac1e2d8 |
| `docs/decisions/0002-continue-from-the-folder.md` | - | added | not run | 6ac1e2d8 |
| `docs/decisions/README.md` | - | modified | not run | 6ac1e2d8 |
| `docs/systems.json` | - | modified | not run | 6ac1e2d8 |
| `docs/systems/agents.md` | - | modified | not run | 6ac1e2d8 |
| `docs/systems/hub-web.md` | - | modified | not run | 6ac1e2d8 |
| `docs/systems/qc.md` | - | modified | not run | 6ac1e2d8 |
| `qc/checks/check_continuity.py` | - | added | not run | 6ac1e2d8 |
| `tools/continuity.py` | - | added | not run | 6ac1e2d8 |
| `tools/memory.py` | - | modified | not run | 6ac1e2d8 |
| `tools/resume_hint.py` | - | modified | not run | 6ac1e2d8 |
| `tools/start_note.py` | - | modified | not run | 6ac1e2d8 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- ~/.claude/projects/<slug>/*.jsonl: threads have entrypoint claude-desktop; headless workers sdk-cli.
- Scheduled task timer is kept by the app, not in SKILL.md, so only the prompt is copied.

## Done
- tool, wiring, ADR 0002, check written; real run saved 27 threads and 95 notes locally.

## Next
1. `python qc/run_qc.py --changed --quiet`, fresh-session test, PR.
2. After merge: main checkout E:/final_proj/MICE/mice_system is behind and dirty, so the hooks act only once it is updated.

## Blocked
- nothing

