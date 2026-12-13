# Cloud work selection and live PR tracking

Owner:
Tier: normal
Queue-reason: Waiting for isolated QC fix on codex/qc-child-thread-1214
Queue: manual
Conversation: auto-202612131659
Lease-until:
Status: blocked
Waiting-for: qc-child-thread-1214
Updated: 2026-12-14 00:04 +0700
Branch: codex/cloud-board-1213
Last commit: 62d8d2e1
Plan: -

## Goal
Select Cloud-suitable work, track exact GitHub PRs across repos, and prepare Cloud handoffs. Keep independent AI review and token measurement as separate work.

## Doing now
Waiting for the separate isolated QC fix before resuming candidate selection.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7390b168

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/cloud_board.json` | Explicit five user-designated PRs | added | live read-only query 5/5 | e4254b5b |
| `dist/MiceHub.exe` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | Generated change log | modified | changed QC 286/0 | e4254b5b |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-cloud-pr-tracking.md` | Change log entry | added | changed QC 286/0 | e4254b5b |
| `docs/experiments/experiment-records.md` | QC and live lookup evidence | modified | changed QC 286/0 | e4254b5b |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems.json` | Assign config to agents | modified | changed QC 286/0 | e4254b5b |
| `docs/systems/agents.md` | Generated system index | modified | changed QC 286/0 | e4254b5b |
| `qc/checks/check_handoff_live.py` | Cross-repo, CI and missing-data cases | modified | changed QC 286/0 | e4254b5b |
| `tools/handoff_live.py` | Exact PR lookup and fail-closed display | modified | changed QC 286/0 | e4254b5b |

## Requirements and decisions
- User 2026-12-13: resume this task without restarting; push checkpoints and consult the advisor once if stuck.
- User 2026-12-13: the user will send MICE PRs 479, 463, 443 and Photobooth PRs 1 and 2 to Claude; do not duplicate dispatch.
- GitHub PR state does not prove the Cloud session started; never infer execution from PR alone.

## Facts found
- Board originally reads merged history for secondary repos with a limit of one, so exact PR query is required.
- `cloud_github` now queries repository plus PR number and fails closed on GraphQL errors; `cloud_rows` distinguishes merged, closed, open CI and unknown.
- Read-only live lookup returned 5/5 known PRs on 2026-12-13. Changed QC 286 passed, 0 failed, 78.1 s.
- QC and systems build touched generated assets and system headers; compare staged/unstaged changes before committing, do not include unrelated outputs blindly.
- PR #485 is draft. User wants selection and tracking, not merely tracking. No automatic candidate selection or multi-AI review has been implemented.

- Likely source: qc/checks/check_voice_helper.py:79 defines Process without pid; _check_expired_start passes it to VoiceHelper, which adopts it in shared children.CHILDREN at main_python/voice_helper.py:165. stop_all starts threads that call Windows 	askkill with proc.pid at main_python/children.py:94. The original traceback was not found in searched logs; this remains a hypothesis.

- Confirmed 2026-12-13: _check_expired_start leaves its replacement fake process alive; VoiceHelper.start adopts it into global children.CHILDREN, and stop_all calls kill_tree in threads. The fake has no pid. This matches the recorded exception, but the original traceback remains unavailable. A fake PID would risk targeting a real process; isolate the registry instead.
- Resume worktree contains additional generated changes beyond the file table (apps, web assets and system headers); ownership is uncertain. Preserve them and reconcile before staging.

## Done
- Created worktree from fetched main, implemented and tested first tracking slice.

## Next
1. Complete exe rebuild because config changed; record result.
2. Add conservative Cloud candidate selection with explicit blocked/unknown handling, avoid duplicate assigned work and expose actionable briefs.
3. Complete 4-language Help and verification, update experiment evidence, run changed QC and sabotage, then ready PR and label auto-merge.
4. Resume independent reviewer and token measurement task on PR #482 separately.

## Blocked
- Three QC runs recorded the same background-thread AttributeError; the project stall rule requires yield after the second occurrence. QC PASS does not establish a clean run. Individual run durations and exact tested SHAs are unknown; preserve existing logs.
- Advisor consulted once on 2026-12-13; recommended yield, retain draft, trace the fake Process from the existing traceback, and make background-thread failures visible without weakening assertions.

## Resume after yield
- 2026-12-13 19:53: live board showed PR #485 at 6ae6b63b, CI NONE; the QC fix still has no separate task. Existing dirty generated files remain untouched. Advisor already consulted once in the prior round.
- Create a separate narrow QC task for isolating fake process registration and making background thread errors observable; verify it before rerunning changed QC. Preserve this draft PR and unrelated dirty files.
- Locate the test supplying the fake Process from existing traceback; compare its contract with `main_python/children.py:94` and investigate thread lifecycle. Do not rerun the same failing QC unchanged. Then continue candidate selection and verification listed above.

## Checkpoint 2026-12-13 15:11
- Commit e4254b5b implements exact repo/PR tracking in draft PR #485, live lookup 5/5, QC 286/0 and later 936/0; Windows PyInstaller build succeeded.
- A follow-up candidate selector was prototyped but removed before checkpoint: it lacked tests and could include protected docs/ai_rules paths. Implement a conservative selection and tests before enabling it.
- Three changed-QC runs printed the same background thread exception in `main_python/children.py:94`: AttributeError, fake Process has no pid. Both runs reported QC PASS 936/0. Do not treat the thread exception as proof of a clean run; investigate under repo stall rule before continuing.
- Required next: candidate selection, new PR association, four-language Help, full validation and handoff; reviewer/token task PR #482 remains separate.
- Worktree has unstaged generated assets and `dist/MiceHub.exe` from QC/build; do not stage blindly. Exact tracking changes were pushed in e4254b5b.

## Resume checkpoint 2026-12-13 19:56 +0700
- User requested continuation; check returned NEWER_HEAD, fetched and pulled fast-forward (already up to date). Live board showed PR #485 at 50c0c4ef, CI NONE, and no separate QC fix task in working or queued rows.
- Repeated QC thread failure remains unresolved; existing advisor advice and stall rule require a separate narrow QC task and session. Do not rerun unchanged QC or mark PR ready. Existing dirty generated files and binary remain untouched; ownership uncertain.
- Next: create/split the separate QC task on its own branch and session, isolate fake child registration and surface background-thread errors, then verify before resuming this task.

## Resume checkpoint 2026-12-13 19:59 +0700
- Check returned NEWER_HEAD; fetched, pulled fast-forward (already current), then check returned CONTINUE. Live board showed PR #485 at 62d8d2e1, CI NONE, and no queued or active separate QC fix.
- Same known thread failure remains unresolved; prior advisor consultation and stall rule require yield. Do not rerun unchanged QC or mark PR ready. Preserve all existing dirty generated files and binary.
- Next: create the narrow QC fix in a separate task, branch and session; isolate fake child registration and surface background thread errors. Verify that fix before resuming candidate selection and changed QC.

## Resume checkpoint 2026-12-13 20:36 +0700
- Check returned NEWER_HEAD; fetched, pulled fast-forward (already current), then check returned CONTINUE. Live board showed PR #485 at 546d28c6, CI NONE; no isolated QC fix was listed as working or queued.
- Prior repeated background-thread failure and stall rule still require yield; advisor was already consulted. Do not rerun unchanged QC or stage the existing unrelated dirty files.
- Next: create the isolated QC task on its own branch and session, verify the fix, then resume this task.

## Resume checkpoint 2026-12-13 20:54 +0700
- Check returned NEWER_HEAD; fetched, pulled fast-forward, and check returned CONTINUE. Live board showed PR #485 at 588a3a95, CI NONE, with no separate QC fix listed as working or queued.
- Repeated QC thread failure remains unresolved. Prior advisor consultation and stall rule require yield; do not rerun unchanged QC or stage the existing dirty generated files.
- Next: create the isolated QC task on its own branch and session, verify the fix, then resume this task.

## Resume checkpoint 2026-12-13 20:57 +0700
- Check returned NEWER_HEAD, then CONTINUE after fetch and fast-forward pull. Live board showed PR #485 at 0b76a7ac, CI NONE; no isolated QC fix was working or queued.
- Repeated QC thread exception remains unresolved. Prior advisor advice and stall rule require yield; do not rerun unchanged QC. Existing unrelated generated changes remain untouched.
- Next: create and verify the narrow QC fix in its own task, branch and session, then resume candidate selection.

## Resume checkpoint 2026-12-13 23:57 +0700
- Check returned NEWER_HEAD, fetched and pulled fast-forward; check then returned CONTINUE. Live board showed PR #485 at c4676d1f, CI NONE, and no isolated QC fix working or queued.
- Repeated thread failure remains unresolved; previous advisor advice and stall rule require yield. Existing unrelated generated changes remain untouched.
- Next: create and verify the isolated QC fix in its own task, branch and session, then resume candidate selection.

## Resume checkpoint 2026-12-14 00:04 +0700
- Checked lease and live board; fetched and fast-forward pull was already current. Advisor consulted once.
- Created and pushed separate QC task on `codex/qc-child-thread-1214`, commit `7e8f08a6`, based on `origin/main` 4ace240d. Fresh session must claim and complete it.
- Existing unrelated dirty generated files remain untouched. Do not rerun unchanged QC or mark PR ready. Resume after the fix is verified and available.
