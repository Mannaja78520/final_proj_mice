# Track AI worker activity and resume from compact checkpoints

Owner:
Late: missed 2026-12-28 14:40-15:10: Previous worker left an unwired checkpoint module; Claude weekly quota is exhausted (was left: Codex advisor challenge, 3-provider safe activity + read-loop/test classifier + evidence-led resume, FaceReg replay + low-budget live trials, QC + draft PR)
ETA: unknown
Left: Verify exact-head CI, independent review, squash merge, and running watcher
ETA-why: Local QC passed. Fresh CI, independent review and a safe watcher restart depend on the managed delivery gate.
Last commit: 7db01cd8
Queue-reason: review_fix
Priority: urgent
Updated: 2026-12-30 00:10 +0700
Queue: auto
Conversation: auto-20261229232055
Lease-until:
Status: doing
Waiting-for:
Branch: claude/watch-worker-checkpoints
Plan: A53-3
Kind: project
Tier: architect

## Goal
Make AI Watch show what Gemini, Codex and Claude workers are doing and prevent retries from spending tokens on the same investigation. Prove the token savings before delivery.

## Requirements and decisions
- User dispatch 2026-12-29 23:20 +0700: address each round-2 finding, preserve earlier evidence, and leave PR #763 a draft with `auto-merge` for AI Watch to review and advance.
- User chat 2026-12-28: detect what Gemini is doing, resume from checkpoints after stalls without rereading files repeatedly, cover Codex and Claude too, and measure actual token savings.
- Scope is this failure mode only. Coordinate overlapping files with stall-cases and PR 744, keep other live workers and provider switches unchanged, and use fresh origin/main and one task worktree.
- Report safe telemetry only: observable activity type, elapsed time and counts. Never persist private reasoning, prompts, tool arguments or secrets in telemetry or public records. Keep activity, progress and quota separate. Read-only loops must still stop; meaningful long-running tests must not be killed just for quiet output.
- Treat shared task evidence and the verified branch/checkpoint SHA as authoritative, including when provider changes. Profile current provider resume behavior before choosing native same-session resume versus a fresh bounded prompt. Make retries consume previous findings and require a different next action. Do not introduce an unbounded resume loop.

