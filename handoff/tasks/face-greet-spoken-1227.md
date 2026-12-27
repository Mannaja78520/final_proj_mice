# Camera greetings in spoken Thai, with the ending of the speaking voice

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-27 18:00-18:50
Kind: project
Conversation: 133a4de0
Lease-until: 2026-12-27 17:45 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 17:00 +0700
Branch: claude/face-greet-spoken-1227
Last commit: -
Plan: -

## Goal
The owner, 2026-12-27: the wording is still not natural, and "finish all the work". Left over from `voice-natural-1227`: the greetings the robot says when a camera sees a face.
Part of `voice-natural-1227`.
Cross-app reason: the greeting words are in the faces app and say ครับ, and only the voice helper knows which voice speaks, so both must land together.

## Requirements and decisions
- 2026-12-27 owner, project chat: clip B is good, the wording is not natural enough; later "finish all the work".
- 2026-10-22 owner: the Thai ending (ครับ / ค่ะ) must match the voice.
- Chosen here: only the face watcher's lines get their ending changed. Lines typed by a person or sent by another program are said as written.
- Chosen here: a visitor's name is never changed, even when it looks like an ending (จ้า is a real nickname).

## Doing now
1. `apps/faces/rules.json`: the greeting lines become everyday speech, same meaning, same blanks. Checked by check_faces_rules and check_faces_greet.
2. `main_python/hub_speak.py`: a job whose source is the face watcher asks the voice helper for `agree`. Checked by check_speak (what the helper is asked).
3. `apps/voice/service.py`, `apps/voice/speaker.py`: `agree` works when no language is given (the watcher gives none), and leaves the name in `person` alone. Checked by check_voice_people.
4. `docs/experiments/experiment-records.md`: how the name MICE is heard with clip B, several spellings and seeds. Result: ไมซ์ส์ is clearly better (39 of 48 against 8 of 48).
5. `apps/voice/tts_omni/server.py`: the OmniVoice helper writes the name as ไมซ์ส์ before speaking. `config/voice_say.json` stays: the other feeling voice says มายซ์ well and was not tried with the new spelling. `apps/voice/speaker.py`: the cache name changes, so a line saved with the old name is not replayed.
- Checks: `qc/checks/check_speak.py`, `qc/checks/check_voice_people.py`.
- Risk: the TV caption shows the written line (ครับ) while a female voice says ค่ะ.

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
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
