# Reconcile merged tasks and block unsafe auto-merge

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: wake
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102004718
Lease-until: 2027-01-02 03:05 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 02:20 +0700
Branch: claude/ai-watch-merge-reconciliation
Last commit: 7615b7ac
Plan: A53-8

## Goal
Reconcile merged tasks and block unsafe auto-merge.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Distinguish known merged delivery from closeout paperwork and clear stale merge-wait tracking only with exact GitHub commit/branch evidence. Audit old merged entries read-only first; archive eligible ones while preserving ownership/history and respecting pauses. Keep auto-merge inactive for conflicts or failed required checks, and only restore readiness after a repaired exact head passes required QC and applicable review.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Objections
- PRs #767 and #777 share a branch name with different head and squash SHAs. `tools/limitwatch/lease_dispatch.py:job_merged` cannot use the branch and elapsed time alone. The board's merged flags also include open follow-up steps, so closeout needs the exact task blob and ownership evidence.
- This record formalizes objections raised in the plan review before edits. The requirement for a separate section arrived on `origin/main` during this run.

## Plan
1. Fetch and reconcile the live lease and origin baseline. Trace the affected state machine and independent entry points, record concrete file ownership before editing, and get independent plan review.
2. Trace #767/#777 and current board counters through merge workflow, review gate and task closure. For historical 49 candidates classify exact merge proof, pending ancillary delivery, missing/ambiguous evidence and already clean. Prove idempotence and no loop producing new closeout work or overwriting live work. Review existing conflict timeout and ensure CI for the exact new head. #764 and #766 are repaired in their own tasks, not in this PR.
3. Prove the regression with scoped checks and mutation, update one changelog entry, run changed QC, open a draft with auto-merge and follow exact-head independent review and GitHub QC through verified merge.

## Doing now
- `.github/workflows/auto-merge.yml`: select current required checks and re-read the PR before squash; replay changing heads, reruns and withdrawn labels in `check_auto_merge_rules`.
- `tools/handoff_live.py` and `tools/handoff_tidy.py`: prove the exact closed task blob, retain follow-up work and respect leases and pauses; run `check_handoff_live` and `check_handoff_tidy`.
- `tools/limitwatch/completion.py` and `tools/limitwatch/lease_dispatch.py`: track the same PR through repairs and merge confirmation; run `check_ai_completion` and `check_worked`.
- `tools/limitwatch/review_gate.py`: require fresh QC for the approved draft head before marking ready; run `check_review_gate`.
- `tools/limitwatch/brief.py`: use the same exact merge-tree test before omitting a task from a resume brief; exercise it in `qc/checks/check_handoff_tidy.py`.

