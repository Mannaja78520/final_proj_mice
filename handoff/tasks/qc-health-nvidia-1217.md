# QC: health timing check must not call the real nvidia-smi

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 16:35 +0700
Branch: claude/qc-health-nvidia-1217
Last commit: ff4dfa19
Plan: -

## Goal
check_health_fast fails on the dev laptop because it runs the real nvidia-smi (about 1 s when the GPU sleeps, limit 0.5 s). Make the check independent of the GPU.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ff4dfa19

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-17-qc-health-nvidia.md` | - | added | not run | uncommitted |
| `qc/checks/check_health_fast.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- resource_hardware.Capabilities.detect runs nvidia-smi when shutil.which finds it.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. PR with auto-merge.

## Blocked
- nothing
