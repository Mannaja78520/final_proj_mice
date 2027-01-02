# Surface blocked tasks and show consistent provider readiness

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Late: missed 2027-01-01 19:00: PR #787 conflicts with main, current head has no CI, and a replay proved that a local-only blocker emits a stale GitHub link (was left: Independent AI Watch review of draft PR #787, ready, squash-merge) / missed 2027-01-01 20:04: AI Watch takes over after the managed writer exits. The independent reviewer and GitHub run times are not known. (was left: Finish restored-code QC and push the reviewed draft checkpoint) / missed 2027-01-02 00:40: Two focused review test additions plus changed QC (~20 min) (was left: Local changed QC on ded799bbc, then hand the draft to AI Watch review) / missed 2027-01-02 01:15: Parallel --changed QC passed 70/73 (2758 passed); 3 heavy checks hit 600s timeout under PC load (was left: Add QC coverage for watcher has_active_work and ai_watch cmd_status readiness, verify red/green, run changed QC and push draft PR #787) / missed 2027-01-02 01:40: External io_load.py on C:/ and D:/ slowed git-fixture temp dirs past 600s limit (was left: Verify check_ai_failover, check_ai_completion, check_worked green, update task file and push draft PR #787) / missed 2027-01-02 02:20: Main moved 16 commits and touched 4 PR files; past changed QC runs took 1400-1600 s (was left: Verify check_ai_failover, check_ai_completion, check_worked green using E: temp dir (avoiding C: io_load.py contention), update task file and push draft PR #787)
ETA: 2027-01-02 09:45
Left: Changed QC on merge 49fdbe841, push to PR #787, track GitHub CI to squash-merge
ETA-why: Main moved 16 commits and touched 4 PR files; past changed QC runs took 1400-1600 s
Queue-reason: wake
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102084749
Lease-until: 2027-01-02 09:38 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 08:55 +0700
Branch: claude/ai-watch-blocked-notices
Last commit: ec4f51e7
Plan: A53-7

