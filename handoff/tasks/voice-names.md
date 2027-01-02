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
Updated: 2027-01-02 12:44 +0700
Branch: claude/voice-names
Last commit: -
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
- No gain for a new model answer: synthesis takes ~0.45 s whatever the length, so only an answer already on disk helps (trial, splice.py against apps/voice/tts_omni/server.py on 127.0.0.1:8780).
- A name said alone is slower: พุฒิพงศ์ joined 2.98 s against 2.42 s whole; loudness differed up to 5.5 dB before matching (same trial).
- A name take sometimes needs a second try (~1 s), so it is made when the face is seen.
- The saved-answer sweep (apps/voice/speaker.py sync_faq_audio) made the raw answer while /ask says manner_saved(answer) (apps/voice/service.py): the ready sound was missed. Fixed here.

## Doing now
2027-01-02: Claude's weekly quota is 98% used, handing over. Code works (check_voice_name_join 34 ok; real helper timings in docs/experiments/experiment-records.md). Left, in order:
1. `python qc/run_qc.py --changed --quiet` (last run before the fake-class fix: 18 fails; the helper/hub ones showed MemoryError while the local model held memory, not re-run since). After any QC run: `git checkout -q -- apps/camera/index.html apps/voice/index.html apps/voice/index.legacy.html main_python/web nong/main_python_set_nong/web`.
2. Help text changed in apps/voice/help/*.html: run the web skills, `python tools/web_look.py shoot --page "/help"`, `review`, add `Web skills:` to the change-log entry, `python tools/changelog.py build`.
3. `python tools/rule_check.py brief` to another AI, then `record`.
4. Draft PR with auto-merge. Keep face.joinName false until the user has heard the joins.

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

## Tried
- Tried 2027-01-02 12:24:42 claude (normal): a code change - failed: still red: check_voice_name_join, check_voice_teasing
