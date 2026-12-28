# Track AI worker activity and resume from compact checkpoints

Owner: codex
Late: missed 2026-12-28 14:40-15:10: Previous worker left an unwired checkpoint module; Claude weekly quota is exhausted (was left: Codex advisor challenge, 3-provider safe activity + read-loop/test classifier + evidence-led resume, FaceReg replay + low-budget live trials, QC + draft PR)
ETA: unknown
Left: Verify the source checkpoint in changed-file QC, push it, then run matched Gemini and Claude trials before draft and merge
ETA-why: Gemini and Claude are below the quota floor and the changed-file rerun is pending
Last commit: d2d49df5
Queue-reason: wake
Priority: urgent
Updated: 2026-12-28 18:24 +0700
Queue: auto
Conversation: auto-20261228173157
Lease-until: 2026-12-28 18:48 +0700
Status: doing
Waiting-for:
Branch: claude/watch-worker-checkpoints
Plan: A53-3
Kind: project
Tier: architect

## Goal
Make AI Watch show what Gemini, Codex and Claude workers are doing and prevent retries from spending tokens on the same investigation. Prove the token savings before delivery.

## Requirements and decisions
- User chat 2026-12-28: detect what Gemini is doing, resume from checkpoints after stalls without rereading files repeatedly, cover Codex and Claude too, and measure actual token savings.
- Scope is this failure mode only. Coordinate overlapping files with stall-cases and PR 744, keep other live workers and provider switches unchanged, and use fresh origin/main and one task worktree.
- Report safe telemetry only: observable activity type, elapsed time and counts. Never persist private reasoning, prompts, tool arguments or secrets in telemetry or public records. Keep activity, progress and quota separate. Read-only loops must still stop; meaningful long-running tests must not be killed just for quiet output.
- Treat shared task evidence and the verified branch/checkpoint SHA as authoritative, including when provider changes. Profile current provider resume behavior before choosing native same-session resume versus a fresh bounded prompt. Make retries consume previous findings and require a different next action. Do not introduce an unbounded resume loop.

## Doing now
The stop, checkpoint, and post-claim brief path passed the replay and mutation check. The two matched Codex runs are recorded. Verify the final ownership and push-rejection checks, then push this checkpoint. Keep the work in one PR because stop ownership, checkpoint validity, and launch accounting share the same attempt identity.

1. Add `tools/limitwatch/activity.py` (under `ai-watch` in `docs/systems.json` / `docs/systems/ai-watch.md`):
   - `ActivityTracker`: parses live events across `agy` stream-json, `claude` stream-json, and `codex` rollout JSONL / `codex exec --json`. Hashes read targets in memory only (never persisted) to count `reads`, `unique_files`, and `repeat_reads`. Strictly allowlists fixed phase/kind enums, timestamps/elapsed seconds, and integer counts in `<log>.activity.json`, `state.json` `activity`, and `status` (zero prompts, reasoning, raw args, paths, hashes, or raw parser errors). Provides `redact_text()` (`memory.SECRET` + outside-repo user paths) for repeated stderr / handoff excerpts.
   - `ProgressJudge` (timeout precedence): (a) sample `work_signature` first; (b) evaluate `READ_LOOP` (`max_reads_without_progress`, `max_repeat_reads`, `min_loop_reads` in `config/ai_agents.json`) before granting test grace and charge it as an unproductive round (`worked=False`); (c) use `start_stall_minutes` as a one-time startup deadline until current-attempt activity arrives, then run `stall_minutes` from launch or latest `work_signature` change (reads/heartbeats/log chatter never reset `work_progress_at`); (d) grant `test_grace_minutes` only to a correlated in-flight `active_kind == "test"` call from its fixed start timestamp (heartbeats/`wait` cannot extend it).
   - `CheckpointStore`: stores metadata under main `repo_root/.local/ai_watch/checkpoints/<task>.json` (verified `pushed_sha` vs `local_sha`, git-tracked `branch_files`), validates branch + SHA ancestry against `job_cwd` after claim (invalidating changed files), and writes `.local/ai_watch/briefs/<task>.md` inside `job_cwd` via `tools/handoff_brief.py`.
