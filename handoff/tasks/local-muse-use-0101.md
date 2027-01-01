# Muse on this PC compared with Opus 5.5, and the jobs it may take

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 20:30
Left: hard bugs on both models, record, rule line, PR
ETA-why: the 17 GB model needs 5 to 25 minutes per item
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-01 19:28 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 18:43 +0700
Branch: claude/local-muse-use-0101
Last commit: e3ae0228
Plan: -

## Goal
User, 2027-01-01: "เทียบความฉลาดด้วยก็ได้นะถ้าพอๆกับ Opus 5.5 ก็เอามาใช้กับงานเราได้เอาเช็คปัญหาเอาเขียนโค้ดอะไรก็ได้": compare the local Muse model with Opus 5.5, and if it is about as good use it for our work, to find problems and to write code.

## Requirements and decisions
- 2027-01-01, user in chat: any real gain counts; quality must not be worse. So the model gets the jobs it was measured good at, not every job.
- The model never commits. A stronger AI reads each diff and checks each suspicion.

## Doing now
1. `tools/local_ai.py`: new command `find FILE[:function] ...`. It asks the local model for the three most likely bugs of each piece and writes them to `.local/local_ai/suspects.md`. The prompt is the one that was measured.
2. `qc/checks/check_local_ai.py`: a test of that command with a made-up answer, no model needed.
3. `docs/ai_rules/packs/task_work.md`: one line that says which jobs go to the local model and who checks them. Built with `tools/build_ai_rules.py`.
4. `docs/experiments/experiment-records.md`: the comparison with Opus 5.5 (10 real bugs to fix, 10 pieces to search), small and 17 GB model, raw numbers.
5. `docs/changelog/entries/2027-01-01-local-muse-use-0101.md` and the built change log; `docs/systems/` if stale.
6. `handoff/tasks/local-muse-0101.md` and `handoff/tasks/no-min-gain-0101.md` closed: PR 792 and PR 789 are merged.

Checked with `check_local_ai`, `check_read_rules`, `check_plan_first`, then `run_qc.py --changed`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fddd87f2

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | e3ae0228 |
| `docs/ai_rules/packs/task_work.md` | - | modified | not run | e3ae0228 |
| `docs/changelog/entries/2027-01-01-local-muse-use-0101.md` | - | added | not run | e3ae0228 |
| `handoff/tasks/local-muse-0101.md` | - | deleted | not run | 490a025c |
| `handoff/tasks/no-min-gain-0101.md` | - | deleted | not run | 490a025c |
| `qc/checks/check_local_ai.py` | - | modified | not run | uncommitted |
| `tools/local_ai.py` | - | modified | not run | uncommitted |

## Facts found
- Bench folders on this PC only: `D:/local-ai/repo_bench` (bugs to fix), `D:/local-ai/review_bench` (pieces to search, `answers.jsonl` holds every answer).

## Done
- nothing yet

## Next
1. Write the `find` command, then wait for the hard bugs of the small model.

## Blocked
- nothing