## Facts found
- 2027-01-02 read-only audit of the live board at 01:17 +0700: 33 current flags. On fetched main, 31 task files matched a same-repo merge into main byte-for-byte, of which 26 have written next steps. `gachapon` and `rules-enforce-1226` have differing or unavailable merge-tree copies. The earlier count of 49 was historical, and its full candidate list was unavailable at audit time. Exact SHA pairs for all audited candidates are in the PC-local audit log `.local/ai-scratch/merge-reconciliation-audit.txt`.
- #767 head `80294886` merged as `fef0b2f9`; #777 head `5750ca92` merged as `d6f3aeea` on the same branch. Independent Gemini plan advice verified branch reuse, exact-head required QC and the manual removal of `auto-merge` as opt-out. #764 and #766 stayed outside the repair scope.
- `tidy --close` passed exact blob, ownership and pause validation for booth-blank-screen (#723), cam-stream-adaptive (#799), camera-leftovers (#804), voice-omni-1226 (#740) and web-skill-gate (#779). Archive rows contain the head and squash SHAs. No deployment, hardware, or other follow-on steps were closed.
- First scoped QC: independent review gate 40/40 (528.3 s). Workflow replay 125/126 (5.2 s), with the `workflow_run` scenario missing an explicit `head_sha`; corrected its fixture. Completion and tidy hit the 600 s per-check limit on this PC. Retrying the isolated paths avoids repeating the same multi-check load.
- First `--changed` run surfaced an exact-blob fixture mismatch in `check_handoff_live`, a stale changelog attribution and missing named paths in `## Doing now`. Fixed the fixtures and records. The independent rule checker also found repair rounds dropped tracked identity and the opt-out flag, plus missing direct checks for the fresh API read; added both.
- 02:32 +0700 isolated replay passed 9/9 exact merge/readiness and 126/126 workflow assertions (workflow 0.25 s). Reversing check-run ordering in a disposable copy caused all three expected failures: newer successful rerun, newer failing full-qc, and newer pending quick-qc. Owned Python files passed compilation.
- The first changed run finished 2476 passed, 3 failed in 685.6 s, with only the three issues listed above. GitHub main advanced to `686d155e6` while it ran. The corrected checkpoint is `ce405366d`; the rerun uses the integrated tree.
- The second changed run passed 2550 assertions in 577.2 s and failed the formal plan-review gate. The original plan advisor returned guidance without the required gate verdict. Started the formal independent review. GitHub's live check-runs API returned both successful Actions jobs on exactly `5750ca92` for #777.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fb472e1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/auto-merge.yml` | Verify latest required checks and re-read PR before merging | modified | 126 assertions and negative replay | 9204247ac |
| `docs/CHANGELOG.md` | Build the changelog | modified | built | 9204247ac |
| `docs/archive/tasks_done.md` | Archive five proven closeouts | modified | tidy passed | 9204247ac |
| `docs/changelog/entries/2027-01-02-ai-watch-exact-merge.md` | Record workflow and tracker fix | added | pending | ce405366d |
| `docs/experiments/rule_check_trial.md` | Record independent rule checker findings | modified | trial recorded | ce405366d |
| `handoff/tasks/ai-watch-merge-reconciliation.md` | Record ownership, evidence, failures and next step | modified | pending | uncommitted |
| `handoff/tasks/booth-blank-screen.md` | Archive #723 closeout | deleted | tidy passed | 9204247ac |
| `handoff/tasks/cam-stream-adaptive.md` | Archive #799 closeout | deleted | tidy passed | 9204247ac |
| `handoff/tasks/camera-leftovers.md` | Archive #804 closeout | deleted | tidy passed | 9204247ac |
| `handoff/tasks/voice-omni-1226.md` | Archive #740 closeout | deleted | tidy passed | 9204247ac |
| `handoff/tasks/web-skill-gate.md` | Archive #779 closeout | deleted | tidy passed | 9204247ac |
| `qc/checks/check_ai_completion.py` | Exact proof and reused branch regression | modified | pending | ce405366d |
| `qc/checks/check_auto_merge_rules.py` | Required-check freshness and live PR regression | modified | 126 assertions and negative replay | 9204247ac |
| `qc/checks/check_handoff_tidy.py` | Closeout proof, follow-up and idempotence regression | modified | timed out at 600 s | 9204247ac |
| `qc/checks/check_handoff_live.py` | Exact merge-tree board and fresh check replay | modified | 9 focused assertions | ce405366d |
| `qc/checks/check_review_gate.py` | Readiness waits for current checks | modified | 40 assertions | 9204247ac |
| `qc/checks/check_worked.py` | Use exact merge evidence in delivery accounting fixtures | modified | pending | ce405366d |
| `tools/handoff_live.py` | Read merge tree evidence and current required checks | modified | 9 focused assertions | ce405366d |
| `tools/handoff_tidy.py` | Require exact evidence for automatic closeout | modified | five real closeouts | 9204247ac |
| `tools/limitwatch/brief.py` | Retain task copies without exact merge proof | modified | pending | uncommitted |
| `tools/limitwatch/completion.py` | Preserve tracked PR identity across passes | modified | pending | ce405366d |
| `tools/limitwatch/lease_dispatch.py` | Verify merge proof before completing a managed run | modified | pending | ce405366d |
| `tools/limitwatch/review_gate.py` | Require fresh exact-head QC before readiness | modified | 40 assertions | 9204247ac |

## Next
1. Finish scoped and changed QC, open the labelled draft and leave readiness to AI Watch independent review.

## Tried
- Tried 2027-01-02 02:32:07 codex (hard): Run all affected process fixtures in one scoped QC invocation - failed: Completion and tidy hit the 600 s per-check limit, and board and worked fixtures still used the older merge schema. Corrected the fixtures and isolated the workflow and readiness checks before rerunning changed QC.

## Status check
- 2027-01-02 02:40 +0700 (codex): status query failed: [WinError 2] The system cannot find the file specified

## Plan review
- Round 1, gemini: CHANGES
  - A repaired head could merge before the watcher polled it. An unmerged tracked PR needs to stay visibly pending.
  - Timestamp lookups and resume briefs could still drop work without the same PR or task-file proof.
  - Closeout could hide a newer checkout copy. Tracked PRs outside the recent window could lose their open state or lookup error.
  - Add regressions for repaired and legacy heads, pauses and exact-copy requirements.

Response, codex. A repaired head now needs the same PR number and exact worktree tip. Legacy heads also need a unique match and a merge after the run started. GitHub filters delivery evidence to same-repo main merges, and resume briefs now check the merge blob and retain written follow-up. Closeout fetches first and retains different copies updated at or after the local stamp. Exact lookup recovers stale open entries and reports errors while their jobs remain pending. An unmerged closure does not prove delivery or authorize a replacement PR. Tests cover both head paths, paused and newer copies, and exact resume filtering.
