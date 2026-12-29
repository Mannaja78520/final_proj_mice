# Voice: playful manner teases with prepared lines

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 03:08 +0700
Branch: claude/voice-teasing-lines-1225
Last commit: -
Plan: -

## Goal
User 2026-12-24 (thread "Make voice natural and playful"): the robot should be able to tease the person it talks to.

## Requirements and decisions
- 2026-12-25, project thread: teasing only for small talk; information questions stay with saved answers and the model. Only under the playful manner; the default manner is unchanged. Lines are editable data. Never about looks; a name only for a registered person; not the same line twice in a row.

## Doing now
Plan (file: why; how it is checked):
- `config/voice_teasing.json`: the topics and prepared lines; `qc/checks/check_voice_teasing.py` asserts matching, no looks words, no repeat.
- `apps/voice/teasing.py` (new), `apps/voice/answerer.py`, `apps/voice/service.py`, `apps/voice/speaker.py`: match small talk, answer with source "lines"; old character copies of the styles still get the answer block; same check plus `check_voice_styles`.
- `config/voice_styles.json`: `"lines": true` on the playful manner only.
- `apps/voice/app.js` and its built pages `apps/voice/index.html`, `apps/voice/index.legacy.html` (they hold the badge), `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/ja.html`, `apps/voice/help/zh.html`: badge for a prepared line and four-language Help; real pictures with `tools/web_look.py`.
- `docs/experiments/experiment-records.md`: unseen-question numbers. `docs/systems.json` and the built `docs/systems/app-voice.md`, `docs/systems/qc.md`: ownership of the new files.
- `docs/changelog/entries/2026-12-25-voice-teasing-lines.md`, `docs/CHANGELOG.md`: the change log.

## File status
See the plan above; `python tools/handoff.py sync` fills the table.

## Next
1. QC --changed green, push, PR with auto-merge.

## Blocked
- nothing

## Plan review
- Round 1, claude: CHANGES
  - 1. **Wrong order in `apps/voice/service.py:952`.** The prepared line runs before the `faqAskAgain` check at line 960. If a misheard information question scores in that unsure range, the visitor gets a joke, not "say it again". Move the prepared-line step after that check, or allow it only when `score < again`.
  - 2. **Information questions get teased.** The `never` list in `config/voice_teasing.json` misses words like "แถวนี้", "มีอะไร", "บ้าง" and "แนะนำ". So "หิว แถวนี้มีอะไรกินบ้าง" and "ที่นี่มีอะไรเล่นบ้าง" get a joke when no saved answer matches. This breaks the rule that information questions go to the model. Add these words, plus a test case in `qc/checks/check_voice_teasing.py`.
  - 3. **Wrong file named for the badge.** The plan says `apps/voice/app.js`. The "prepared line" badge is actually in `apps/voice/index.html:1132`, `:1461`, `:1608` and in `index.legacy.html`. Fix the plan's file list.
  - 4. **Uncommitted changes outside the plan.** The worktree has changes in `apps/camera/index.html`, `main_python/web/help.html`, `main_python/web/hub.html`, `nong/main_python_set_nong/web/*` and every `docs/systems/*.md`. These may be someone else's work or files the build rewrote. Look at the diff of each one before staging. Do not stage them all at once.
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: CHANGES
  - Round 1 points 1–3 are fixed in the code. Two new problems:
  - 1. **Information questions still get a joke.** The `never` list in `config/voice_teasing.json:12` has no "ใคร", "ยังไง" or "อย่างไร". It blocks "อะไร" only inside "มีอะไร". The thanks topic matches "ขอบคุณ" anywhere in the sentence, and sentences can be up to 80 characters. So "ขอบคุณค่ะ ใครเป็นคนสร้างน้อง" and "ขอบคุณ แล้วงานนี้จัดเพื่ออะไร" both get the thanks joke. The bye topic ("ไปก่อน") has the same problem.
  - Add those question words to `never`. Do not add bare "อะไร": it would break the match words "อยากกินอะไร", "เล่นอะไร" and "ทำอะไรอยู่".
  - Give the thanks and bye topics their own short length limit.
  - Put both example sentences into `qc/checks/check_voice_teasing.py`.
  - 2. **A test the plan promises is missing.** Plan line 23 says `check_voice_teasing.py` checks that no line uses looks words, but `qc/checks/check_voice_teasing.py:14-58` never does. Right now only a comment in the JSON enforces "never about looks". Add a check that scans every line for looks words (หล่อ, สวย, อ้วน, ผอม, แก่ and similar).
  - (a fresh chat of the writer's own AI: no other one was free)

Plan decision: claude (writer) - both round 2 points are correct and are fixed as asked (question words in `never`, short limit for thanks and bye, looks-word test, both example sentences); no open disagreement. Reviewer was the writer's own AI: no other was available.
