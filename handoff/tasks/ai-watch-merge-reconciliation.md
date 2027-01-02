# Reconcile merged tasks and block unsafe auto-merge

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Late: missed 2027-01-02 08:30: main moved and conflicted in docs/CHANGELOG.md, so PR #826 had no CI; last changed QC took 12 min, full QC about 20-30 min, one review round (was left: AI Watch independent review and GitHub exact-head QC merge of labelled draft PR) / missed 2027-01-02 11:15: Main #829 added a competing rule-check trial row. Prior changed QC took 9 to 12 minutes. Local QC queue and independent review timing are unknown. (was left: changed QC on the merged head, push, GitHub QC, AI Watch independent review, ready, squash-merge) / missed 2027-01-02 13:33: Two state machines and the GitHub workflow need regression coverage; previous changed QC took 9 to 13 minutes. Independent review and merge ETA unknown. (was left: Local changed QC, publish the draft head, then verify GitHub quick and full QC) / missed 2027-01-02 14:30-14:55: Scoped checks + main merge + prior changed QC took 9-13 min + rule check; GitHub CI and independent re-review timing unknown (was left: Resolve five review findings, run regression checks and changed QC, and push the labelled draft) / missed 2027-01-02 16:35: 4 targeted fixes + scoped checks (~12m) + origin/main merge + changed QC (~10-12m based on prior 588s run) + rule check; GitHub CI and AI Watch re-review timing unknown (was left: Verify 5 review fixes, merge origin/main, run scoped and changed QC, rule check, push draft #826)
ETA: 2027-01-02 20:33
Left: Rerun clean --changed QC on 663dad3db, update task file and push draft #826
ETA-why: First --changed passed 2893/2894 (585.8s) with only unrelated check_camera_standalone failing under load (passed 12/0 solo in 17.4s); clean rerun takes ~10m; GitHub CI and AI Watch re-review timing unknown
Queue-reason: wake
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102194851
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-02 20:31 +0700
Branch: claude/ai-watch-merge-reconciliation
Last commit: 1bdaa927
Plan: A53-8

## Goal
Reconcile merged tasks and block unsafe auto-merge.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Distinguish known merged delivery from closeout paperwork and clear stale merge-wait tracking only with exact GitHub commit/branch evidence. Audit old merged entries read-only first; archive eligible ones while preserving ownership/history and respecting pauses. Keep auto-merge inactive for conflicts or failed required checks, and only restore readiness after a repaired exact head passes required QC and applicable review.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.
- User resume 2027-01-02: keep #826 a labelled draft for AI Watch review. Delivery needs successful GitHub `quick-qc` and `full-qc` on the published head, independent review, then a verified squash merge into main.

## Objections
- PRs #767 and #777 share a branch name with different head and squash SHAs. `tools/limitwatch/lease_dispatch.py:job_merged` cannot use the branch and elapsed time alone. The board's merged flags also include open follow-up steps, so closeout needs the exact task blob and ownership evidence.
- This record formalizes objections raised in the plan review before edits. The requirement for a separate section arrived on `origin/main` during this run.
- GitHub full QC showed the quota fixture could lose its worker before either quota decision. In `qc/checks/check_ai_completion.py`, `World.start` already writes the fake worker's mode. A second write can truncate the file while the child reads it. Remove the duplicate and wait for the worker's existing ready file before asserting quota behavior.
- Review repair, 2027-01-02: `ReviewGate.mark` hashes added and removed lines, so it can reuse a verdict on a different commit. GitHub's mark-ready API takes a PR number, with no head precondition. Use a trusted PR comment for pending review and the exact verdict SHA, and make the squash workflow verify it against its own SHA precondition. The main-only workflow takes effect after landing.

