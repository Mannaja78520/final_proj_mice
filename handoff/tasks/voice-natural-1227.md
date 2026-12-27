# Find why the nong voice sounds unnatural and give samples

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-27 15:20-16:00
Kind: project
Conversation: 133a4de0
Lease-until: 2026-12-27 16:07 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 15:22 +0700
Branch: claude/voice-natural-1227
Last commit: 2cde10b1
Plan: -

## Goal
The owner said the default voice test file is not natural (2026-12-27). Find why, then let the owner choose by ear.

## Requirements and decisions
- 2026-12-27 owner, thread: "ไม่ธรรมชาติ" about live_test.wav. Voice part only; no camera work here.
- Earlier: synthetic references only, never clone a real person without asking.
- 2026-12-27 14:12 owner, project chat: B good, 0 also good, the wording is still not natural (formal welcome line). Chosen here: clip B, saved lines rewritten as everyday speech, same facts.
- Open: which of the welcome lines 1-3 the owner likes best (files sent 2026-12-27).

## Doing now
Plan, extended after the owner's answer on 2026-12-27 (the file list was completed late, when the merge check asked for it; the check reads normal commits only, so it is committed apart from the merge):
- `apps/voice/qa_data.json`, `config/voice.json`, `config/voice_intents.json`, `apps/voice/answerer.py`: saved Thai lines become everyday speech, same facts. Checked by check_voice_answers, check_voice_fast and reading the made speech back with Thai speech to text.
- `apps/voice/tts_omni/server.py`: say the repeat sign and digits right, because the model skips or misreads them. Checked by check_voice_people and speech to text.
- `apps/voice/speaker.py`: a new reference clip gets its own cache name, so old-voice lines are not replayed. Checked by check_voice_people.
- `qc/checks/check_voice_answers.py`, `qc/checks/check_voice_fast.py`, `qc/checks/check_voice_people.py`: follow the new texts and cover the new helper code.
- Risk: a fact changes while rewording; each answer was compared with the old one.
- The face greetings (`apps/faces/rules.json`) are another app, so they go in their own PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 1dc0cabf

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/answerer.py` | cannot-answer line | modified | changed QC, local | ccec2c53 |
| `apps/voice/qa_data.json` | spoken wording | modified | changed QC, local | ccec2c53 |
| `apps/voice/speaker.py` | cache name per clip | modified | changed QC, local | ccec2c53 |
| `apps/voice/tts_omni/server.py` | repeat sign and digits | modified | changed QC, local | ccec2c53 |
| `config/voice.json` | cannot-answer line | modified | changed QC, local | ccec2c53 |
| `config/voice_intents.json` | poem apology | modified | changed QC, local | ccec2c53 |
| `docs/CHANGELOG.md` | - | modified | not run | ccec2c53 |
| `docs/changelog/entries/2026-12-27-voice-natural-record.md` | - | added | not run | 0c96d06a |
| `docs/changelog/entries/2026-12-27-voice-spoken-wording.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | ccec2c53 |
| `qc/checks/check_voice_answers.py` | new texts | modified | changed QC, local | ccec2c53 |
| `qc/checks/check_voice_fast.py` | new texts | modified | changed QC, local | ccec2c53 |
| `qc/checks/check_voice_people.py` | tests for the helper | modified | changed QC, local | ccec2c53 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Steps, speed, commas and guidance hardly change pitch spread; the reference clip does. Table: docs/experiments/experiment-records.md, 2026-12-27.

## Done
- 12 conditions x 12 files made, measured; 48 read back by speech to text.

## Next
Paused 2026-12-27 15:50 because the owner restarts the laptop into Ubuntu.
1. PR 746 merged 2026-12-27 15:27 (4ef15b92). This branch was pushed again after that only to keep these notes; restart it from origin/main for new work.
2. Not done: pull main on the laptop (`git pull --ff-only`, only if safe) so the Hub uses the new helper code, then ask one question through the Hub.
3. Own small PR for the face greetings: the new wording is `apps/faces/rules.json` in commit ccec2c53. Face greetings also go to `/say` without `agree`, so a female voice says ครับ there.
4. Laptop only (not in git), done: clip B in `.local/tts_omni/`, new texts in `config/voice_profiles/current` and `default`; old files in `.local/voice_backup_1227/`.
5. Open for the owner: which welcome line (1 to 3).

Local QC after merging main: no whole `--changed` run was green. Different checks ran out of memory each time (MemoryError, OpenBLAS); each failed check passed when run again apart from that run. What used the memory is not proven.

## Blocked
- The owner is using the laptop with Ubuntu; steps 2 and 4 need Windows on it.