## Doing now
Managed Codex reviewed the five findings at `8d769507`. Repair one-shot progress, legacy lifecycle writes, fresh logs, pending sends, and resume redaction together because they share the launch/stop/resume contract. Verify each with a disposable replay and changed-file QC. Revision `b711ca99` records the plan before edits.
Round ownership: `tools/limitwatch/one_shot.py`, `tools/limitwatch/completion.py`, `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/watcher.py`, `tools/limitwatch/activity.py`, `qc/checks/check_worker_checkpoints.py`, and worker-checkpoints changelog entry/generated changelog. Earlier implementation plans, plan reviews, and trial/QC history are preserved in `8d769507:handoff/tasks/watch-worker-checkpoints.md`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 66369893

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | Add read-loop and test-grace thresholds under completion | modified | changed-file QC | fbed7be8 |
| `docs/CHANGELOG.md` | Regenerate for the review fixes | modified | changelog build | cde9f287 |
| `docs/PLAN.html` | Record A53-3 delivery handoff | modified | plan state and scoped staged diff | this checkpoint |
| `docs/changelog/entries/2026-12-28-watch-worker-checkpoints.md` | Record the worker checkpoint fix | added | changelog build and changed-file QC | fbed7be8 |
| `docs/changelog/entries/2026-12-29-watch-worker-checkpoints-review.md` | Record review fixes | added | changelog build | cde9f287 |
| `docs/experiments/experiment-records.md` | Record the replay and matched live Codex, Gemini, and Claude metrics | modified | all three provider pairs answered all six fields correctly | fe83f306 |
| `docs/plan_state.js` | Publish A53-3 delivery handoff | modified | plan state and scoped staged diff | this checkpoint |
| `docs/systems.json` | Add `check_worker_checkpoints` to `ai-watch` checks | modified | systems build, check_systems, and changed-file QC | f86d70b5 |
| `docs/systems/agents.md` | Regenerate the agents system header | modified | systems build and check_systems | fbed7be8 |
| `docs/systems/ai-watch.md` | Regenerate the AI Watch system header | modified | systems build and check_systems | fbed7be8 |
| `docs/systems/qc.md` | Register the worker checkpoint check in the generated index | modified | systems build and check_systems | fbed7be8 |
| `handoff/tasks/watch-worker-checkpoints.md` | Record review repairs and verification | modified | plan gate and changed-file QC | this checkpoint |
| `qc/checks/check_ai_completion.py` | Isolate fixture capacity and replay tracked send, private errors, and PR quota exits | modified | focused 81/0; repaired changed-file QC | 8dca5f02 |
| `qc/checks/check_ai_dispatch.py` | Isolate the fake CLI from the parent worktree's live lease | modified | 50 focused assertions and changed-file QC | 4d347b0d |
| `qc/checks/check_ai_failover.py` | Exercise canonical Codex logging with capacity isolated in the sending worktree | modified | repaired changed-file QC | f5c0a4da |
| `qc/checks/check_report_fix.py` | Initialize the draft-only completion test's in-memory error cache | modified | repaired changed-file QC | f5c0a4da |
| `qc/checks/check_token_budget.py` | Test progress from worktrees beneath `.local` | modified | changed-file QC (2,592/0) | fbed7be8 |
| `qc/checks/check_worked.py` | End the fake writer before simulating its merge | modified | Windows lock reproduced and cleared by stopping it | 7db01cd8 |
| `qc/checks/check_worker_checkpoints.py` | Replay all five review boundaries with disposable Git and worker state | added | 7/7 mutations caught and restored | 7db01cd8 |
| `tools/ai_watch.py` | Show safe managed-worker activity in status | modified | changed-file QC (2,592/0) | fbed7be8 |
| `tools/gemini_dispatch.py` | Stamped allowlisted `<log>.activity.json` and step `<log>.usage.json` | modified | activity replay, matched native Gemini trial, and changed-file QC | fbed7be8 |
| `tools/handoff.py` | Prepare managed launch from the claimed checkout and canonical log | modified | repaired changed-file QC | 8dca5f02 |
| `tools/handoff_brief.py` | Preserve newest dated `Facts found` in both orders and redact secrets | modified | sabotage proof (1/1 caught) and changed-file QC (2,592/0) | e9f8beaa |
| `tools/limitwatch/activity.py` | Redact shared secret patterns before clipping text | added | shared-pattern mutation caught | cde9f287 |
| `tools/limitwatch/completion.py` | Save only lifecycle updates for owner-checked legacy jobs | modified | legacy replay and narrow guard mutation | cde9f287 |
| `tools/limitwatch/failover.py` | Fixed `"usage limit"` persisted reason; raw text kept in memory only | modified | changed-file QC | f86d70b5 |
| `tools/limitwatch/jobs.py` | Attempt-bound Gemini sidecar check and Codex byte-offset rollout lookup | modified | activity replay and changed-file QC | fbed7be8 |
| `tools/limitwatch/lease_dispatch.py` | Clear non-append logs before collecting the new baseline | modified | old-log mutation caught | cde9f287 |
| `tools/limitwatch/one_shot.py` | Stop read loops and honor in-flight test grace | modified | quiet test and read-loop mutations caught | cde9f287 |
| `tools/limitwatch/watcher.py` | Keep pending send requests active | modified | request-inbox mutation caught | cde9f287 |

