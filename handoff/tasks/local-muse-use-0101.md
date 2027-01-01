# Muse on this PC compared with Opus 5.5, and the jobs it may take

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Late: missed 2027-01-01 20:30: about 40 answers of 2 to 5 minutes, one at a time on the card (was left: hard bugs on both models, record, rule line, PR)
ETA: 2027-01-02 00:10
Left: CI green, merge
ETA-why: about 40 answers of 2 to 5 minutes, one at a time on the card
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-01 22:39 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 21:54 +0700
Branch: claude/local-muse-use-0101
Last commit: 7e7253de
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
7. `tools/shared_rules/checked.txt`: the friend rules were read again after the new rule line; written by `tools/share_rules.py confirm`.

Checked with `check_local_ai`, `check_read_rules`, `check_plan_first`, then `run_qc.py --changed`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a64306ab

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built | modified | check_changelog | 7e91c0e5 |
| `docs/ai_rules/packs/task_work.md` | one line: which jobs the local model gets | modified | check_read_rules 27 passed | 7e91c0e5 |
| `docs/archive/tasks_done.md` | rows for PR 789, 792, 798 | modified | read | 7e91c0e5 |
| `docs/changelog/entries/2027-01-01-local-muse-use-0101.md` | change log | added | check_changelog | 7e91c0e5 |
| `docs/experiments/experiment-records.md` | comparison with Opus 5.5 | modified | read against the raw result files | 5d5a53d7 |
| `handoff/tasks/claude-token-count-0101.md` | closed, PR 798 merged | deleted | board | 7e91c0e5 |
| `handoff/tasks/local-muse-0101.md` | closed, PR 792 merged | deleted | board | 490a025c |
| `handoff/tasks/no-min-gain-0101.md` | closed, PR 789 merged | deleted | board | 490a025c |
| `qc/checks/check_local_ai.py` | tests of find, finder.json, new files | modified | 25 passed | 4676f755 |
| `tools/local_ai.py` | find, finder.json, new files | modified | check_local_ai 25 passed, real runs on 3 files and 3 past bugs | 7e91c0e5 |
| `tools/shared_rules/checked.txt` | - | modified | not run | 4676f755 |

## Facts found
- Bench folders on this PC only: `D:/local-ai/repo_bench` (bugs to fix), `D:/local-ai/review_bench` (pieces to search, `answers.jsonl` holds every answer).

## Done
- `find` works with the 17 GB model through `.local/local_ai_finder.json` (kept in the main checkout on this PC; it names `llama-server.exe` in `E:/final_proj/MICE/.scratch/magnitude/llama/bin` and the model in `D:/local-ai/llama_models`).
- All runs of the comparison are in the experiment record. First real search: 9 suspicions in 3 files, each read against the code, no proven bug.
- PR 798 (the first real job of the local model) is merged.

## Next
1. Merge of PR 794.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - (fixed: own file `.local/local_ai_finder.json`, tested) `finder.json` shares the job directory. `list` and `run` load it as a job and fail on missing fields, while `add finder` can overwrite it. Store the config outside the job queue and test all three commands with the config present. [tools/local_ai.py](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/tools/local_ai.py:187>)
  - (fixed: the line says status, then diff, new files too) A job that only creates files can pass, but the suggested `git diff` omits untracked files. Make the review instructions surface new files and test a passing job that only creates a file. [tools/local_ai.py](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/tools/local_ai.py:212>)
  - (fixed: `find` sends the same system text now, and the shipped command ran again on two pieces of the comparison) The benchmark sent a system message that `find` omits. Match the benchmark messages or rerun the comparison with the shipped prompt before using its scores to set routing rules. [review.py](<D:/local-ai/review_bench/review.py:25>) · [tools/local_ai.py](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/tools/local_ai.py:141>)
- Round 2, codex: CHANGES
  - (fixed: read from the main checkout, tested from a fresh worktree) `find` reads its config from the current worktree. Only this worktree had it among 115 checked, so the others silently use the smaller model. Resolve the PC-level config through `RepoLayout.real` and test from a fresh worktree. [local_ai.py](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/tools/local_ai.py:28>)
  - (fixed: `find` takes `FILE:function,function` as one piece, and the shipped command ran again on three pieces. It missed two until it also got one line about the code, as in the comparison; with that line 6 of 6, so `--about` is required) Several benchmark items bundled cooperating functions, and `gface` bundled two files. The shipped command sends each target separately. Validate the recommended workflow before using those scores to set the routing rule. [make.py](<D:/local-ai/review_bench/make.py:16>) · [local_ai.py](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/tools/local_ai.py:165>)
  - (fixed and tested) A response with empty content prints `no answer` and exits successfully. Count it as a failed target and test that the next target still runs. [local_ai.py](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/tools/local_ai.py:148>)
  - (fixed, with PR 798's task) The two closed tasks are missing from the task archive. Record their merged PRs and any remaining work there before landing the deletions. [tasks_done.md](<E:/final_proj/MICE/mice_system/.staging/local-muse-use-0101/docs/archive/tasks_done.md>)
Plan decision: claude - all four points of round 2 are fixed. One limit stays: a fault that needs two files (gface) cannot go as one piece; it was the one piece of the seven that the 17 GB model missed in its first run.
