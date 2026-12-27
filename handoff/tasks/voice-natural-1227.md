# Find why the nong voice sounds unnatural and give samples

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-27 15:20-16:00
Kind: project
Conversation: 133a4de0
Lease-until: 2026-12-27 15:04 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 15:01 +0700
Branch: claude/voice-natural-1227
Last commit: 44d00639
Plan: -

## Goal
The owner said the default voice test file is not natural (2026-12-27). Find why, then let the owner choose by ear.

## Requirements and decisions
- 2026-12-27 owner, thread: "ไม่ธรรมชาติ" about live_test.wav. Voice part only; no camera work here.
- Earlier: synthetic references only, never clone a real person without asking.
- 2026-12-27 14:12 owner, project chat: B good, 0 also good, the wording is still not natural (formal welcome line). Chosen here: clip B, saved lines rewritten as everyday speech, same facts.
- Open: which of the welcome lines 1-3 the owner likes best (files sent 2026-12-27).

## Doing now
Wording, repeat sign, digits and clip stamp done; PR 746 on the way to merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c8da2760

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/rules.json` | - | modified | not run | uncommitted |
| `apps/voice/answerer.py` | - | modified | not run | uncommitted |
| `apps/voice/qa_data.json` | - | modified | not run | uncommitted |
| `apps/voice/speaker.py` | - | modified | not run | uncommitted |
| `apps/voice/tts_omni/server.py` | - | modified | not run | uncommitted |
| `config/voice.json` | - | modified | not run | uncommitted |
| `config/voice_intents.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-27-voice-natural-record.md` | - | added | not run | 0c96d06a |
| `docs/changelog/entries/2026-12-27-voice-spoken-wording.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_answers.py` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_fast.py` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_people.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Steps, speed, commas and guidance hardly change pitch spread; the reference clip does. Table: docs/experiments/experiment-records.md, 2026-12-27.

## Done
- 12 conditions x 12 files made, measured; 48 read back by speech to text.

## Next
1. Merge PR 746, then pull main on the laptop so the Hub uses the new helper code.
2. Laptop only (not in git), done 2026-12-27: clip B in `.local/tts_omni/`, new texts in `config/voice_profiles/current` and `default`; the old files are in `.local/voice_backup_1227/`.
3. Found, not done: face greetings go to `/say` without `agree`, so a female voice says ครับ there.

## Blocked
- Nothing.
