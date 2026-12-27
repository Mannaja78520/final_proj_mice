# Camera greetings in spoken Thai, with the ending of the speaking voice

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-27 18:00-18:50
Kind: project
Conversation: 133a4de0
Lease-until: 2026-12-27 17:45 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 17:21 +0700
Branch: claude/face-greet-spoken-1227
Last commit: 78f74c6f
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
Baseline: 80f3e7c4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/rules.json` | greeting lines in everyday speech | modified | changed QC, 3573 passed | 78f74c6f |
| `apps/voice/service.py` | agree finds the language, passes the name on | modified | changed QC, 3573 passed | 78f74c6f |
| `apps/voice/speaker.py` | the name is never changed; new cache name | modified | changed QC, 3573 passed | 78f74c6f |
| `apps/voice/tts_omni/server.py` | say_name: the name is written ไมซ์ส์ | modified | changed QC, 3573 passed | 78f74c6f |
| `docs/CHANGELOG.md` | built | modified | changed QC, 3573 passed | 78f74c6f |
| `docs/changelog/entries/2026-12-27-face-greet-spoken.md` | new entry | added | changed QC, 3573 passed | 78f74c6f |
| `docs/experiments/experiment-records.md` | name rounds 1-4 | modified | changed QC, 3573 passed | 78f74c6f |
| `main_python/hub_speak.py` | agree for camera lines only | modified | changed QC, 3573 passed | 78f74c6f |
| `qc/checks/check_speak.py` | agree sent for faces only | modified | changed QC, 3573 passed | 78f74c6f |
| `qc/checks/check_voice_people.py` | คุณจ้า and say_name | modified | changed QC, 3573 passed | 78f74c6f |

## Facts found
- `apps/voice/speaker.py` `clip_stamp`: raise `say` there when the OmniVoice helper's text fixes change, or old cached lines are replayed.
- `answer.askWords` in the voice config makes หรอครับ become หรอคะ, not หรอค่ะ.
- `check_faces_count` crashed once with WinError 10053 in a changed QC run at 17:09, then passed 3 of 3 alone and in the next changed run. Cause not known.

## Done
- Code, tests, change log and records; changed QC 3573 passed, 1 failed only because the new change-log entry was not yet in git.

## Next
1. After the merge: pull main on the laptop, say one greeting with a name and one answer through the Hub.

## Blocked
- nothing