2. Update `tools/gemini_dispatch.py` and `tools/limitwatch/jobs.py`: `AgyStream` stamps `started_at` in allowlisted `<log>.activity.json` and incremental summed step `<log>.usage.json`; pre-launch unlinks stale sidecars and `jobs.py`/`activity.py` reject sidecars older than `job["started_at"]` and bind `codex_rollout()` to pre-launch `log_offset`/`err_offset` and `started_at`.
3. Update `tools/handoff_brief.py`, `tools/limitwatch/failover.py`, `tools/limitwatch/completion.py`, `tools/limitwatch/lease_dispatch.py`, `tools/handoff.py`, and `tools/ai_watch.py`: tail-prioritize `Facts found` in `handoff_brief.py` with secret redaction; persist fixed `"usage limit"` reason in `failover.py` while parsing raw output in memory; verify stopped attempt owns branch + lease BEFORE releasing lease in pause/provider-off/fold and skip pre-launch dirty edits (`pre_dirty` snapshot) in `save_wip()`, distinguishing `pushed` vs `local_only` checkpoints on `STALL`/`READ_LOOP`/`LOOP`/`NEAR_LIMIT`/exit; route `lease_dispatch.py` and `handoff.py send` through shared post-claim `job_cwd` brief and pre-launch offset/dirty bookkeeping without replenishing `strikes`/`max_no_progress`/`escalate`; display allowlisted `auto_jobs` activity in `tools/ai_watch.py status`.
4. Add `"check_worker_checkpoints"` to `ai-watch` in `docs/systems.json` (`tools/systems.py build`), verify `qc/checks/check_worker_checkpoints.py` + `tools/sabotage.py`, measure replay + matched live trials using the shared step-usage collector in both arms in `docs/experiments/experiment-records.md`, add changelog (`docs/changelog/entries/`, `docs/CHANGELOG.md`), and pass `python qc/run_qc.py --changed --quiet`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c74604e7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | Add read-loop and test-grace thresholds under completion | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | Regenerate the changelog | modified | changelog build | uncommitted |
| `docs/PLAN.html` | Register A53-3 in STATE | modified | plan.py add | uncommitted |
| `docs/changelog/entries/2026-12-28-watch-worker-checkpoints.md` | Record the worker checkpoint fix | added | changelog build | uncommitted |
| `docs/experiments/experiment-records.md` | Record the replay and matched live Codex metrics | modified | both Codex answers accepted | uncommitted |
| `docs/plan_state.js` | Publish A53-3 in the plan mirror | modified | plan.py add | uncommitted |
| `docs/systems.json` | Add `check_worker_checkpoints` to `ai-watch` checks | modified | not run | f86d70b5 |
| `docs/systems/agents.md` | Regenerate the agents system header | modified | systems build | uncommitted |
| `docs/systems/ai-watch.md` | Regenerate the AI Watch system header | modified | systems build | uncommitted |
| `docs/systems/qc.md` | Register the worker checkpoint check in the generated index | modified | systems build | uncommitted |
| `qc/checks/check_ai_completion.py` | Isolate live heavy-slot capacity from disposable fixtures | modified | scoped QC | uncommitted |
| `qc/checks/check_token_budget.py` | Test progress from worktrees beneath `.local` | modified | not run | uncommitted |
| `qc/checks/check_worker_checkpoints.py` | Replay provider activity and checkpoint publication | added | scoped QC and caught mutation | uncommitted |
| `tools/ai_watch.py` | Show safe managed-worker activity in status | modified | scoped QC | uncommitted |
| `tools/gemini_dispatch.py` | Stamped allowlisted `<log>.activity.json` and step `<log>.usage.json` | modified | not run | uncommitted |
| `tools/handoff.py` | Prepare the managed launch from its claimed checkout | modified | scoped QC | uncommitted |
| `tools/handoff_brief.py` | Tail-prioritize `Facts found` and redact secret lines | modified | not run | uncommitted |
| `tools/limitwatch/activity.py` | Allowlisted 3-CLI activity, timeout judge, checkpoint store | added | not run | uncommitted |
| `tools/limitwatch/completion.py` | Save a stopped attempt before retry or transfer | modified | scoped QC and caught mutation | uncommitted |
| `tools/limitwatch/failover.py` | Fixed `"usage limit"` persisted reason; raw text kept in memory only | modified | not run | f86d70b5 |
| `tools/limitwatch/jobs.py` | Attempt-bound Gemini sidecar check and Codex byte-offset rollout lookup | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Bind a fresh launch to its exact lease and compact brief | modified | scoped QC | uncommitted |
| `tools/limitwatch/one_shot.py` | Save the one-shot lease release and owned work together | modified | not run | uncommitted |