## Plan
1. Fetch and reconcile the live lease and origin baseline. Trace the affected state machine and independent entry points, record concrete file ownership before editing, and get independent plan review.
2. Trace #767/#777 and current board counters through merge workflow, review gate and task closure. For historical 49 candidates classify exact merge proof, pending ancillary delivery, missing/ambiguous evidence and already clean. Prove idempotence and no loop producing new closeout work or overwriting live work. Review existing conflict timeout and ensure CI for the exact new head. #764 and #766 are repaired in their own tasks, not in this PR.
3. Prove the regression with scoped checks and mutation, update one changelog entry, run changed QC, open a draft with auto-merge and follow exact-head independent review and GitHub QC through verified merge.

## Doing now
- Hard review repair: reproduce all five findings in the five existing checks; require actual checkout head, trusted exact-SHA review, fresh label event, task-file change in the merge, and targeted inspection of every checkout. MICE debugging, contract, verification, token-thrift and planning skills. Gemini advisor confirmed the trusted comment and final re-read design; re-review each head as requested.
- Merged #828 and #830 from main. Keep the independent trial rows, retain #830's archive entries and regenerate `docs/CHANGELOG.md`.
- Keep #826 a labelled draft while AI Watch independently reviews it and GitHub checks the published head.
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
- The isolated tidy and resume checks passed 24/24 in 107.96 s after round 1. The second independent plan review found that exact backfill was missing from blob lookup, an absent checkout could raise, and tidy listing could inspect stale refs. The final regression run covers those fixes and repair metadata.
- 2027-01-02 08:00 +0700 (gemini): Merged current `origin/main` (`8f9bcaa89`, rebuilt `docs/CHANGELOG.md`), ran before-delivery `rule_check.py` (flash subagent) and added missing regression assertions for `merge_proof` (non-main/cross-repo), `MERGE UNVERIFIED` digest, `discover_tasks` unsure copy, tidy listing fetch, and paused `_follow_merge` (`30689ebe4`). Isolated `check_handoff_tidy`'s first temp repo with `git init` (`fdab1da96`) so it no longer runs real `git fetch`/branch scans (143.3 s -> 15.6 s; 26/0). Scoped passes on merged tree: `check_handoff_live` 76/0 (38.4 s), `check_handoff_tidy` 26/0 (15.6 s), `check_auto_merge_rules` 126/0 (0.2 s), `check_review_gate` 40/0 (103.9 s), `check_plan_first` 79/0, `check_rule_gates` 32/0, `check_handoff_fields` 34/0, `check_handoff_first` 189/0, `check_changelog` 16/0.
- 2027-01-02 08:14 +0700 (gemini): `python qc/run_qc.py --changed --quiet` on `71b8019b7` passed 2738/2739 across 68 checks in 734.0 s (`check_ai_completion` 107/0 in 386.3 s, `check_worked` 92/0 in 341.1 s, `check_review_gate` 40/0 in 109.4 s, `check_ai_failover` 145/0, `check_idle_improve` 71/0, `check_worker_checkpoints` 27/0). Sole failure was stale `docs/systems/installer.md` (missing `check_handoff_tidy`); rebuilt via `python tools/systems.py build` (`cc39f9de5`), then verified `check_systems` 20/0 + `check_plan_first` 79/0 + `check_rule_gates` 32/0 + `check_handoff_fields` 34/0 + `check_handoff_first` 189/0 + `check_changelog` 16/0 (370/0 in 145.3 s).
- 2027-01-02 09:35 +0700 (claude): draft PR #826 (`https://github.com/Mannaja78520/final_proj_mice/pull/826`) had no CI at `cde2e9a73` because `docs/CHANGELOG.md` conflicted with main. Merged `origin/main` `c098509be` and rebuilt the changelog. A live read-only run of `exact_head_ready` gave the expected answers: green draft #787 true, red draft #764 false, conflicted draft #826 false. Read the tool and workflow diff again: a red or conflicted approved draft goes to repair before the review gate (`tools/limitwatch/completion.py` `_follow_merge`), so the new readiness test cannot block its repair. No new defect found.
- 2027-01-02 09:50 +0700 (claude): `python qc/run_qc.py --changed --quiet` on merged head `aba440d8e`: 2790 passed, 1 failed in 652.3 s. The failure was `check_camera_standalone` (integrated hub `/api/cameras/health` gave no answer, `(0, {})`; that request has a 5 s limit). This branch changes no camera code. The check alone passed 12/0 three times (78.6, 15.0 and 26.5 s). Slow answers under load are a guess, not proven; the check was not changed here. Reran changed QC before the push.
- 2027-01-02 10:01 +0700 (claude): changed QC on `a12312901` passed 2791/0 in 517.5 s, `check_camera_standalone` included.
- 2027-01-02 10:07 +0700 (claude): GitHub on `6a5400fb5`: `full-qc` passed (8 Linux shards and Windows). `quick-qc` failed only in the step `PR states what was not run`; its code checks passed. The PR text had no `Not run:` line. Added it. Editing the text starts no CI and a rerun reads the old text (`.github/workflows/ci.yml` has the default `pull_request` types), so this commit starts CI with the new text.
- 2027-01-02 12:16 +0700: lease check returned `CONTINUE`; GitHub showed #826 `DIRTY` and ready, with no CI for `18b56a4a0`. The timeline shows it became ready at 10:24 +0700. The PR retains the `Not run:` line. Restored draft with `auto-merge` still attached. Merge preview against `38bcdaeda` found one conflict where #829 added its rule-check trial row.
- Repair against main `38bcdaeda`: preserved both exact trial rows, with the already-merged #829 row first. Rebuilt the changelog. Changes in the index from #829 are the merge parent. Existing local plan, prompt, and generated web changes are outside this repair. Verification uses the MICE changed-QC gate with the shared lock.
- 2027-01-02 12:35 +0700: changed QC on merge commit `38d429280` passed 2791/0 in 747.2 s (800 s runner wall time). Completion 107/0, review gate 40/0, worked memory 92/0, systems 20/0. QC held new checks in 116/134 load samples. The runner also printed an exception from the discovery thread and an unavailable OpenVINO GPU plugin; none of the assertions failed. Full QC on the PC and hardware were not run. Only handoff metadata changes after this tested code tree.
- 2027-01-02 12:42 +0700: draft `31cb09b2c` was mergeable on push. GitHub quick-qc passed (`53255225493`), full-qc failed (`53255225494`) after ~3 minutes. Windows and seven Linux shards passed. Linux (1) saw the fake Gemini exit before its first quota reading and resend on the second. `check_flash_remote` gave up in parallel for missing firmware and passed 2/2 alone. GitHub warned about Node.js 20 actions. Main then advanced to #828 (`4c9c879c7`), adding one trial row conflict and automatically combining three shared AI Watch files. Reclaimed the lease for repair.
- WSL with the exact fake worker reproduced the exit 3/3 when its mode file was held truncated. With one completed `hang` write it created `half.py` and stayed alive 3/3. The Gemini ETA challenge independently traced the duplicate write and recommended waiting for `half.py` before exercising the quota decisions. Merged #828's effort routing and confirmed it does not replace the merge proof or draft checks.
- 2027-01-02 12:52 +0700: WSL `check_ai_completion` assertions passed 139/0 in 48.4 s. The runner returned 1 because seven unrelated checks could not be discovered without NumPy. GitHub provides the full Linux environment.
- 2027-01-02 13:05 +0700: `tools/sabotage.py` forced an empty mode and caught it with both original quota assertions. The wait wrapper's 700 s deadline expired as the result printed. Verified the fixture was restored byte-for-byte against the index. First two invocation attempts reached no test (stdin forwarding and PowerShell encoding).
- #830 (`a9a905fdf`) on main archived the same five completed tasks. Integrated its 44 closeouts and removed only our duplicate archive rows. The exact PR head and squash SHAs for those five remain in `git show 9204247a -- docs/archive/tasks_done.md`. Their task deletions and archive rows are now delivered by #830.
- 2027-01-02 13:18 +0700: changed QC passed 2841/0 in 605.7 s on `28f3fadda` against main `a9a905fdf`. Completion took 326.8 s, worked memory 286.1 s and review gate 99.2 s. The runner paused launches in 86/105 load samples at a 40% CPU cap. Check output included an unavailable OpenVINO GPU plugin and syntax warnings. No full PC or hardware run. Only task metadata changes after the tested tree.
- 2027-01-02 13:44 +0700: #826 was a labelled draft at `2ecd8bc3` with GitHub QC green. Fetched `397aa02e` and confirmed a conflict-free merge preview. The five repairs and their regression fixtures are in place. Scoped checks are running; changed QC and independent rule check remain. Existing local plan, generated web and prompt edits are outside this change.
- 2027-01-02 16:24 +0700 (gemini): Merged `origin/main` `5b74a01dd` (`1bdaa9273`), rebuilt `docs/CHANGELOG.md` and `docs/systems/motion-smooth.md` (`c7ded6a7b`, `systems.py verify` ok). Isolated `check_ai_completion` `merge-pending` from `ReviewGate` and mocked `review`/`review.gh` in `World` (`4fa742460`) after reproducing the 1/140 failure. Changed QC on `4fa742460` passed 2884/0 in 588.5 s (68 checks: `check_ai_completion` 140/0 in 431.4 s, `check_worked` 92/0 in 355.6 s, `check_review_gate` 41/0 in 115.2 s, `check_handoff_live` 78/0 in 46.1 s, `check_handoff_tidy` 32/0 in 22.3 s, `check_auto_merge_rules` 143/0 in 3.1 s, `check_systems` 20/0 in 47.6 s, `check_handoff_fields` 34/0 in 10.0 s; polite held 3/33 samples at 53% CPU cap, peak 4.7 GB; stderr had shutdown `scan_modules`, OpenVINO GPU plugin missing, and regex syntax warnings). R3 `flash` rule-check: code/workflow/tests clean, 2/2 File status hygiene catches fixed. No full PC or hardware run; only task metadata changes after `4fa742460`.
- 2027-01-02 20:30 +0700 (gemini): Fixed all 4 Codex review findings and followed Codex ETA challenge (`d0b6676f4`): (1) `lease_dispatch.py` requires checkout HEAD to match merged PR head when checkout exists; (2) `review_gate.py` snapshots exact `r["oid"]` via temp-index `git read-tree`/`checkout-index` (no `.git`, cleaned on finish/replace) and runs reviewer in `cwd=snap`; (3) `handoff_live.py`/`handoff_tidy.py` inspect staged+unstaged+deletions via `git status --porcelain=v1 -z -uall --no-renames` in every checkout including invoking checkout; (4) `auto-merge.yml` removes unconditional `deleteRef`. Proved all 4 regressions red pre-fix (`job_merged=True`, `check_review_gate` 42/5, `check_auto_merge_rules`+`check_handoff_tidy` 174/3), then green post-fix (`177/0` in 32.6 s; F1/F2 isolated ok). Merged `origin/main` `b26d8b1d3` (`663dad3db`, preserved 3 trial rows, rebuilt `docs/CHANGELOG.md`, `systems.py verify` ok). First `--changed` on `663dad3db`: 2893/1 in 585.8 s (only unrelated `check_camera_standalone` failed under load; passed 12/0 solo in 17.4 s). Clean `--changed` rerun on `663dad3db`: `2894/0` in 578.4 s (`check_ai_completion` 425.8 s, `check_worked` 367.0 s, `check_review_gate` 127.7 s; polite held 4/33 samples at 43% CPU cap, peak 4.7 GB; stderr had shutdown `scan_modules`, OpenVINO GPU plugin missing, syntax warnings). R4 `flash` rule-check subagent: `CLEAN`. No full PC or hardware run; only task metadata changes after `663dad3db`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b26d8b1d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/auto-merge.yml` | Verify latest required checks, fresh label event, exact review comment, live PR; remove unconditional deleteRef | modified | --changed QC pass on 663dad3d (2894/0) | d0b6676f |
| `docs/CHANGELOG.md` | Rebuild the changelog after integrating main | modified | --changed QC pass on 663dad3d (2894/0) | 663dad3d |
| `docs/changelog/entries/2027-01-02-ai-watch-exact-merge.md` | Record workflow, snapshot, closeout and tracker fixes and credit #830 | added | --changed QC pass on 663dad3d (2894/0) | d0b6676f |
| `docs/experiments/rule_check_trial.md` | Keep parent rows and record R1-R3 independent checker results | modified | --changed QC pass on 663dad3d (2894/0) | 663dad3d |
| `docs/systems/installer.md` | Rebuild generated subsystem header for check_handoff_tidy | modified | --changed QC pass on 663dad3d (2894/0) | cc39f9de |
| `docs/systems/motion-smooth.md` | Rebuild generated subsystem header for check_handoff_tidy | modified | --changed QC pass on 663dad3d (2894/0) | c7ded6a7 |
| `qc/checks/check_ai_completion.py` | Merge/remote-head/unmerged-repair regressions, remove competing mode write, isolate merge-pending | modified | --changed QC pass on 663dad3d (2894/0); red->green proven | d0b6676f |
| `qc/checks/check_auto_merge_rules.py` | Required-check freshness, re-label, review-comment, live PR and ref-preservation regressions | modified | --changed QC pass on 663dad3d (2894/0); red->green proven | d0b6676f |
| `qc/checks/check_handoff_live.py` | Exact merge-tree board, inherited-blob refusal, merge_proof and fresh check replay | modified | --changed QC pass on 663dad3d (2894/0) | 532d7ddc |
| `qc/checks/check_handoff_tidy.py` | Closeout proof, invoking-checkout staged & other-checkout unstaged-deletion refusals, isolation | modified | --changed QC pass on 663dad3d (2894/0); red->green proven | d0b6676f |
| `qc/checks/check_review_gate.py` | Exact-SHA verdict publish, publish-failure hold, immutable snapshot & cleanup regressions | modified | --changed QC pass on 663dad3d (2894/0); red->green proven | d0b6676f |
| `qc/checks/check_worked.py` | Use exact merge evidence in delivery accounting fixtures | modified | --changed QC pass on 663dad3d (2894/0) | ce405366 |
| `tools/handoff_live.py` | Changed-task merge proof, git-status staged/unstaged/deletion scan across all checkouts, fresh checks | modified | --changed QC pass on 663dad3d (2894/0) | d0b6676f |
| `tools/handoff_tidy.py` | Fetch merge evidence, require changed task blob, report dirty invoking or other checkout | modified | --changed QC pass on 663dad3d (2894/0) | d0b6676f |
| `tools/limitwatch/brief.py` | Retain task copies without exact changed-blob merge proof | modified | --changed QC pass on 663dad3d (2894/0) | 22fa8e72 |
| `tools/limitwatch/completion.py` | Preserve tracked PR identity and require checkout HEAD match on poll | modified | --changed QC pass on 663dad3d (2894/0) | 532d7ddc |
| `tools/limitwatch/lease_dispatch.py` | Require checkout HEAD match on merge proof so unmerged repairs stay pending; report unresolved PRs | modified | --changed QC pass on 663dad3d (2894/0) | d0b6676f |
| `tools/limitwatch/review_gate.py` | Exact-SHA mark, immutable temp-index snapshot per review, publish verdict before readiness | modified | --changed QC pass on 663dad3d (2894/0) | d0b6676f |

## Next
1. Verify GitHub `quick-qc` and `full-qc` on the published draft head of #826 (with `auto-merge` label). Once green and the managed writer exits, AI Watch independently re-reviews the exact published head, marks ready, and follows squash-merge.

## Tried
- Tried 2027-01-02 02:32:07 codex (hard): Run all affected process fixtures in one scoped QC invocation - failed: Completion and tidy hit the 600 s per-check limit, and board and worked fixtures still used the older merge schema. Corrected the fixtures and isolated the workflow and readiness checks before rerunning changed QC.
- Stronger 2027-01-02 08:21:51 gemini (architect): gemini works on it now, model gemini-4-neon-high, effort high

## Status check
- 2027-01-02 20:14 +0700 (gemini): error: conversation "auto-20270102194851" not found
- 2027-01-02 13:12 +0700 (codex): status query failed: [WinError 2] The system cannot find the file specified
- 2027-01-02 02:40 +0700 (codex): status query failed: [WinError 2] The system cannot find the file specified

## Plan review
- Round 1, gemini: CHANGES
  - A repaired head could merge before the watcher polled it. An unmerged tracked PR needs to stay visibly pending.
  - Timestamp lookups and resume briefs could still drop work without the same PR or task-file proof.
  - Closeout could hide a newer checkout copy. Tracked PRs outside the recent window could lose their open state or lookup error.
  - Add regressions for repaired and legacy heads, pauses and exact-copy requirements.

Response, codex. A repaired head now needs the same PR number and exact worktree tip. Legacy heads also need a unique match and a merge after the run started. GitHub filters delivery evidence to same-repo main merges, and resume briefs now check the merge blob and retain written follow-up. Closeout fetches first and retains different copies updated at or after the local stamp. Exact lookup recovers stale open entries and reports errors while their jobs remain pending. An unmerged closure does not prove delivery or authorize a replacement PR. Tests cover both head paths, paused and newer copies, and exact resume filtering.
- Round 2, gemini: CHANGES
  - `lease_dispatch.py` missed backfilled merge-tree blobs and could crash if a tracked worktree disappeared. A remotely updated head and an unmerged closure could silently remain pending.
  - `handoff_tidy.py` listing needed a fetch before inspecting merge trees. Add direct lookup and repair carryover tests. Exclude unrelated dirty files from the owned file table.

Plan decision: codex - Use the same backfilled evidence for task blobs and managed PR proof. A missing checkout retains the pending job. An unobserved merged head remains pending with its exact SHA logged, since a remote update alone cannot prove that head belongs to this run. An unmerged closure is reported once and remains eligible for a read-only recheck if reopened. Tidy fetches before both entry points. The tests exercise lookup failure, closed PRs, missing checkouts and identity carryover. The file table tracks the task's owned changes. AI Watch still owns independent draft review and readiness.

## Review findings
By codex, 2027-01-02 16:51 +0700. Fix each one, or write here why it is wrong.

tools/limitwatch/lease_dispatch.py:187, an earlier PR head can complete the job after the worker commits an unmerged repair. Keep the job pending until merge evidence covers the repair head.

tools/limitwatch/review_gate.py:233, the reviewer reads surrounding code from the mutable worker checkout, which can differ from the SHA being approved. Give the reviewer an immutable snapshot of the exact PR head.

tools/handoff_live.py:472, closeout skips staged changes in the invoking checkout and misses unstaged deletions in other checkouts. Check staged and unstaged status for each requested task path in every checkout.

.github/workflows/auto-merge.yml:184, branch deletion is unconditional after squash, so a push arriving after the merge can lose its remote ref. Remove the deletion or make it conditional on the branch still pointing to the merged head.

VERDICT: CHANGES
Response (gemini, 2027-01-02 20:30 +0700): All 4 findings fixed with red->green regressions in `d0b6676f4` (merged `origin/main` in `663dad3db`, `--changed` QC `2894/0` green): `lease_dispatch.py` checks `tip_ok` against checkout HEAD; `review_gate.py` snapshots `r["oid"]` via temp-index `git read-tree`/`checkout-index` and cleans it on finish/replace; `handoff_live.py`/`handoff_tidy.py` run `git status --porcelain=v1 -z -uall --no-renames` in every checkout; `auto-merge.yml` removes unconditional `deleteRef`.
