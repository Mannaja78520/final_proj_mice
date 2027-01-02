# Muse and the tests take turns on the graphics card

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: normal
Kind: project
Conversation: e04f0e06
Lease-until: 2027-01-02 13:06 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 12:21 +0700
Branch: claude/muse-loop
Last commit: -
Plan: -

## Goal
User, 2027-01-02 12:19: "ถ้าไม่อยากให้ทับเราไม่ห่วงเรื่องเวลาก็เอาแบบนี้ได้นะ โหลด Muse ใส่ทำๆๆๆ เขียนเทสๆๆๆๆ ระหว่างเทส ระหว่าง QC อะไรก็ถอด Muse ปล่อยมันรันเองๆๆๆ ... ผ่าน AI_watch แบบตั้งให้คอยตามเทสนั้นๆหรือ qc นั้นๆ แล้วพอเสร็จหรือติดปัญหาค่อยโหลด Muse มาใหม่แล้วก็เช็คทำงานต่อวนๆๆๆ".
Muse writes, leaves the graphics card, the test or QC runs alone, and Muse comes back with the result, again and again until green. So it can also take work whose test needs the graphics card (Voice first).

## Requirements and decisions
- 2027-01-02, user in chat: time does not matter, not sharing the card does. So the model always leaves before a test, also before a short one.
- 2027-01-01, user in chat (kept): only while the PC is free, and it stops for a game or a person.

## Objections
- Today the model itself runs QC in the middle of its talk (`tools/local_ai.py`, `command`) and holds 8.7 GB of the card meanwhile. So the loop cannot be added around it: the model must lose the right to run the check.
- "AI Watch follows the test": the program that AI Watch starts (`run --free`) can wait for the test itself, and AI Watch starts it again when it was cut off. A second follower inside AI Watch would add nothing.
- The test may use the card through another program (Ollama for Voice). `tools/pc_free.py` would call that a stranger and stop the test, so graphics load must not count during the test. Keyboard, game controller, full screen and charger still do.
- A loop without an end costs a night: a limit of rounds, and it ends when the model changes nothing.
- Muse may now write tests too, but it must not change the test that judges it.

## Doing now
1. `qc/checks/check_local_ai.py`: the turns, red first.
2. `tools/local_ai.py`: write turn, leave the card, test, come back; `add --test "<command>"` beside `--check`.
3. Try it for real on the card with two jobs, one whose test uses the card. Numbers in `docs/experiments/experiment-records.md`.
4. `docs/ai_rules/packs/task_work.md` (what a job may be), `tools/shared_rules/checked.txt`, `docs/experiments/rule_check_trial.md`, change-log entry, `docs/CHANGELOG.md`.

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
- Turns, `--test` and `--own-check` in `tools/local_ai.py`; `check_local_ai` 77 asserts green, red with the old file.
- Rule sentence in `docs/ai_rules/packs/task_work.md`, change-log entry.

## Next
1. Read `D:/local-ai/load_time.log` (load time + trial job `trial-gpu`, waits for a free card), write the numbers in `docs/experiments/experiment-records.md`.
2. `python qc/run_qc.py --changed --quiet`, review by Gemini, push, PR with auto-merge.
3. Split the backlog on the board; Muse jobs into the queue, Gemini or Codex reads each diff.

## Blocked
- nothing