## Facts found
- 2026-12-28 18:24 +0700: A disposable `d2d49df5` checkout reported `?? half.py`, then `A  half.py`, but kept the same progress signature in both states. Its absolute path included the machine's `.local/ai-scratch` temp directory. The existing filter checked the absolute path and excluded the entire checkout, so real files made no progress. Filter the Git-relative path and keep the test checkout under `.local` on every machine.
- 2026-12-28 18:22 +0700: The changed-file run finished in 533.7s with 2492 passed and 10 failed. The checkpoint replay passed all 16 assertions in 45.6s. The changelog check started before the entry was staged, and the checked-dispatch fake CLI timed out after 30s. Found two branch regressions in existing checks: one-shot idle-end cleared the lease before saving work, and the token-limit reason hid an existing no-progress loop diagnosis. An isolated run at unmodified `d2d49df5` reproduced the other five token-budget failures (22 passed, 5 failed in 51.3s, `.local/ai-scratch/wait_for_4480vnoa.log`), including the missing extension after editing `half.py`. Determine why the fixture edit did not count before changing production behavior. First changed-file log: `.local/ai-scratch/wait_for_rggor2_8.log`.
- 2026-12-28 18:12 +0700: PR #744 is still an open draft and GitHub reports a merge conflict. It overlaps `config/ai_agents.json`, `completion.py`, `failover.py`, and `check_ai_completion.py`. Keep the branch focused and compare those files with fresh `origin/main` before the checkpoint draft and merge. The two remaining CLI trial entrypoints were checked without launching either provider. The reusable local script is `.local/ai-scratch/watch_checkpoint_trial.py`.
- 2026-12-28 18:07 +0700: `tools/sabotage.py` removed the `STALL` checkpoint call. The silent-startup assertion caught it, and the tool restored the file and reran the replay green. Log: `.local/ai-scratch/wait_for_pexn0uii.log`. Added the previously unresolved placeholder plan ID to the AI Watch area as `A53-3`.
- 2026-12-28 18:05 +0700: The two native Codex CLI arms accepted all six expected values. Same model `gpt-6-luna`, low effort. Baseline → checkpoint: 188785 → 43371 total input tokens (171566 → 31585 cached), 1027 → 146 output tokens, 94.95 → 21.39 seconds, 3 → 0 read events, 3 → 1 search events. The rollout reported 2 → 0 errors. These measure an evidence-led resume on the fixed source snapshot, not a production incident savings estimate. Raw counts and setup are in `docs/experiments/experiment-records.md`.
- 2026-12-28 18:01 +0700: Seven targeted checks passed 266 assertions in 270.6s after isolating the live capacity input and correcting the launch timestamp and brief length. Log: `.local/ai-scratch/wait_for_8r_n8rvc.log`. Added a conversation-change assertion and a silent-stall mutation check after that run.
- 2026-12-28 17:54 +0700: Reran the two failing checks at unmodified `d2d49df5` in a detached worktree. 128 passed, 3 failed in 264.8s. The same exhausted-method, takeover and released-lease expectations failed there while a live Codex hard slot was occupied. Isolate that host capacity input in the disposable test. Prompt length and merge timestamp were new. Rebuild the prompt from the claimed HEAD, keep the brief reference short, and stamp the attempt from the caller's launch clock.
- 2026-12-28 17:48 +0700: The new disposable-origin checkpoint replay passed all 6 assertions in 33.9s, including the 65-read incident replay, fresh attempt, and silent startup. The seven-check scoped QC run took 333.3s and had 253 passed, 5 failed. The failures were reassignment prompt length and four completion expectations (exhausted methods, takeover target, released lease, merged proof). Compare against `d2d49df5` before changing those expectations. Full output: `qc/last_run.log` in this checkout.
- FaceReg incident on 2026-12-28 (`088b439a`, `7fe28fff`, `b4580077`): 3 managed Gemini attempts used 804174 new input, 60823 output, 8776568 cache-read tokens, 222 `read_file` calls across 90 unique paths, 0 commits; all 3 logged `status: unreported` in `token_usage.jsonl` because `gemini_dispatch.py:155` wrote `.usage.json` only after `proc.wait()` from `result`.
- `agy --output-format stream-json` emits real-time `step_update` events (`step_type: tool` with `state: ACTIVE|DONE` and `tool_name`; `step_type: agent_response` with per-step `usage` whose sum equals `result.usage`). `AgyStream` (`tools/gemini_dispatch.py:67-105`) dropped all non-text events, leaving `log_size == 0` during reads and causing 8m `start_stall_minutes` kills.
- Codex (`~/.codex/sessions/.../rollout-*.jsonl`, found via `.log.err` `session id:`) emits `response_item` (`custom_tool_call:exec`, `function_call:wait`, `reasoning`) and `event_msg:item_completed` (`CommandExecution`, `FileChange`, `AgentMessage`; on Windows PowerShell `parsed_cmd.type` is mostly `unknown`, so command classification must inspect command verbs in memory without persisting text). Claude (`claude-*.log` stream-json) emits `assistant` `tool_use`/`thinking`/`text`, `tool_progress`, `user` `tool_result`, and `result`.
- `completion.py:670` did not call `save_wip(job)` on `STALL`; `ai_watch.py:384-421` (`cmd_status`) omitted `state["auto_jobs"]`; `handoff_brief.py` existed (`build_task_brief`) but `lease_dispatch.py` never called it.
- Resume profile: native `-r`/`--resume` cannot cross providers, fails `check_fresh_resume.py`, and re-sends 120k-180k bloated stall context (vs ~20k-30k fresh start). Fresh session + authoritative checkpoint brief (verified HEAD SHA, branch diff, `Facts found`, prior stop reason/counts, different-action rule) works identically across same and different providers.
- Skills used: `caveman`, `plain-speak`, `token-thrift`, `codebase-design`, `grilling`, `mice-debugging`, `mice-contract-check`, `mice-verification`.

