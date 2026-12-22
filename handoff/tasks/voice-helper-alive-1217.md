# Voice helper shown as not answering while it runs

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 10:00 +0700
Branch: claude/voice-helper-alive-1217
Last commit: 2c66833e
Plan: -

## Goal
User 2026-12-17 (project chat): Voice page says "the voice helper did not answer within 60 seconds; it is still running", app looks stuck. Fix it, keep no-popup behaviour, make Start / Try again reliable.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Open the PR with label auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 2c66833e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/service.py` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-17-voice-helper-alive.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `main_python/hub_api_apps.py` | - | modified | not run | uncommitted |
| `main_python/voice_helper.py` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_helper.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `VoiceHelper.alive()` asked `/health` with a 0.8 s timeout; `/health` runs nvidia-smi through `Arbiter.status()` on every call. PR 542 is not the cause.

## Done
- Fix + tests in check_voice_helper (27 ok). Real helper: old check false 3/149, new 0/149.

## Next
1. After merge: pull on the PC and restart Hub + voice helper.

## Blocked
- nothing
