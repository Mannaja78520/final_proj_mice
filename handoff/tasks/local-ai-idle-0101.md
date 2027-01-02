# The local model works small jobs by itself while the PC is free

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Late: missed 2027-01-02 07:30: real use showed more faults, all fixed; the last QC waits its turn (was left: last QC, ready, merge)
ETA: 2027-01-02 08:45
Left: last QC, ready, merge
ETA-why: real use showed more faults, all fixed; the last QC waits its turn
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-02 08:27 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 07:49 +0700
Branch: claude/local-ai-idle-0101
Last commit: 8d7a887f
Plan: -

## Goal
User, 2027-01-01 (20:59 to 21:57): the model on this PC (Muse) works small and medium routine jobs by itself, but only while the PC is really free; it stops for a game or a person, gives the graphics memory back, and goes on later. AI Watch starts it. Every code job has a test that is red first. It may also do jobs without a check.

## Requirements and decisions
- 2027-01-01, user in chat: work only when the PC is free, AI Watch decides; new work brings its own test; hard work and planning stay with the cloud models.
- 2027-01-01 22:55, user in chat: "Muse ไม่ได้ใช้แทนทุกงานทุกงานเดิมก็แบบเดิมแต่ Muse มาช่วยแค่เรื่องทำงานเขียนโค้ดเนอะ". Muse only helps with code work (also middle jobs); all other work stays with the AIs that do it now. It replaces no other AI.
- 2027-01-01 22:56, user in chat: "ก็ได้นะถ้าไม่ติดอะไรจะได้ไม่เปลืองถ้าเครื่องว่างก็ใช้". Jobs without a check (log summaries, drafts) are allowed after all, when the PC is free, to save cloud quota. They only read and answer; the answer is marked "nobody checked it".
- 2027-01-01 22:02, user in chat: use Muse for middle jobs too, like Sonnet, Haiku or GPT Terra. Only small fixes are measured so far, so first give it real middle jobs (red test first, diff read by a stronger AI), write down result and time, and keep the routing where it holds up.
- Prasan needs no change: its Board tab reads `tools/handoff.py board --json`, which now also lists the jobs of the local model.

