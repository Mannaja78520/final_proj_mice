# Camera greetings: right question ending and several lines

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: waiting for provider capacity
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20261227185525
Lease-until: 2026-12-27 19:40 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 18:55 +0700
Branch: claude/greet-kha-lines-1227
Last commit: 08ba37cf
Plan: -

## Goal
User, 2026-12-27: "greeting ทำไมใช้ ค่ะ ทำไมไม่ใช้ คะ มันความธรรมชาติต่างกันนะ อ่าวคุณแมนกลับมาแล้วหรอคะ งี้สิ หลายๆ คำเลย"

## Requirements and decisions
- 2026-12-27, user (thread): question-style greetings, many wordings; คะ after questions and นะ, ค่ะ after statements.
- 2026-12-27, user (thread): the new MICE pronunciation (ไมซ์ส์) is liked; keep it.
- Decided by Claude: no rule for a particle right after a called name, because a statement can end the same way; no shipped line needs it.

## Doing now
Stopped 2026-12-27 18:25 +07: Claude weekly quota about 1% left (resets 2026-12-29 20:00). Code, texts, page, Help and tests are written.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 08ba37cf

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/help/en.html` | - | modified | not run | uncommitted |
| `apps/faces/help/ja.html` | - | modified | not run | uncommitted |
| `apps/faces/help/th.html` | - | modified | not run | uncommitted |
| `apps/faces/help/zh.html` | - | modified | not run | uncommitted |
| `apps/faces/index.html` | - | modified | not run | uncommitted |
| `apps/faces/lang/en.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/th.json` | - | modified | not run | uncommitted |
| `apps/faces/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/faces/rules.json` | - | modified | not run | uncommitted |
| `apps/faces/rules.py` | - | modified | not run | uncommitted |
| `apps/voice/answerer.py` | - | modified | not run | uncommitted |
| `apps/voice/speaker.py` | - | modified | not run | uncommitted |
| `config/voice.json` | - | modified | not run | uncommitted |
| `qc/checks/check_faces_greet.py` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_intents.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `apps/faces/rules.py` `decide` / `Greeter._choose`: wording has one greeting per line; one is picked, never the same twice running.
- `apps/voice/speaker.py` `one_particle` + `config/voice.json` `answer.askWords` / `tellWords`: ค่ะ -> คะ by sentence type.
- Audio, voice B, 17 lines x 3 seeds = 51 clips read back by Thai Whisper: endings as asked in 49. The two misses: "มาแล้วหรอคะ สวัสดีค่ะ" (last words lost, 1 of 3) and "จะกลับแล้วหรอคะ" (1 of 3).
- Trial of replacements, 6 wordings x 3 names x 2 seeds = 36 clips: 33 as asked. "จะกลับแล้วหรอคะ" heard as "หรอกค่ะ" in 2 of 6, "ยินดีต้อนรับนะคะ" missed 1 of 6; "อ้าว คุณ… มาแล้วหรอคะ" and "เดินทางกลับดีๆ นะคะ" 6 of 6. Shipped lines now use the clean ones.
- Pitch, 4 lines x 5 seeds x 2 endings (40 clips), last third of the last syllable against the line median: คะ -1.2 to +3.7 semitones (6 readings near +15 are tracker errors); ค่ะ -5.3 to -10 in 18 of 20, the others -0.5 and -1.2. The later pitch run on whole lines cuts phrases wrongly in places; do not use its mid-line values.
- Raw data on this PC only: `.local/voice_samples/wording-1227/real/kha/` (`lines_heard.json`, `lines2_heard.json`, `lines.json`).

## Done
- Nothing merged from this task yet. Before the last wording change: faces_greet, voice_intents, voice_people, voice_answers, faces_front and faces_rules QC passed.
- PR 753 (earlier docs) merged 2026-12-27.

## Next
1. Look at the faces page for real: `python tools/web_look.py shoot --page "/<faces page>"`, then review and answer; 390 and 1280 px, long lines, console errors.
2. Put the audio numbers above in `docs/experiments/experiment-records.md`.
3. `python tools/changelog.py new greet-kha-1227 "<title>" --kind improved --area <area>`, `changelog.py build`, `python qc/run_qc.py --changed --quiet`, push.
4. Open the PR, label auto-merge, follow to merge. Then fast-forward the main checkout (others own its dirty `config/gacha.json`), restart the face watcher (port 8769) and voice helper, rebuild MiceHub.exe if needed, send the user samples.

## Blocked
- Claude quota until 2026-12-29 20:00 +07; another AI can continue from Next.
