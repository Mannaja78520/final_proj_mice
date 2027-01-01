# The local model works small jobs by itself while the PC is free

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 21:02 +0700
Branch: claude/local-ai-idle-0101
Last commit: -
Plan: -

## Goal
User, 2027-01-01 (20:59 to 21:57): the model on this PC (Muse) works small and medium routine jobs by itself, but only while the PC is really free; it stops for a game or a person, gives the graphics memory back, and goes on later. AI Watch starts it. Every code job has a test that is red first. It may also do jobs without a check.

## Requirements and decisions
- 2027-01-01, user in chat: work only when the PC is free, AI Watch decides; new work brings its own test; hard work and planning stay with the cloud models.
- 2027-01-01, user in chat: "ได้ก็ช่วยงานที่ไม่มีเช็คอะไรได้เลยนะ". Jobs without a check only read and answer; the answer is marked "nobody checked it". Never a code change.
- 2027-01-01 22:02, user in chat: use Muse for middle jobs too, like Sonnet, Haiku or GPT Terra. Only small fixes are measured so far, so first give it real middle jobs (red test first, diff read by a stronger AI), write down result and time, and keep the routing where it holds up.
- Prasan needs no change: its Board tab reads `tools/handoff.py board --json`, which now also lists the jobs of the local model.

## Doing now
1. `tools/pc_free.py`, `qc/checks/check_pc_free.py`: is the PC free (input, game, graphics load, memory).
2. `tools/local_ai.py`, `qc/checks/check_local_ai.py`: queue, pause and go on, `run --free`, reading jobs, `read`, `rows`, `release`.
3. `tools/ai_watch.py`, `tools/limitwatch/watcher.py`, `tools/rc_watchdog.ps1`, `config/ai_watch.json`: AI Watch starts it.
4. `tools/handoff.py`: its jobs on the board, text and data.
5. `docs/ai_rules/packs/task_work.md`, `docs/systems.json`, change log entry, `docs/experiments/experiment-records.md`.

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
- Checks on 2027-01-01 21:58: check_local_ai 47 passed, check_pc_free 19, check_ai_watch 67.
- A `magnitude serve` service keeps running after any `magnitude` command and uses no graphics memory; `magnitude models stop` frees the card in 0.7 s.
- Bench files on this PC: `D:/local-ai/review_bench` (`mem.py` parts B and C, `long.py` without its wait are not run yet).

## Done
- Everything of steps 1 to 4 is written and pushed.

## Next
1. After the reboot: `python tools/local_ai.py list`, then `run stale-tasks` and `run watch-log` (the first was stopped in the middle on purpose; `run` resumes it, a real try of pause and go on). Judge both answers.
2. Measure the 17 GB model on the CPU only against the normal split, then `long.py`.
3. Merge main and PR 794 here, doc line for reading jobs, experiment record, real pause tries, `run_qc.py --changed`, PR.
4. PR for `claude/end-guard-lines-0101`; follow PR 794 (body text in `D:/local-ai/rules/pr_use.md`, its `QCRESULT` must be filled).

5. Real middle jobs for Muse (see the decision of 22:02); then the routing line in `docs/ai_rules/packs/task_work.md` and the model config.

## Blocked
- nothing