## Objections
- "Only when the PC is really free" cannot be read from the keyboard alone: a film, a gamepad, the voice or the face recognition run without it. So `tools/pc_free.py` also reads how much every other program works on a graphics chip, the charger and a full screen.
- The model does not fit beside a game (8.7 GB of 12 GB), so pausing is not enough: the memory must be given back (`release` in `tools/local_ai.py`).
- The laptop overheats its USB ports when two heavy loads run (PR #747, found 2027-01-02), so no job starts beside a big QC run.
- A passed check is not proof that a change is right, so nothing is committed by the model; a stronger AI reads the diff.

## Doing now
1. `tools/pc_free.py`, `qc/checks/check_pc_free.py`: is the PC free (input, game, graphics load, memory).
2. `tools/local_ai.py`, `qc/checks/check_local_ai.py`: queue, pause and go on, `run --free`, reading jobs, `read`, `rows`, `release`.
3. `tools/ai_watch.py`, `tools/limitwatch/watcher.py`, `tools/rc_watchdog.ps1`, `config/ai_watch.json`, `qc/checks/check_late_challenge.py`, `qc/checks/check_idle_improve.py` (their stand-in watcher gets settings): AI Watch starts it.
4. `tools/handoff.py`: its jobs on the board, text and data.
5. `docs/ai_rules/packs/task_work.md`, `docs/systems.json`, change log entry, `docs/experiments/experiment-records.md`, `docs/archive/tasks_done.md`, `tools/shared_rules/checked.txt` (friend rules read again after the rule line).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 2a6ffbc9

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_watch.json` | switch `local_jobs` | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 78f0d69d |
| `docs/CHANGELOG.md` | generated | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 1b1cce83 |
| `docs/ai_rules/packs/task_work.md` | which jobs go to the local model | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 8d7a887f |
| `docs/archive/tasks_done.md` | closed local-muse-use-0101 | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 96a4bb02 |
| `docs/changelog/entries/2027-01-01-local-ai-idle-0101.md` | change log entry | added | `run_qc.py --changed` green 2027-01-02 03:10 | 1b1cce83 |
| `docs/experiments/experiment-records.md` | search, memory and pause results | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 8d7a887f |
| `docs/experiments/rule_check_trial.md` | one checker row | modified | `run_qc.py --changed` green 2027-01-02 03:10 | ca313f5f |
| `docs/systems.json` | new file and checks | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `docs/systems/agents.md` | generated | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `docs/systems/ai-watch.md` | generated | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `docs/systems/app-voice.md` | generated | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `docs/systems/motion-smooth.md` | generated | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `docs/systems/qc.md` | generated | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `handoff/tasks/local-muse-use-0101.md` | closed | deleted | `run_qc.py --changed` green 2027-01-02 03:10 | 96a4bb02 |
| `qc/checks/check_idle_improve.py` | stand-in watcher gets settings | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 740e07ea |
| `qc/checks/check_late_challenge.py` | stand-in watcher gets settings | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 740e07ea |
| `qc/checks/check_local_ai.py` | queue, pause, reading jobs | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 78f0d69d |
| `qc/checks/check_pc_free.py` | free or busy PC | added | `run_qc.py --changed` green 2027-01-02 03:10 | 94c57937 |
| `tools/ai_watch.py` | starts the jobs | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `tools/handoff.py` | jobs on the board | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 1d97413e |
| `tools/limitwatch/watcher.py` | waiting jobs count as work | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 34f66c61 |
| `tools/local_ai.py` | queue, pause and go on, find --again | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 78f0d69d |
| `tools/pc_free.py` | is the PC free | added | `run_qc.py --changed` green 2027-01-02 03:10 | 94c57937 |
| `tools/rc_watchdog.ps1` | counts waiting jobs | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 632595ff |
| `tools/shared_rules/checked.txt` | rules read again | modified | `run_qc.py --changed` green 2027-01-02 03:10 | 8d7a887f |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Checks on 2027-01-01 21:58: check_ai_watch 67 passed; 2027-01-02 02:49: check_local_ai 62, check_pc_free 34, check_rc_watchdog 46, 0 failed.
- A `magnitude serve` service keeps running after any `magnitude` command and uses no graphics memory; `magnitude models stop` frees the card in 0.7 s.
- Bench files on this PC: `D:/local-ai/review_bench` (`mem.py` parts B and C, `long.py` without its wait are not run yet).

## Done
- Everything of steps 1 to 4 is written and pushed.

## Next
1. Real try to the end (`D:/local-ai/rules/try1.py`, job `watch-log`) as soon as `tools/pc_free.py` says free; write it in the records.
2. `run_qc.py --changed --quiet`, draft PR, ready, follow to merged; update the main checkout; see AI Watch start a job by itself.
3. Three real middle jobs (`mid-json`, `mid-links`, `mid-parent`, clones in `D:/local-ai/mid`, made by `D:/local-ai/rules/mid_add.sh`): compare with the merged versions of Sonnet and Gemini, then the routing line in `docs/ai_rules/packs/task_work.md`.
4. Trials for the records, one heavy thing at a time: `D:/local-ai/review_bench/cpu.py`, then `long.py`.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - Heavy QC can start after Muse and run alongside it. The plan cites USB data loss under that load. Coordinate with the QC runner and test both start orders. [pc_free.py](tools/pc_free.py#L113) · [run_qc.py](qc/run_qc.py#L955)
  - A queued job can edit a branch after another worker advances it. The saved commit is used for board visibility but never checked before editing. Reject stale jobs and test a commit made after enqueue. [local_ai.py](tools/local_ai.py#L289)
  - The pause fingerprint misses content edits to existing untracked files. Include their contents and test that a teammate’s edit blocks resume. [local_ai.py](tools/local_ai.py#L84)
  - Reusing a job name can overwrite an unread answer, and `read` can return the old answer and mark the replacement read. Reserve unread names and require `answered` before reading. [local_ai.py](tools/local_ai.py#L448)
  - Enqueue accepts any nonzero QC exit as a red test, including a runner refusal. Require evidence that the intended assertion failed. [local_ai.py](tools/local_ai.py#L456) · [run_qc.py](qc/run_qc.py#L983)
  - The hardware record proves stopping, but does not show a game launching or the same job resuming and finishing. Add one end-to-end run that verifies both and measures VRAM release. [experiment-records.md](docs/experiments/experiment-records.md#L5330)
  - The rule already routes every eligible middle job to Muse before the planned middle-job trials. Gate that routing on reviewed trial results. [task_work.md](docs/ai_rules/packs/task_work.md#L28)
  - Answer, claude: 1 to 5 and 7 taken, each code point with a check. 1: a job now also stops when a QC run of somebody else starts. 7: the rule says small jobs only until the trials of step 5 are in the records. 6: stopping was tried for real; going on and finishing is the next real try, as soon as the PC is free, and is written in the records before the PR leaves draft.
- Round 2, codex: CHANGES
  - `run --free` trusts AI Watch’s earlier idle check. If the model service is already up, it can start work before sampling activity. Recheck idleness in the worker before loading the model and between jobs. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/local-ai-idle-0101/tools/local_ai.py:389)
  - An idle-probe exception during startup can leave the newly launched model server running and holding VRAM. Add guaranteed cleanup and test a probe that raises after launch. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/local-ai-idle-0101/tools/local_ai.py:145)
  - A hard stop leaves a resumable job with an empty worktree fingerprint, so the next run can edit over someone’s intervening changes. Require review before resuming after a hard stop and test that recovery path. [local_ai.py](E:/final_proj/MICE/mice_system/.staging/local-ai-idle-0101/tools/local_ai.py:293)
  - A windowed game played with a controller can look idle below the GPU threshold. The tests explicitly allow 8% usage. Add a controller-activity check and test that case. [check_pc_free.py](E:/final_proj/MICE/mice_system/.staging/local-ai-idle-0101/qc/checks/check_pc_free.py:44)
  - The watchdog treats queued Muse jobs as active even when `local_jobs.enabled` is false, so it repeatedly launches AI Watch just to decline startup. Honor the setting in the watchdog and test with a pending job. [rc_watchdog.ps1](E:/final_proj/MICE/mice_system/.staging/local-ai-idle-0101/tools/rc_watchdog.ps1:252)
  - Move `long.py` out of the merge sequence. It imports from another checkout and measures context size and SSD cache, so it cannot verify this branch’s pause and resume behavior. [long.py](D:/local-ai/review_bench/long.py:4)
  - Answer, claude: 2, 3, 4 and 5 taken, 2 to 4 with a check. 1 not taken: the worker looks again within 3 to 6 s and then stops, which is the same as for a person who comes back a moment later. 6 right: `long.py` and the CPU measurement are trials for the records, they do not decide the merge.
Plan decision: claude - go on with this design; eleven of the thirteen points are in the code, one waits for the real try, one (a second idle look in the worker) is answered by the stop within 6 s
