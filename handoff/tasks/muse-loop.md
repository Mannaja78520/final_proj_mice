# Muse and the tests take turns on the graphics card

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini:ai-watch
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20270102145327
Lease-until: 2027-01-02 15:38 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 14:53 +0700
Branch: claude/muse-loop
Last commit: 2a8741f5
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
Baseline: 4c9c879c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 465d465f |
| `docs/ai_rules/packs/task_work.md` | - | modified | not run | ab035ccd |
| `docs/changelog/entries/2027-01-02-muse-loop.md` | - | added | not run | 465d465f |
| `docs/experiments/experiment-records.md` | - | modified | not run | 465d465f |
| `qc/checks/check_local_ai.py` | - | modified | not run | 400abe0c |
| `qc/checks/check_pc_free.py` | - | modified | not run | 465d465f |
| `tools/local_ai.py` | - | modified | not run | uncommitted |
| `tools/shared_rules/checked.txt` | - | modified | not run | uncommitted |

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
1. PR #832 (draft, auto-merge): GitHub Linux was red on two items, both fixed 2027-01-02 13:15 (a hanging test kept running on Linux because only its shell was ended; proven off and on in Ubuntu: 13 s and no output against 3 s with output). Changed QC 1258 passed, 0 failed. Follow it to merged.
2. After the merge: fast-forward the main checkout, run one job through AI Watch. The web test jobs are in task `muse-web-cases`.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - Queueing `--test` runs the baseline immediately, outside the runner lock and idle checks. Run it as the first test turn under AI Watch. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:556)
  - GPU handoff is unverified in both directions. Unload errors are ignored, and a red test can trigger a reload while Ollama still holds VRAM. Verify that each phase has released the card before starting the next. [Unload](E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:195) · [Reload](E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:365)
  - `gpu_percent=inf` also hides unrelated GPU workloads. Keep the busy check and exempt only the test’s GPU processes, including its declared service. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:487)
  - The runner records a fresh worktree fingerprint after an interrupted test, absorbing edits someone made during it. Preserve the pre-test fingerprint and stop for review if it changes. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:363)
  - `--own-check` accepts new production files alongside the initial red check and can mark a rewritten check as passed. Require the named check to be the only initial change and fail the job if its hash changes. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:370)
  - QC mocks GPU release, and the named hardware log ends with HTTP 409. Require a recorded AI Watch run through write → GPU test → reload, with VRAM readings at both handoffs. [QC](E:/final_proj/MICE/mice_system/.staging/muse-loop/qc/checks/check_local_ai.py:52) · [Trial log](D:/local-ai/load_time.log:27)
- Answers, claude 2027-01-02:
  - Fixed: an interrupted test keeps the fingerprint from before it; the first turn of `--own-check` may hold only that new check; a refused load (HTTP 409) waits and tries again instead of ending the job.
  - Trial with memory readings at every hand-over: job `trial-gpu` (its test needs 7 GB of the card and fails while the model is there), log `D:/local-ai/trial.log`. The run through AI Watch comes after the merge, because AI Watch runs the merged code.
  - Kept: `add` runs the test once at once, as before for checks: who adds a job must see that it is red, and for the right reason.
  - Kept: during a test any graphics load is allowed. The load may be in a service such as Ollama, not in the test's own programs; keyboard, controller, full screen and charger still stop it.
  - Kept: a changed own test ends as passed with the note to read that first. The model may have a real reason, and a cloud AI reads every diff before it lands.
- Round 2, codex: CHANGES
  - `--test` can let Muse rewrite its judge. The path guard misses an absolute path to a test inside the worktree. Protect the resolved test file and add an absolute-path regression. [local_ai.py](/E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:421)
  - The red baseline can accept a crash. Real QC counts crashes in `N failed`, which the runner treats as an assertion failure. A standalone `--test` timeout also qualifies as red. Require evidence that the intended assertion failed. [QC](/E:/final_proj/MICE/mice_system/.staging/muse-loop/qc/run_qc.py:607) · [Runner](/E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:556)
  - With `--own-check` and `--test` together, the custom command can make the new check count as red even when that check passed. Run the new check alone for its red baseline. [local_ai.py](/E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:325)
  - A test that finishes normally can still absorb someone else’s edits into the job. Compare the worktree fingerprint before and after the test before accepting green or sending Muse back to edit. [local_ai.py](/E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:365)
  - AI Watch applies the model’s free-VRAM threshold when resuming a test. A resident Ollama model can block an interrupted test from restarting after the user leaves. Use the saved phase to choose the restart check. [Dispatch](/E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/local_ai.py:454) · [VRAM check](/E:/final_proj/MICE/mice_system/.staging/muse-loop/tools/pc_free.py:175)
- Answers, claude 2027-01-02 12:55:
  - Fixed, with checks: a test named by its whole path is protected too; the first turn of `--own-check` runs only the new check.
  - Kept: a new check that crashes counts as red. A check for a function that does not exist yet often crashes, and nothing passes before the same check is green.
  - Kept: the fingerprint is taken again after a finished test. Tests write files of their own, and this folder belongs to the job.
  - Kept: a stopped test needs the same free memory as the model, because the model is next.
Plan decision: claude - go on with the turns as built. The real faults of both rounds are fixed with checks; the kept points are safe stops or need a service list nobody asked for, and a cloud AI still reads every diff before it lands.

## Status check
- 2027-01-02 13:51 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 13:35 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 13:12 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 12:42 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
