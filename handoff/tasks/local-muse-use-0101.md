# Muse on this PC compared with Opus 5.5, and the jobs it may take

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 20:30
Left: hard bugs on both models, record, rule line, PR
ETA-why: the 17 GB model needs 5 to 25 minutes per item
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-01 20:32 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 19:47 +0700
Branch: claude/local-muse-use-0101
Last commit: 97b5a63a
Plan: -

## Goal
User, 2027-01-01: "เทียบความฉลาดด้วยก็ได้นะถ้าพอๆกับ Opus 5.5 ก็เอามาใช้กับงานเราได้เอาเช็คปัญหาเอาเขียนโค้ดอะไรก็ได้": compare the local Muse model with Opus 5.5, and if it is about as good use it for our work, to find problems and to write code.

## Requirements and decisions
- 2027-01-01, user in chat: any real gain counts; quality must not be worse. So the model gets the jobs it was measured good at, not every job.
- The model never commits. A stronger AI reads each diff and checks each suspicion.

## Doing now
1. `tools/local_ai.py`: new command `find FILE[:function] ...`; `finder.json` names a stronger model of this PC; new files count as open changes. It asks the local model for the three most likely bugs of each piece and writes them to `.local/local_ai/suspects.md`. The prompt is the one that was measured.
2. `qc/checks/check_local_ai.py`: a test of that command with a made-up answer, no model needed.
3. `docs/ai_rules/packs/task_work.md`: one line that says which jobs go to the local model and who checks them. Built with `tools/build_ai_rules.py`.
4. `docs/experiments/experiment-records.md`: the comparison with Opus 5.5 (10 real bugs to fix, 10 pieces to search), small and 17 GB model, raw numbers.
5. `docs/changelog/entries/2027-01-01-local-muse-use-0101.md` and the built change log; `docs/systems/` if stale.
6. `handoff/tasks/local-muse-0101.md` and `handoff/tasks/no-min-gain-0101.md` closed: PR 792 and PR 789 are merged.

Checked with `check_local_ai`, `check_read_rules`, `check_plan_first`, then `run_qc.py --changed`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d684a9b6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built | modified | check_changelog | c471cf3f |
| `docs/ai_rules/packs/task_work.md` | one line: which jobs the local model gets | modified | check_read_rules 27 passed | c471cf3f |
| `docs/changelog/entries/2027-01-01-local-muse-use-0101.md` | change log | added | check_changelog | c471cf3f |
| `docs/experiments/experiment-records.md` | comparison with Opus 5.5 | modified | read against the raw result files | c471cf3f |
| `handoff/tasks/local-muse-0101.md` | closed, PR 792 merged | deleted | board | 490a025c |
| `handoff/tasks/no-min-gain-0101.md` | closed, PR 789 merged | deleted | board | 490a025c |
| `qc/checks/check_local_ai.py` | tests of find, finder.json, new files | modified | 21 passed | b171782b |
| `tools/local_ai.py` | find, finder.json, new files | modified | check_local_ai 21 passed, real run on 3 files | b171782b |

## Facts found
- Bench folders on this PC only: `D:/local-ai/repo_bench` (bugs to fix), `D:/local-ai/review_bench` (pieces to search, `answers.jsonl` holds every answer).

## Done
- `find` works with the 17 GB model through `.local/local_ai/finder.json` (kept in the main checkout on this PC; it names `llama-server.exe` in `E:/final_proj/MICE/.scratch/magnitude/llama/bin` and the model in `D:/local-ai/llama_models`).
- All runs of the comparison are in the experiment record. First real search: 9 suspicions in 3 files, each read against the code, no proven bug.
- PR 798 (the first real job of the local model) is merged.

## Next
1. Merge of PR 794.

## Blocked
- nothing
