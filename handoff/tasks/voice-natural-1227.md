# Find why the nong voice sounds unnatural and give samples

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-27 14:40-15:30
Kind: project
Conversation: 133a4de0
Lease-until: 2026-12-27 15:04 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 14:19 +0700
Branch: claude/voice-natural-1227
Last commit: c8da2760
Plan: -

## Goal
The owner said the default voice test file is not natural (2026-12-27). Find why, then let the owner choose by ear.

## Requirements and decisions
- 2026-12-27 owner, thread: "ไม่ธรรมชาติ" about live_test.wav. Voice part only; no camera work here.
- Earlier: synthetic references only, never clone a real person without asking.
- Open: which sample sounds natural (0 now, A = ya_mod_1, B = teen_mod_3).

## Doing now
Samples sent; waiting for the owner to choose.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c8da2760

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-27-voice-natural-record.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Steps, speed, commas and guidance hardly change pitch spread; the reference clip does. Table: docs/experiments/experiment-records.md, 2026-12-27.

## Done
- 12 conditions x 12 files made, measured; 48 read back by speech to text.

## Next
1. Owner picks A or B: back up `.local/tts_omni/reference.wav` and `reference.txt`, put the picked clip and its text there, restart the helper, test through the app, check speed at +20%.
2. Owner picks none: flatness was not the cause; compare other engines on the same 4 lines.

## Blocked
- The owner listening to the samples.