## Acceptance
Prove safe observable activity for three CLI formats, detection of repeated reads without treating them as progress, checkpoint preservation on quiet/stalled/limited workers, and evidence-led restart on both same and different providers. Demonstrate reduced repeated reads and actual measured tokens in a matched comparison, report each provider independently, verify QC, review, merge, and deployed watcher.

## Next
1. Verify the one-shot and loop-reason fixes, isolate the token-budget fixture failure, and rerun changed-file QC. Push the verified source and trial evidence.
2. At 18:01 +0700 Gemini was below the 3% floor at 2% weekly (reset 2026-12-31 01:35 +0700) and Claude was at 0% weekly (reset 2026-12-29 20:00 +0700). Refresh before dispatch. Run Gemini and record its matched evidence, then run Claude. After all three measurements are recorded, open the labeled draft and let AI Watch review and ready it. Follow CI and merge, then verify the running watcher.

## Plan review
- Round 1, codex: CHANGES
  - `save_wip()` trusts the current task file’s ownership table and pushes `HEAD`. Before staging, verify the stopped attempt still owns that lease and branch. If commit or push fails, distinguish local-only work from a verified checkpoint. Test both lease takeover and rejected pushes. [completion.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/completion.py:391)
  - Codex appends to a log reused by the next attempt, and `codex_rollout()` selects the last session ID in it. Until the new attempt prints its ID, old reads can trigger a false stall. Bind activity to the current attempt and test that startup window. [codex_dispatch.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/codex_dispatch.py:140) [jobs.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/jobs.py:163)
  - `build_task_brief()` keeps only the first 450 characters of `Facts found`. This task’s first finding consumes nearly all of that, so the brief drops the later resume evidence. Prioritize the evidence needed for the next action and test that it survives truncation. [handoff_brief.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/handoff_brief.py:130)
  - `tools/limitwatch/` already covers `activity.py` in the subsystem map. Add `check_worker_checkpoints` to the subsystem’s checks so the generated header lists the regression test. [systems.json](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/docs/systems.json:689)
  - Answered in plan above: (1) `save_wip()` verifies branch + lease owner before staging and records `pushed_sha` vs `local_sha`, tested for takeover and rejected push; (2) pre-launch `log_offset`/`err_offset` + `started_at` bind `codex_rollout()` and `activity.py` to current attempt only; (3) `handoff_brief.py` tail-prioritizes `Facts found` and redacts secrets; (4) `docs/systems.json` adds `check_worker_checkpoints` to `ai-watch.checks`.