## Facts found
- 2026-12-30: Changed-file QC passed 2,995/0 in 657.1s on `7db01cd8`, including the corrected fixture, checkpoint replay, systems, plan, and escalation gates. Runner exited 0 with invalid-escape warnings. Logs: `qc/last_run.log`, `.local/ai-scratch/wait_for_h6le9xsg.log`.
- The earlier ETA challenge is satisfied by verified stop-to-resume and post-claim brief replays, the three recorded matched trials, and the QC records in `8d769507`. A transient GitHub DNS failure at 23:57 cleared and the managed lease renewed until 00:44 +0700.
- Windows lock toggle: with the fake worker still running, reopening produced WinError 32 and no second job. After stopping that worker, reopening launched successfully. The worked-memory fixture now ends its fake writer before simulating post-exit merge tracking. Truncating an open log would allow a late write from the earlier attempt. Reworded the test label that falsely matched the unrelated hub system.
- Gemini advisor traced the fixture crash to reopening after a simulated merge with the first fake worker still holding its Windows log. It also found a substring match to the hub system name in a test label. Restored the accepted plan markers and classified the six saved failed-try rows as deliberate mutations. Advisor: `.local/ai-scratch/wait_for__tuxiu7j.log`.
- 2026-12-29 23:51 +0700: Changed-file QC on `cde9f287` passed 2,962 and failed four in 406.6s. Worker checkpoints passed 27/0. Failures: deliberate mutation runs auto-recorded six failed tries; task compaction omitted the machine-readable plan review; worked-memory fixture raised KeyError demo; the systems check reported the untouched hub-always-on header. Log: `.local/ai-scratch/wait_for_ivhyhjr3.log`.
- 2026-12-29 round 2: The direct legacy guard replay passed all six assertions. Forcing only that guard open failed exactly the stale same-provider callback assertion, while the other five still passed. Two initial standalone calls missed the QC library on the import path and stopped before the fixture ran.
- 2026-12-29 23:41 +0700: Disposable worker replay restored green after 7/7 mutations in 471s. Six hit their named assertions; the legacy identity mutation reported a check crash, so rerun a narrow valid mutation to verify that assertion directly. Plan gate and scoped diff whitespace passed.
- 2026-12-29 round 2: quick QC passed on `8d769507`. [Full QC shard 8](https://github.com/Mannaja78520/final_proj_mice/actions/runs/52562716234/job/162633879474) passed 2,206 assertions and failed one in 124.2s. Its sole failure was the 150-line task-file check after the independent review expanded it. Compact the active file with the earlier evidence preserved in Git.
- Claude advisor confirmed legacy `auto`, `send`, and `resume` leases map to the stored launch time. Verified against the original launch code at `bd34f704`. Older return-style leases require an unambiguous local process record and current lease. Matching only the provider could release a newer replacement. Advice log: `.local/ai-scratch/wait_for_v6yu_utj.log`.
- Round 1 fixes are in `8dca5f02`; fixture corrections in `f5c0a4da` passed changed QC 2,600/0 in 495.7s. Earlier linked-send and Prasan failures, advisor evidence, and checkpoint history remain in `8d769507:handoff/tasks/watch-worker-checkpoints.md`.
- The stopped-worker tests cover lease takeover, rejected push, and the 65-read FaceReg incident; `e9f8beaa` verifies resume evidence in either chronology. Provider telemetry, failover, and previously measured comparisons are recorded in `docs/experiments/experiment-records.md`.

## Acceptance
Prove safe observable activity for three CLI formats, detection of repeated reads without treating them as progress, checkpoint preservation on quiet/stalled/limited workers, and evidence-led restart on both same and different providers. Demonstrate reduced repeated reads and actual measured tokens in a matched comparison, report each provider independently, verify QC, review, merge, and deployed watcher.

## Next
1. Verify quick/full CI at the pushed draft head of PR #763. This managed writer must exit before AI Watch runs its next independent review and marks it ready.
2. Verify squash merge, then reconcile unrelated main-checkout work before safely restarting the watcher currently running from `bd34f704`. Confirm the running revision. Preserve local tracked and untracked work.

## Matched trials complete
- 2026-12-29: Gemini uncached input 52420 to 15205, cache-read 79842 to 59584, output 956 to 615, 17.48 to 13.81 seconds. Both arms accepted. Initial baseline tried a disallowed shell command, then both measured arms used the same read-only prompt without shell.
- Claude ordinary input 14 to 6, cache-read 161393 to 62008, cache-write 24296 to 17080, output 2699 to 983, 24.75 to 12.05 seconds. Both answers independently matched all six values. The original baseline log required a corrected result parser because JSON key order changed.
- Evidence and method recorded in docs/experiments/experiment-records.md. Codex results previously recorded there. Changed QC at this checkpoint passed 2583 assertions with zero failures in 486.9 seconds.

## Plan review
- Round 1, codex: CHANGES
- Round 2, codex: CHANGES
Plan decision: gemini - Adopt all 6 Round 2 Codex safeguards (post-claim worktree brief and launch offsets in handoff.py send, pre-release lease check and pre-launch dirty snapshot in save_wip, started_at-bound Gemini sidecars unlinked pre-launch, fixed "usage limit" reason in failover.py, and shared step-usage collector in both trial arms).
- Full findings and responses are preserved at `8d769507:handoff/tasks/watch-worker-checkpoints.md`.

## Latest delivery order
- 2026-12-28, user chat: Gemini and Codex matched before/after measurements first. Do not merge or update the running watcher until Claude's matched real trial passes too. Do not add auto-merge or mark ready before the evidence for all three is recorded.
- 2026-12-28, measured in provider transcript: Gemini retry starting at 14:18 made 65 reads, covering 46 distinct paths, 35 previously read, with no new code checkpoint. Usage was 185411 input, 13733 output, and 1876897 cache-read tokens. Resume with Codex from f86d70b5 via managed dispatch when capacity allows. Start by reviewing the 1096-line unfinished activity.py for a smaller correct implementation and by locating the missing integration; preserve the checkpoint and skip rediscovery already in this task.

## Tried
- Tried 2026-12-28 18:41:34 codex (architect): Rerun the plan gate after extending Doing now only on disk - failed: check_plan_first still says the plan does not name tools/limitwatch/one_shot.py because plan_gate.py reads committed task history
- Stronger 2026-12-29 21:23:01 gemini (architect): gemini works on it now, model gemini-4-carbon-high, effort high
- Tried 2026-12-29 22:35:19 codex (architect): Focused review regression checks with the linked Codex sender using the shared fixture quota - failed: 211 passed, 1 failed in 349.5s: the fixture had already occupied Codex capacity, so send queued before it could reach canonical log capture
- Tried 2026-12-29 22:48:34 codex (architect): a code change - failed: still red: check_ai_failover
- Tried 2026-12-29 22:49:20 codex (architect): Changed QC using the existing linked-worktree fixture with codex.max_parallel raised - failed: 2591 passed and 2 failed in 506.9s: linked Codex send still queued at the quota-weighted gate, and check_prasan_ai_help double C lacked _last_errors
- Stronger 2026-12-29 22:52:59 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-29 23:34:41 codex (architect): a code change - failed: still red: check_worker_checkpoints
- Tried 2026-12-29 23:36:07 codex (architect): a code change - failed: still red: check_worker_checkpoints
- Tried 2026-12-29 23:36:23 codex (architect): a code change - failed: still red: check_worker_checkpoints
- Tried 2026-12-29 23:37:42 codex (architect): a code change - failed: still red: check_worker_checkpoints
- Tried 2026-12-29 23:38:57 codex (architect): a code change - failed: still red: check_worker_checkpoints
- Tried 2026-12-29 23:40:15 codex (architect): a code change - failed: still red: check_worker_checkpoints
- Stronger 2026-12-29 23:53:50 gemini (hard): gemini answered as advisor, model gemini-4-neon-high

## Review findings
By gemini, 2026-12-29 23:20 +0700. Fix each one, or write here why it is wrong.

- `tools/limitwatch/one_shot.py:55-58`: `one_shot.step()` calls `c.looping()` and `c.stalled()` without `judge_read_loop()` or `in_test_grace()`, so after removing CPU/log progress from `CompletionTracker.progressed()`, a Claude/Codex one-shot job (`stall_minutes: 10`) running a long `qc/run_qc.py` test with no file edits is killed as stalled (with no retry) and read-only loops are not stopped early; fix by evaluating `judge_read_loop` (setting `failed=True`) and `in_test_grace` (gating `c.looping`/`c.stalled`) in `one_shot.step()` as in `completion.py:733-740`, and adding a test for both. **Addressed.** One-shot updates progress before stopping read loops and skips stall or loop checks during correlated tests.
- `tools/limitwatch/completion.py:421-423`: `checkpoint()` returns before running `update_task` when `conversation` or `pre_dirty` is missing, so live `auto_jobs` reloaded from the currently running watcher (`bd34f704`) skip lease release on `PAUSED`, requeue/blocking on `BUDGET_FOLD`, `- Tried` on `LOOP`/`READ_LOOP`, and queue clearing on `one_shot.end` while still popping the job; fix by skipping only code-file staging/pushing when the pre-launch snapshot is absent, while still applying owner-checked `update_task(task_path)` for legacy jobs. **Addressed.** Legacy jobs publish owner-checked lifecycle updates through a task-only checkpoint. The replay also rejects a stale same-provider attempt and preserves pre-staged source.
- `tools/limitwatch/lease_dispatch.py:767-769`: for `gemini`/`claude_agy`, `prepare_launch()` zeroes `log_offset`/`err_offset` without clearing prior `<log>` and `<log>.err` (and `_launch()` does not truncate them when `log in argv`), so `start_record()` captures Attempt 1's old file size into `check_size` (hiding Attempt 2 log growth in `looping()`) and any retry stopped or failing before `gemini_dispatch.py:249` leaks Attempt 1's log/stderr into `activity_seen`, `_how_it_ended()`, and `_same_error()`; fix by unlinking `<log>` and `<log>.err` pre-launch for non-append agents (`agent != "codex"`) and covering a pre-startup Gemini stop with stale `.log`/`.log.err` in `check_worker_checkpoints.py`. **Addressed.** Clear the previous log and stderr before capturing a non-append launch. The replay stops before the Gemini wrapper starts.
- `tools/limitwatch/watcher.py:131`: `CompletionTracker.request()` (`completion.py:505`) moved queued `handoff.py send` requests into `inbox/requests/<task>.json`, but `Watcher.has_active_work()` still globs only `inbox().glob("*.json")`, allowing auto-stop, `start --if-work`, and `idle_improve` to ignore pending send requests if the held lease expires before adoption; fix by also checking `(inbox() / "requests").glob("*.json")` in `watcher.py:131`. **Addressed.** The work check recognizes queued send requests without requiring a fresh lease.
- `tools/limitwatch/activity.py:72-79`: `handoff_brief._clip_section()` (`handoff_brief.py:107`) triggers `redact_text()` on `memory.SECRET` matches, but `redact_text()` only substitutes `SECRET_RE` and `USER_PATH_RE`, leaving `memory.SECRET` patterns such as `-----BEGIN ... PRIVATE KEY` headers and email addresses unredacted; fix by applying `memory.SECRET` (or its private-key and email patterns) inside `redact_text()` and verifying it in `check_worker_checkpoints.py`. **Addressed.** Apply the shared secret matcher before clipping. Replay a synthetic email and private-key header.

VERDICT: CHANGES
