# The local model works small jobs by itself while the PC is free

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-02 05:30
Left: real pause tries, experiment record, QC, review, merge
ETA-why: the tries need the graphics card alone and QC waits for its place behind other runs
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-02 03:16 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 02:34 +0700
Branch: claude/local-ai-idle-0101
Last commit: 93c7f5f3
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
3. `tools/ai_watch.py`, `tools/limitwatch/watcher.py`, `tools/rc_watchdog.ps1`, `config/ai_watch.json`: AI Watch starts it.
4. `tools/handoff.py`: its jobs on the board, text and data.
5. `docs/ai_rules/packs/task_work.md`, `docs/systems.json`, change log entry, `docs/experiments/experiment-records.md`, `tools/shared_rules/checked.txt` (friend rules read again after the rule line).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0fec3403

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_watch.json` | - | modified | not run | 34f66c61 |
| `docs/CHANGELOG.md` | - | modified | not run | 34f66c61 |
| `docs/ai_rules/packs/task_work.md` | - | modified | not run | 34f66c61 |
| `docs/changelog/entries/2027-01-01-local-ai-idle-0101.md` | - | added | not run | 34f66c61 |
| `docs/systems.json` | - | modified | not run | 34f66c61 |
| `docs/systems/agents.md` | - | modified | not run | 34f66c61 |
| `docs/systems/ai-watch.md` | - | modified | not run | 34f66c61 |
| `docs/systems/app-voice.md` | - | modified | not run | 34f66c61 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 34f66c61 |
| `docs/systems/qc.md` | - | modified | not run | 34f66c61 |
| `qc/checks/check_local_ai.py` | - | modified | not run | 1d97413e |
| `qc/checks/check_pc_free.py` | - | added | not run | 93c7f5f3 |
| `tools/ai_watch.py` | - | modified | not run | 34f66c61 |
| `tools/handoff.py` | - | modified | not run | 1d97413e |
| `tools/limitwatch/watcher.py` | - | modified | not run | 34f66c61 |
| `tools/local_ai.py` | - | modified | not run | 1d97413e |
| `tools/pc_free.py` | - | added | not run | 93c7f5f3 |
| `tools/rc_watchdog.ps1` | - | modified | not run | 34f66c61 |
| `tools/shared_rules/checked.txt` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Checks on 2027-01-01 21:58: check_local_ai 47 passed, check_pc_free 19, check_ai_watch 67.
- A `magnitude serve` service keeps running after any `magnitude` command and uses no graphics memory; `magnitude models stop` frees the card in 0.7 s.
- Bench files on this PC: `D:/local-ai/review_bench` (`mem.py` parts B and C, `long.py` without its wait are not run yet).

## Done
- Everything of steps 1 to 4 is written and pushed.

## Next
1. Keep the jobs without a check (code and tests are done); add them to the doc line and the change log entry. Measured: 7 task files summed up in 151 s, one missing file named as missing; compare that answer with the files. Add the `watch-log` job again (its file was removed at 22:56).
2. Measure the 17 GB model on the CPU only against the normal split, then `long.py`.
3. Merge main here (PR 794 is merged), experiment record, real pause tries, `run_qc.py --changed`, PR.
4. PR for `claude/end-guard-lines-0101`.

5. Real middle jobs for Muse (see the decision of 22:02); then the routing line in `docs/ai_rules/packs/task_work.md` and the model config.

## Blocked
- nothing