## Goal
Surface blocked tasks and show consistent provider readiness.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Send each actual person blocker through an existing authorized local board/chat notification surface with task link, concrete decision, blocked step and evidence. Deduplicate and never resend a writer on a still-unresolved person gate. Other eligible and independent tasks continue. Eliminate contradictory readiness by reporting quota recovery, enabled state, active slots and task fit separately. Use already-authorized access; do not bypass safety or approval checks.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Objections
- 2027-01-02 08:55 (claude): The last approval is same-vendor. `.local/ai_watch/reviews.jsonl` shows writer gemini and reviewer gemini, verdict APPROVE, on head `873f80bf`. The rule in `docs/ai_rules/packs/task_work.md` asks for another vendor first. The fix under review only added QC assertions, and earlier rounds had cross-vendor reviews (gemini on claude_agy's head `c64fcfe3`). So the risk is small, but the approval is weaker than the rule asks.
- 2027-01-02 08:55 (claude): AI Watch marked PR #787 ready at 2027-01-01T19:41Z (`gh api .../issues/787/timeline`), but the PR was `CONFLICTING` with main, so no CI ran on `ec4f51e7`. Fix: merge `origin/main` (only `docs/PLAN.html` and `docs/plan_state.js` conflicted), run changed QC, push.

## Doing now
2027-01-02 (gemini, auto-20270102004107): Resolved both 00:41 review findings by adding QC assertions in `qc/checks/check_ai_failover.py` for `Watcher.has_active_work` (before/after person notice and non-person wait) and `ai_watch.cmd_status` (configured dispatcher with `--out` switches/state and read-only verification). Using `mice-debugging`, `mice-contract-check`, `mice-verification`, `token-thrift`.
2027-01-01 (codex, auto-20270101201819): Resolve all five findings below. Use the exact reviewed Git head and writer conversation for writes, recover committed deletions only after checking ownership, run draft and reviewer timeout safeguards during waits, verify the link against origin or the checkout, and test the voice handoff. Scope is AI Watch and its QC. No live provider trials are required. Using mice-debugging, mice-contract-check, mice-verification and token-thrift.
2027-01-01 (codex, auto-20270101185037): Reviewed the draft at `fe9465ce`, fixed three notice regressions, reconciled with `origin/main`, and verified code at `790ed288`. AI Watch owns independent approval and readiness on the pushed checkpoint.

1. In `tools/handoff_lease.py` and `tools/limitwatch/completion.py`, hold recorded waits before worker exit, wake, lost owner and open PR repair. Check the blocked and ordinary paths in `qc/checks/check_ai_completion.py`.
2. In `tools/handoff.py` and `tools/limitwatch/lease_dispatch.py`, block queue, send and claim on an active wait, and deduplicate notices by decision. In `tools/limitwatch/watcher.py`, write the local event, and in `tools/limitwatch/review_gate.py`, retain and checkpoint the human decision when the review budget ends. Check claims, independent dispatch and review expiry in `qc/checks/check_ai_failover.py`, `qc/checks/check_ai_dispatch.py`, `qc/checks/check_report_fix.py` and `qc/checks/check_review_gate.py`.
3. In `tools/handoff_live.py` and `tools/ai_watch.py`, share provider switch, quota and slot accounting. Check fresh, limited and unknown provider states through `qc/checks/check_handoff_live.py` and `qc/checks/check_ai_failover.py`.
4. Run changed QC and verify the generated system map. Leave the labeled draft for AI Watch's independent review and verify delivery through GitHub.

## Facts found
- 2027-01-02 09:22 (claude): GitHub quick-qc 53234640421 and full-qc 53234640424 passed on `2edb1a367` (CLEAN). AI Watch converted PR #787 back to draft at 01:59Z after the `aa9f57ad2` push; the auto-merge sweep at 02:19Z logged `#787: skipped, draft`.
- 2027-01-02 09:11 (claude): Merged `origin/main` `28f75f8f` as `49fdbe841`. Only the plan files conflicted, and both rows were kept. Changed QC on `aa9f57ad`: 3395 passed, 2 failed in 859 s. `check_systems` failed on a stale `docs/systems/agents.md`, fixed with `tools/systems.py build`. `check_drive_root_guard` flagged `E:/tmp_qc_claude`, my own TEMP folder for this run; it was moved into `.local/ai-scratch/`. Rerun of both: 50 passed, 0 failed. Rule-check trial (haiku): 3 findings, 1 real (stale verification cells, now updated). The `cmd_status` fetch only refreshes remote refs and writes no watcher state; the `BUDGET_FOLD` split decision is the real decision after `max_folds`.
- 02:20 (gemini, auto-20270102004107): Resolved both 00:41 review findings in `qc/checks/check_ai_failover.py` (`_check_watcher_autostop` + new `_check_cmd_status_readiness`; no production code changed). Focused run passed 21/21 in 16 s; in-memory mutations caught 4/4 (`watcher.py:146-149`), 2/2 (`ai_watch.py` `--out` switch/state), 3/3 (`if w.dispatcher:`). Local `--changed` QC passed 70/73 checks (2758 assertions, 0 assertion failures in 1472.3 s); 3 checks (`check_ai_failover`, `check_ai_completion`, `check_worked`) hit the 600 s hard timeout because external `io_load.py` processes (PIDs 17392 on `D:/`, 23976 on `C:/Program Files`) saturated PC disk I/O (even `handoff.py renew + eta` took 11m44s). Running full `check_ai_failover` directly with `TEMP` on `E:` passed 162/162 (0 failed) in 1367.1 s; `check_ai_completion` and `check_worked` touch no files changed in this round and passed GitHub full-qc (`53168504288`) on exact production head `ded799bbc`.
- 23:58 (claude_agy): Lease check CONTINUE. Codex challenge on the missed 20:04 time accepted: move on to changed QC for `ded799bbc`. Fix commit `d2f275d90` is already on PR #787 (draft, `auto-merge`, CLEAN). GitHub quick-qc run 53168504296 and full-qc run 53168504288 (8 Linux shards + Windows) passed on exact head `ded799bbc`. Only `promt.md` has real local changes (outside the PR); the other dirty files are stat-only, no content diff. `git merge-tree` with `origin/main` `fb472e1c` has no conflict. Local changed QC started at 23:58 with CPU at 82% and 10.6 GB free RAM; log `.local/ai-scratch/qc_claude_agy.log`.
- 00:10 (claude_agy): Local changed QC on `ded799bbc`: 3117 passed, 1 failed in 638.4 s (QC held new checks in 25 of 54 load samples). The one failure was `check_faces_presence` ("local model is switched off in config/voice.json"). That check owns no file in this task and `config/voice.json` is unchanged. Rerun alone: 13/13 passed in 26.7 s, and GitHub full-qc passed it on the same head. So it is a load or parallel-run flake on this PC, not a regression here (cause not proven). `check_ai_failover` passed in 308.4 s. Draft stays for AI Watch's independent review.
- 20:32 (codex): The first focused replay passed 36/36 in 109.38 s with the fixes. Its baseline had 26 passes and 10 failures in 113.61 s, covering deleted task recovery, draft and timeout handling, published links and legacy voice text. The replay loaded the old review module after the completion module imported it. The corrected replay loads it first and tests a remote-only head move separately from the newer conversation.
- 20:44 (codex): The corrected baseline had 27 passes and 15 failures in 149.09 s. It reproduced a newer conversation getting blocked and a notice firing after a remote-only head move. It also reproduced every previously confirmed failure. The `CHANGES` verdict was verified in each of the three exhaustion fixtures.
- 20:48 (codex): The corrected fixed replay passed all 42 assertions in 212.00 s. It preserved both stale-review cases, restored and published the missing task, held and timed out a reviewer, linked both published refs, and kept the legacy voice step and evidence. Compile and whitespace checks passed on the scoped files. Changed QC started and reports CPU and RAM deferrals. Logs are in `.local/ai-scratch/wait_for_obb_n1iz.log`, `wait_for_ewtr7yy7.log` and `qc/last_run.log`.
- 19:00 (codex): PR #787 remained a labeled draft at `fe9465ce` and GitHub ran no checks on that conflicting head. Main at `7de574c10` conflicts in the generated changelog and `check_handoff_live.py`. Rebuilt the changelog and kept both the readiness assertions and main's JSON board check.
- 19:06 (codex): A focused baseline replay gave 13 passes and 3 failures in 90.97 s. Completion and discovery each emitted a stale target for a local-only blocker, then deduplicated any correction. A structured blocker containing only a decision emitted an empty step. Both notice paths now carry the local path and the dispatcher confirms it contains the same gate before linking to it.
- 19:13 (codex): The first fixed replay passed 15 of 16 assertions. Its completion fixture successfully pushed to its bare origin, so a local-only assertion could not exercise the failure. The corrected fixture made the push fail, verified the blocker was absent from origin, and checked both a valid local link and a stale checkout. An intermediate fixture run exposed a redundant `decode()` on Git's text output. With that fixed, all 18 assertions passed in 81.58 s. Merge commit `3f707eaa` incorporates `7de574c10`. Changed QC took the shared lock at 19:12:39.
- 19:41 (codex): Changed QC on code commit `790ed288` passed all 73 checks (3094 assertions, 0 failures in 1599.6 s). The full completion check passed 113 assertions in 291.1 s. `origin/main` moved to `d684a9b6` during the run and Git's merge simulation found no conflict. Started the repository mutation check for the completion notice link.
- 19:57 (codex): The repository mutation run caught the missing local completion link with the `one actionable notice across completion and discovery` assertion at 19:54. `git diff --exit-code HEAD -- tools/limitwatch/completion.py` confirmed byte-equivalent tracked source after restoration. The restored-code check was still running.
- 20:03 (codex): `tools/sabotage.py --check ai_completion` finished 1/1 caught, restored and green. The tracked completion blob matches `HEAD`. Fresh `origin/main` was still `d684a9b6` and merged cleanly in simulation; the exact lease check returned `CONTINUE`.
- Changed QC also logged regex escape warnings, a truncated discovery-thread traceback, and an unavailable OpenVINO GPU backend. None failed a check. Full QC on this PC, live approval prompts, and paid provider trials for this fix were not run.
- Live lease codex/auto-20270101120657; fetched task branch matches 01e37b75, rule generation clean. Correct remote branch includes claude/ prefix.
- Local events.log 2027-01-01 10:57–11:15 shows one REASSIGN and four RESEND launches of tech-room-1224 before 5afc3f94 recorded the person gate. Its old merge/reopened interpretation is separate from holding a recorded gate.
- completion._check_ended diverts open PRs before its late Status-only test. _start_next may requeue a waiting writer; final claim can also bypass verdict on forced reassignment. Lost owner alone cannot prove a person gate.
- Claude plan review (configured architect tier, 2027-01-01) confirmed the above exit path and advised distinguishing person from idle/hardware waits. Local response: .local/ai_watch/briefs/blocked-notices-plan-review.txt. Provider status still requires local verification.
- handoff_live.ai_statuses says free using pinger state alone. AI Watch status prints old availability; dispatch also checks current quota, failover, measured burn, active load and tier fit.
- Isolated person-gate replay passed 12 assertions. Disabling the completion hold in memory failed 3 assertions covering waiting/backoff, after/takeover, and state preservation. The full local `check_ai_completion` run exceeded its 600-second check limit.
- Draft [PR #787](https://github.com/Mannaja78520/final_proj_mice/pull/787) was opened at `805346ae` with `auto-merge`. First Quick QC run `53096762657` passed 614 assertions and reported a stale Studio map. Full QC run `53096762749` reported that map, missing plan paths, lost claim reason, outdated board text, and two fixture crashes. Windows passed. The unrelated flash check failed in parallel and passed on retry.
- The Studio map treated the fixture's `state.json` string as a reference to Studio `state.js`. Renaming the arbitrary test file restored the system map without adding a Studio change.
- 2027-01-01 16:40 (claude): PR #787 was `dirty` (conflict with main) so GitHub ran no checks on `63fa974d`. Merged `origin/main` as `15c3658f`; only `docs/CHANGELOG.md` conflicted and was rebuilt with `tools/changelog.py build`.
- 2027-01-01 16:56 (claude): local `run_qc.py --changed --quiet` on `15c3658f`: 3013 passed, 3 failed in 843 s. `check_systems` failed on stale `docs/systems/agents.md` (new `check_review_gate` link), fixed by `tools/systems.py build`. `check_friend_api` and `check_voice_identify` crashed with WinError 10061 while CPU was above 75%; rerun alone with `check_systems`: 149 passed, 0 failed. Both checks own no file in this task.
- 2027-01-01 17:10 (claude): pushed `d17a18d4` to PR #787 (now MERGEABLE, draft, label `auto-merge`). GitHub quick-qc run 53123012617 passed; full-qc run 53123012654 passed on all 8 Linux shards and Windows. PR body updated with `gh pr edit` (the GitHub MCP token got 403).
- PR body needs a filled `Not run:` line for `tools/pr_body.py` in quick-qc; the old body had none.
- Gemini's independent plan review identified manual dispatch, revised decisions, tier gating, review checkpoints, and read-only status as missed paths. The second checkpoint addresses them. The authorized notification surface is the local handoff board and its AI Watch event log. Prasan and scheduled morning reporting are outside this task's delivery criteria.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0fec3403

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Generated changelog | modified | Changelog built | 805346ae |
| `docs/PLAN.html` | A53-7 tracked in the plan and handed to AI Watch | modified | Updated review handoff, changed QC not run | uncommitted |
| `docs/changelog/entries/2027-01-01-ai-watch-blocked-notices.md` | Internal changelog | added | Changelog built | 805346ae |
| `docs/plan_state.js` | Published A53-7 plan status | modified | Generated by plan tool, changed QC not run | uncommitted |
| `docs/systems/agents.md` | Generated map lists check_review_gate | modified | check_systems passed; GitHub full-qc passed at d17a18d4 | d17a18d4 |
| `promt.md` | unrelated local prompt log, outside the PR | modified | not applicable | uncommitted |
| `qc/checks/check_ai_completion.py` | Replay published branch, main and legacy voice notices | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `qc/checks/check_ai_dispatch.py` | Bind shared readiness in dispatch fixture | modified | Local changed QC 3013 passed (3 unrelated reruns passed); GitHub quick-qc and full-qc passed at d17a18d4 | 7e7a1a29 |
| `qc/checks/check_ai_failover.py` | Tier fits, manual dispatch guards, watcher autostop person/non-person waits, and cmd_status readiness/read-only fixture | modified | Focused 21/21 + mutations 4/4, 2/2, 3/3 caught; full check 162/162 on E: TEMP (1367.1s under external io_load.py) | 4ad33615 |
| `qc/checks/check_handoff_live.py` | Live board behavior, link and stale lease expectations | modified | Changed QC 3094/3094 including main's retained JSON board assertion | 7e7a1a29 |
| `qc/checks/check_report_fix.py` | Add current queue and notice methods to fixture | modified | Local changed QC 3013 passed (3 unrelated reruns passed); GitHub quick-qc and full-qc passed at d17a18d4 | 7e7a1a29 |
| `qc/checks/check_review_gate.py` | Replay stale review ownership, deleted task recovery and waiting review timeout | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `tools/ai_watch.py` | Use a read-only provider snapshot with configured watcher state | modified | Local changed QC 3013 passed (3 unrelated reruns passed); GitHub quick-qc and full-qc passed at d17a18d4 | 7e7a1a29 |
| `tools/handoff.py` | Reject timed and person waits during queue and send | modified | Local changed QC 3013 passed (3 unrelated reruns passed); GitHub quick-qc and full-qc passed at d17a18d4 | 7e7a1a29 |
| `tools/handoff_lease.py` | Use legacy next action and blocker evidence | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `tools/handoff_live.py` | Verify the published ref for board notices | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `tools/limitwatch/completion.py` | Verify reviewed ownership, recover task from Git and enforce draft and reviewer safeguards | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `tools/limitwatch/lease_dispatch.py` | Verify and use published refs and local notice paths | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `tools/limitwatch/review_gate.py` | Apply changes only to the reviewed head and writer under the task lock | modified | Replay 42/42; changed QC on merge `aa9f57ad`: 3395 passed, 2 failed (stale map, own temp dir), both fixed, rerun 50/50 | d2f275d9 |
| `tools/limitwatch/watcher.py` | Deliver notice to local log with Watcher active | modified | Local changed QC 3013 passed (3 unrelated reruns passed); GitHub quick-qc and full-qc passed at d17a18d4 | 805346ae |

## Next
1. AI Watch: independent review of head `2edb1a367` on draft PR #787, by another vendor than gemini if one is free (the last approval was gemini reviewing gemini). The review should cover the merge of main (`49fdbe841`), which auto-merged `check_ai_completion.py`, `ai_watch.py`, `handoff.py` and `watcher.py`. GitHub quick-qc run 53234640421 and full-qc run 53234640424 (8 Linux shards and Windows) passed on `2edb1a367`. On approval mark ready; the auto-merge sweep then squash-merges.

## Status check
- 2027-01-02 09:16 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 02:28 +0700 (gemini): error: conversation "auto-20270102004107" not found
- 2027-01-02 01:14 +0700 (gemini): error: conversation "auto-20270102004107" not found
- 2027-01-01 12:35 +0700 (codex): status query failed: Command '['codex', 'exec', '--skip-git-repo-check', '-m', 'gpt-6-luna', '-c', 'model_reasoning_effort=low', 'resume', 'auto-20270101120657', 'Status check on ai-watch-blocked-notices: what step are you on, any blocker,

## Tried
- Tried 2027-01-01 13:07:54 codex (hard): Run the whole completion check on the local PC first - failed: The check hit its 600-second process limit while local QC repeatedly deferred for CPU and RAM. The isolated 12-assertion replay and three-failure mutation supplied narrower evidence.
- Tried 2027-01-01 13:08:01 codex (architect): Use draft head 805346ae to verify the integration in GitHub CI - failed: GitHub quick run 53096762657 and full run 53096762749 found the stale generated map, missing paths in the plan, four assertion or fixture regressions. Windows passed.
- Stronger 2027-01-01 13:19:41 gemini (hard): Use isolated regressions then GitHub CI and address independently identified manual dispatch, revised decision, review durability, and tier/status gaps.
- Tried 2027-01-02 01:32:26 gemini (architect): a code change - failed: still red: check_ai_failover
- Stronger 2027-01-02 08:53:28 claude (architect): claude works on it now, model opus, effort high

## Plan review
- Round 1, gemini: CHANGES
  - `tools/ai_report.py:29,98` only reads `BROKEN_EVENTS = ("GIVE_UP", "BLOCKED", "LOOP")` (and `main_python/ai_status.py:13` ignores `Waiting-for`), so `NEEDS_PERSON` notices emitted by `notice_person()` never reach Prasan or morning reports.
  - `tools/limitwatch/lease_dispatch.py:301-313` deduplicates `person_notified[task.name]` on `task.branch` alone, silently dropping an updated `## Blocked` decision or a second person gate reached on the same branch between ticks; key on a hash of the notice/blocked content instead.
  - `tools/handoff_live.py:604-611` computes `tier fit` from `has_capacity()` without checking `readiness_hold` or `enabled`, so `OFF` (where `q=None` yields `budget=1`), `limited`, `paused`, and low-quota providers still print `tier fit simple, normal, hard, architect`—and neither `check_ai_failover.py` nor `check_handoff_live.py` tests `provider_lines` on `OFF`/limited/low-quota with `capacity_known=True`.
  - `tools/limitwatch/review_gate.py:251-265` writes `Waiting-for: person` and `## Blocked` only locally without committing/pushing or setting `Status: blocked`, leaving the notice's GitHub `#blocked` link and other PCs without the gate; `qc/checks/check_review_gate.py` also lacks assertions for `## Blocked` and `NEEDS_PERSON`.
  - `tools/handoff.py:222-246,698-770` misses `task.waiting`: `send --dry-run` still chooses an AI, `send` can requeue or register a pending takeover on a person-gated task, `queue` sets `Queue: auto` on waiting tasks, and `send` still calls `ai_skip_reason` instead of `readiness_hold` (missing `near_limit`).
  - `tools/ai_watch.py:431-438` passes the live `w.dispatcher` into `provider_readings` and runs `discover_tasks(do_fetch=True)` during read-only `status` (allowing `QUOTA BACK` writes to `events.log` without saving `state.json`), and `tools/limitwatch/completion.py:782-784` returns early on `task.waiting` before stall/loop/budget/near-limit guards, letting a hung worker run indefinitely.
- Round 2, gemini: CHANGES
  - `tools/handoff_lease.py` calls `quote(task.branch, safe="")`, encoding `/` in prefixed branches (`claude/...`, `codex/...`) as `%2F` so every GitHub `#blocked` link 404s; use `safe="/"` and assert the full URL in `check_handoff_live.py`.
  - `tools/limitwatch/review_gate.py` publishes `REVIEW_STUCK` through `d.completion.checkpoint()`, whose `_checkpoint_owner()` (`completion.py`) rejects released leases (`Owner:` empty, normal PR flow), silently falling back to an unpushed local write while `notice_person` links to `origin#blocked`; `check_review_gate.py` never checks `origin` or a released-lease writer.
  - `tools/ai_watch.py` calls `HL.provider_readings(w.repo_root, now, w.quota_reader)`, ignoring `--config`/`--out` switches and state while passing `w.quota_reader` (bound to `w.state`), and still runs `discover_tasks(do_fetch=True)` during read-only `status` (redundant right after `tick`); no check tests `cmd_status` with a configured dispatcher.
  - `tools/limitwatch/completion.py` reads only local `task_path` instead of `self._task(name, job)` (missing remote/other-worktree `Waiting-for: person`), still skips stall/loop/budget/near-limit guards when `_stop()` returns `False`, and leaves the killed worker's lease and `Queue: auto` set; `_check_running`'s `task.waiting` path is untested in `check_ai_completion.py`.
  - Missing tests for new paths: `check_ai_failover.py` does not test `Watcher.has_active_work()` staying alive while `needs_person_notice` is true and auto-stopping once notified, and nothing tests `handoff.py send` blocking on `near_limit` via `readiness_hold`.
  - `ai-watch-blocked-notices.md` still lists `docs/systems/studio.md` as `modified | uncommitted` (contradicting `## Facts found` that Studio is untouched) and omits modified `tools/handoff.py` and `qc/checks/check_review_gate.py`.

Plan decision: codex - Keep the notice on the authorized local board and event log. The named branch URLs with either escaped or literal separators returned HTTP 200 on PR #787. Respect configured AI Watch state, hold a verified remote wait in a running worker, and publish an exhausted review gate only on the unchanged managed review head after release. Use the real local path if publishing is unavailable. A separate AI must still review the code before readiness.

## Review findings
By gemini, 2027-01-02 00:41 +0700. Fix each one, or write here why it is wrong.

tools/limitwatch/watcher.py:151, the entire change to `has_active_work` (staying alive while `needs_person_notice` is true and auto-stopping on `task.waiting` once notified) has no QC check so reverting it breaks nothing, add assertions in `qc/checks/check_ai_failover.py` (`_check_watcher_autostop`) covering `has_active_work` before and after a person notice and on a non-person wait.
  - Resolved (gemini, 2027-01-02): Added 4 assertions in `_check_watcher_autostop` covering unnotified person wait (`True`), notified person wait with live lease + `Queue: auto` (`False`), and non-person hardware wait with and without dispatcher (`False`). Reverting `watcher.py:146-149` fails all 4.
tools/ai_watch.py:430, the entire `if w.dispatcher:` readiness block in `cmd_status` is never executed by any QC check (`check_ai_watch.py` runs `status` with `providers={}` so `w.dispatcher` is `None`), add a fixture test in `qc/checks/check_ai_failover.py` (or `qc/checks/check_ai_watch.py`) invoking `cmd_status` with a configured dispatcher and `--out` switches to verify its readiness output and read-only behavior.
  - Resolved (gemini, 2027-01-02): Added `_check_cmd_status_readiness` in `qc/checks/check_ai_failover.py` invoking real `ai_watch.cmd_status` with configured dispatcher and custom `--out` switches/state, verifying `codex` OFF switch, `gemini` limited state, `claude` recovered quota + live slot + tier fit, and unchanged `state.json` / absent `events.log`. Omitting `registry`/`state` fails 2/2; disabling `if w.dispatcher:` fails 3/3.

VERDICT: CHANGES
