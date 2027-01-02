# Voice: join a ready-made name sound to a ready-made answer

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude:cloud-0102
Queue-reason: waiting for provider capacity
Priority: urgent
Queue: auto
Tier: hard
ETA: 2027-01-02 13:20
Left: Muse writes the join, review, real Voice try, Help, PR
ETA-why: Muse jobs took 2-10 min here, then about 30 min of review and docs
Kind: project
Conversation: cloud-thread-0102
Lease-until: 2027-01-02 14:44 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 12:55 +0700
Branch: claude/voice-names
Last commit: deb6b7be
Plan: -

## Goal
User 2027-01-02 (thread): "ใช้วิธีตัดต่อได้ไหมไม่ต้องสร้างใหม่ทุกครั้ง ... สร้าง 'คุณ พุฒิพงศ์' ก่อน ... แล้วตัดใส่ๆ ทำประโยคให้ต่อกัน ... อาจจะไม่ใช่คำว่า คุณ อาจจะเป็นคำอื่นแบบตั้งได้"
Join a ready-made name sound to a ready-made answer sound instead of synthesising the whole line again; the word before the name can be set.

## Requirements and decisions
- Only the own Thai voice (OmniVoice) and only when the answer's sound already exists; anything else is made whole (2027-01-02, decided from trial timing).
- config/voice.json face.joinName, shipped false until the user has heard the joins. First word of face.addressWords goes before a bare name.
- The name's sound is made when a face is seen (user: "เห็นว่าใครอยู่หน้าจอก่อนเค้าถาม"), not for every enrolled person.
- Name sounds stay in apps/voice/tts_cache (gitignored).
- Muse writes apps/voice/name_join.py; the check is written first (user and coordinator 2027-01-02).

## Objections
- No gain for a new model answer: synthesis takes ~0.45 s whatever the length, so only an answer already on disk helps (trial, splice.py against `apps/voice/tts_omni/server.py` on 127.0.0.1:8780).
- A name said alone is slower: พุฒิพงศ์ joined 2.98 s against 2.42 s whole; loudness differed up to 5.5 dB before matching (same trial).
- A name take sometimes needs a second try (~1 s), so it is made when the face is seen.
- The saved-answer sweep (`apps/voice/speaker.py` sync_faq_audio) made the raw answer while /ask says manner_saved(answer) (`apps/voice/service.py`): the ready sound was missed. Fixed here.

## Doing now
2027-01-02 13:30 claude:cloud-0102 (cloud session, no GPU, no browser): took the queued task, merged origin/main, fixed the two review findings, opened the draft PR. Owned files: `apps/voice/name_join.py` (the join), `apps/voice/speaker.py` (join when the answer is cached, `pre_name`, sweep wording), `apps/voice/face_link.py` (a known face calls `pre_name`), `apps/voice/answerer.py` (first address word), `config/voice.json` (`face.joinName` false), `qc/checks/check_voice_name_join.py`, `apps/voice/help/en.html`, `apps/voice/help/ja.html`, `apps/voice/help/th.html`, `apps/voice/help/zh.html`, `docs/changelog/entries/2027-01-02-voice-name-join.md`, `docs/CHANGELOG.md`, `docs/experiments/experiment-records.md`, `docs/experiments/rule_check_trial.md`, `docs/systems/app-voice.md`, `docs/systems/motion-smooth.md`, `docs/systems/qc.md`.
Left for the PC (needs a browser and the real voice), in order:
1. Help pages `apps/voice/help/*.html` changed: run the web skills, `python tools/web_look.py shoot --page "/help"`, `review`, add `Web skills:` and `Web proof:` to `docs/changelog/entries/2027-01-02-voice-name-join.md`, `python tools/changelog.py build`. The cloud has no Chromium (download refused), so `check_web_look` and `check_web_skills` stay red until this is done.
2. `check_character_dirs` needs Edge/Chromium: red in the cloud only, not caused by this branch.
3. Real Voice try on the laptop with `face.joinName` true; keep it false in the repo until the user has heard the joins.
4. `check_plan_first` wants another AI's plan review: `python tools/plan_gate.py review voice-names` (needs Gemini or Codex; not in the cloud). The code review below is not that record.
5. Then mark the draft PR ready (independent code review done, see Done).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4c9c879c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/answerer.py` | first address word before a bare name | modified | check_voice_name_join 37 ok (cloud) | 9e5bf628 |
| `apps/voice/face_link.py` | a known face calls pre_name | modified | check_voice_name_join 37 ok (cloud) | 436ebe73 |
| `apps/voice/help/en.html` | Help: name joining | modified | web look not run (no browser in the cloud) | 3929fe30 |
| `apps/voice/help/ja.html` | Help: name joining | modified | web look not run (no browser in the cloud) | 3929fe30 |
| `apps/voice/help/th.html` | Help: name joining | modified | web look not run (no browser in the cloud) | 3929fe30 |
| `apps/voice/help/zh.html` | Help: name joining | modified | web look not run (no browser in the cloud) | 3929fe30 |
| `apps/voice/name_join.py` | join name WAV to answer WAV | added | check_voice_name_join 37 ok (cloud) | 5e6308b5 |
| `apps/voice/speaker.py` | join when the answer is cached; pre_name; sweep caches manner wording | modified | check_voice_name_join 37 ok (cloud) | uncommitted |
| `config/voice.json` | face.joinName false | modified | check_voice_name_join 37 ok (cloud) | 9e5bf628 |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-02-voice-name-join.md` | - | added | not run | 436ebe73 |
| `docs/experiments/experiment-records.md` | - | modified | not run | 436ebe73 |
| `docs/experiments/rule_check_trial.md` | - | modified | not run | uncommitted |
| `docs/systems/app-voice.md` | - | modified | not run | 436ebe73 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 436ebe73 |
| `docs/systems/qc.md` | - | modified | not run | 436ebe73 |
| `qc/checks/check_voice_name_join.py` | join, wiring and two-people cases | added | red before fix, 37 ok after (cloud) | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- 2027-01-02 cloud: `python qc/run_qc.py --quiet check_voice_name_join` 37 ok, `check_voice_teasing` 791 ok (run in the cloud).
- Independent review (Claude Opus, fresh context, argued against): APPROVE, one finding fixed: two people seen made a name sound ahead that no join could use; `pre_name` now skips it. Checked the cache key, the make() contract, threads, WAV edge cases and joinName false.
- Rule check (`tools/rule_check.py brief`): 3 found, 3 real: no check for the `FaceLink._saw` wiring (added), the 34 ok claim had no shown run (re-run above), Help web look not done (left for the PC).

## Next
1. The steps under Doing now, on the PC.

## Blocked
- A browser for the Help pictures (PC), and a person hearing the joins before `face.joinName` goes on.

## Tried
- Tried 2027-01-02 12:24:42 claude (normal): a code change - failed: still red: check_voice_name_join, check_voice_teasing