- Round 2, codex: CHANGES
  - `handoff.py send` writes its own brief before claiming, under the main checkout, then hands AI Watch a job without pre-launch offsets. Route it through the shared post-claim brief and launch bookkeeping, and test from a linked worktree. [handoff.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/handoff.py:867)
  - Pause, provider-off, and budget-fold paths clear ownership before `save_wip()`. A live-owner check there would skip those checkpoints. Verify the stopped attempt before releasing its lease and test that the release and owned edits reach origin together. [completion.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/completion.py:644) · [budget fold](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/completion.py:323)
  - A valid lease still lets `save_wip()` stage someone else’s pre-existing edits in a file listed as owned. Capture the dirty paths before launch and test that an overlapping staged edit survives without being published. [completion.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/completion.py:391)
  - Gemini’s usage reader accepts the sidecar by filename alone. A retry stopped before the wrapper removes the old file can charge the previous attempt again. Bind both Gemini sidecars to the attempt and test a retry stopped before wrapper startup. [jobs.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/jobs.py:251) · [gemini_dispatch.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/gemini_dispatch.py:213)
  - Redacting `_same_error()` misses the quota path. `record_outcome()` copies raw worker output into persisted availability state. Keep the raw text in memory for reset parsing and persist a fixed reason. [failover.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/limitwatch/failover.py:85)
  - Use the same token collector in both trial arms. The current Gemini wrapper writes usage only after the child exits, so a killed baseline round can have no recorded usage and invalidate the savings comparison. [gemini_dispatch.py](/E:/final_proj/MICE/wt_claude-watch-worker-checkpoints/tools/gemini_dispatch.py:153)
Plan decision: gemini - Adopt all 6 Round 2 Codex safeguards (post-claim worktree brief and launch offsets in handoff.py send, pre-release lease check and pre-launch dirty snapshot in save_wip, started_at-bound Gemini sidecars unlinked pre-launch, fixed "usage limit" reason in failover.py, and shared step-usage collector in both trial arms).

## Latest delivery order
- 2026-12-28, user chat: Gemini and Codex matched before/after measurements first. Do not merge or update the running watcher until Claude's matched real trial passes too. Do not add auto-merge or mark ready before the evidence for all three is recorded.
- 2026-12-28, measured in provider transcript: Gemini retry starting at 14:18 made 65 reads, covering 46 distinct paths, 35 previously read, with no new code checkpoint. Usage was 185411 input, 13733 output, and 1876897 cache-read tokens. Resume with Codex from f86d70b5 via managed dispatch when capacity allows. Start by reviewing the 1096-line unfinished activity.py for a smaller correct implementation and by locating the missing integration; preserve the checkpoint and skip rediscovery already in this task.
