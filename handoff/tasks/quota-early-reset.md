# Notice an early quota reset and resume waiting work, for every AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Left: GitHub QC, independent review, and squash merge of PR #744
ETA-why: Changed QC passed; AI Watch starts review after this managed writer exits and GitHub QC passes
Queue-reason: wake
Late: missed 2026-12-26 17:15-18:15: Resumed after the computer move. CI and independent review timing is unknown.
ETA: unknown
Queue: auto
Kind: project
Conversation: auto-20261229200038
Lease-until: 2026-12-29 20:45 +0700
Status: doing
Waiting-for:
Updated: 2026-12-29 20:00 +0700
Branch: claude/quota-early-reset
Tier: architect
Last commit: 5edc88fa
Plan: -

## Goal
User 2026-12-26 (project chat): Codex quota came back before the announced time; is that detected and does work continue? "You said every case was covered."

## Requirements and decisions
- 2026-12-26, user (project chat): detect it and continue the work by itself.
- 2026-12-26, coordinator note: decide from a live quota reading, not the remembered reset time; every AI; cheap and script-based; AI Watch starts with AI work; test a simulated early reset with the watcher not running; list uncovered cases.
- Standing: user 2026-10-29, no start at Windows logon. Keep that; if a case can only be closed by a logon start or scheduled task, write it under Blocked for the user.
- 2026-12-27, user (resume brief): keep PR #744 a draft with `auto-merge` while AI Watch obtains final independent review and marks it ready. Keep the scope and no-logon-start decision.
- 2026-12-27, Gemini diff review and Codex fix: after saved Codex recovery, refresh old rollout readings through app-server. During an outage, a superseded rollout yields unknown quota and the existing conservative capacity. A newer exhausted rollout remains actionable.

## Doing now

- 2026-12-29 20:15 +0700, claude: fixed the 18:01 gemini review finding in `tools/limitwatch/pinger.py` with a regression in `qc/checks/check_auto_dispatch.py`. Run changed QC with Windows temp, push, keep PR #744 draft for AI Watch review. Skills: token-thrift.

## Plan and ownership
1. state["limited"] and state["availability"] are cleared when a reading taken after the mark shows every window above min_left_percent. An old reading must not clear it.
2. When no AI has run since the mark, the reading is old: get a live one without spending model tokens (try codex app-server account/rateLimits/read, unverified; claude /usage and agy usage are already live). Fall back to the existing ping on a sensible interval (unavailable_recheck_seconds is 21600 today, too slow).
3. handoff.py send, queue, claim and board use the same rule, so they work with the watcher off.
4. The watcher stays on while work waits for a limited AI. A read-only dispatch that hit a limit is queued or reported, not dropped (events.log 2026-12-26 00:18:28).
5. List every other case where waiting work is not resumed (reboot, sleep, killed process, unknown owner).
- Review fix ownership: `tools/limitwatch/quota.py`, `tools/limitwatch/watcher.py`, `tools/handoff.py`, `tools/handoff_live.py`, `qc/checks/check_ai_failover.py`, `qc/checks/check_auto_dispatch.py`, this task and its changelog.
- 02:33 review: keep the receipt and read ordering fix together in the same PR. Own `tools/limitwatch/pinger.py`, `tools/limitwatch/completion.py` and `qc/checks/check_auto_dispatch.py`. Reuse the existing reader and snapshot check. No provider calls in the regression.
- Not yours: config/ai_agents.json codex ping argv (task codex-ping-tokens). No face, camera, voice or local-summary files.

## Acceptance
- A check simulates: limit mark with a future reset, fresh reading with quota left, watcher not running: the AI is used again and waiting work is dispatched. A second check: old reading keeps the mark. Both fail without the fix.
- Same behaviour for claude, codex, gemini, claude_agy.
- A stopped-watcher send receipt survives the first dispatch pass when Codex RPC fails over to a 0% rollout older than the receipt. The worker stays tracked, the old quota is replaced for the whole pass, and newer exhaustion remains valid.
- QC --changed green, change-log entry, other-vendor review, PR merged.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7ed78127

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | configure quota probe and fallback cadence | modified | changed QC and GitHub full QC at `67e6643d` | ee9b03ee |
| `docs/CHANGELOG.md` | generated change log | modified | regenerated, changed QC passed | d6e04f23 |
| `docs/changelog/entries/2026-12-26-quota-early-reset.md` | log the refresh after send-receipt adoption | added | changed QC passed | d6e04f23 |
| `handoff/tasks/quota-early-reset.md` | record verified patch, live ownership and delivery gates | added | scope and task size checked | this checkpoint |
| `qc/checks/check_ai_completion.py` | isolate the PC's heavy-worker slot in fake completion scenarios | modified | changed QC passed | 035d09b7 |
| `qc/checks/check_ai_failover.py` | verify cold send and board, rollout and RPC precedence, receipt and watcher liveness | modified | changed QC and merged-base focused QC passed | ce56580a |
| `qc/checks/check_ai_watch.py` | verify interrupted read-only request report | modified | changed QC and GitHub full QC at `67e6643d` | ee9b03ee |
| `qc/checks/check_ai_watch_lease.py` | verify watcher recovery and fallback cadence | modified | changed QC and GitHub full QC at `67e6643d` | 3dce0a8d |
| `qc/checks/check_auto_dispatch.py` | retain upstream fixture isolation and cover receipt adoption after a timed-out ping | modified | 65 focused assertions, 5 reproduce without the fix | 035d09b7 |
| `qc/checks/check_handoff_live.py` | keep the saved-state board fixture offline | modified | changed QC and GitHub full QC at `67e6643d` | 12c906b2 |
| `tools/handoff.py` | use saved quota recovery during send | modified | focused QC passed | ce56580a |
| `tools/handoff_live.py` | use saved quota recovery for board status | modified | focused QC passed | ce56580a |
| `tools/limitwatch/burn.py` | identify the windows that are running out | modified | changed QC and GitHub full QC at `67e6643d` | 3dce0a8d |
| `tools/limitwatch/completion.py` | refresh this pass's quota after adopting sender proof and before job checks | modified | focused regression, sabotage and changed QC passed | d6e04f23 |
| `tools/limitwatch/failover.py` | record limit observation time | modified | changed QC and GitHub full QC at `67e6643d` | ee9b03ee |
| `tools/limitwatch/one_shot.py` | keep the exact forecast windows in one-shot rounds | modified | changed QC and GitHub full QC at `67e6643d` | 3dce0a8d |
| `tools/limitwatch/pinger.py` | preserve the initial low-quota reset and prevent cached exhaustion from invalidating a receipt | modified | isolated A/B: draft 80 passed, 1 failed, candidate 81 passed, 0 failed. Changed QC: 2,957 passed, 0 failed. | 5edc88fa |
| `tools/limitwatch/quota.py` | refresh missing, old or exhausted Codex rollouts and honor newer successful evidence | modified | focused QC passed | ce56580a |
| `tools/limitwatch/watcher.py` | reconcile limits and share recovery records with the watcher quota reader | modified | focused QC passed | ce56580a |

## Facts found
- tools/limitwatch/pinger.py:99 ready() is False while state["limited"] is in the future; 114-116 a known reset waits for unavailable_recheck.
- State file: _out/ai_watch/state.json in the main worktree. 2026-12-26 15:35: codex marked limited until 2026-12-27 04:54 while the live reading shows 5h 86%, week 98%; send --dry-run said "skipped codex: limited".
- AI Watch auto-stopped 00:52 (no lease, no queue) and auto-started 15:35 on a claim.
- `account/rateLimits/read` worked on the installed Codex CLI after initializing app-server over stdio. It returned both primary and secondary windows without creating a model turn.
- `claim` protects ownership, `queue` records authorized work, and both ensure AI Watch starts. `send` makes the immediate provider selection and `board` reads the same availability state.

## Done
- 16:30 +0700: isolated changed QC passed 2,895 and failed 6 in 670.8s with temp under `.local/ai-scratch`. At 16:43 all 6 passed with Windows temp. That run had 2,956 passes and one camera health timeout in 620.9s. Isolated camera health passed 12/12 in 16.3s. At 17:09 a rerun timed out building assets. The next timed out after passing completion (78), failover (144), watcher leases (64) and dispatch (65). At 17:45, isolated `--changed --quiet --again --jobs 2` on the exact `5edc88fa` source and Windows temp passed 2,957 assertions in 1,345.3s. Direct-worker gate passed 38/38, dispatch 65/65, failover 144/144 and camera health 12/12.
- 02:37: first regression run stopped before the new case (40 passed, 7 failed in 56.8s). The fake dispatcher consulted the PC's real heavy Codex slot, which is held by this managed job. Isolate the slot in this fixture and rerun against unpatched code.
- Isolated regression on unpatched source: 61 passed, 2 failed in 0.47s. The watcher accepted the receipt and cleared the saved limit, but applied the pre-adoption 0% sample and attempted to stop the worker once.
- Fixed source passed all 63 dispatch assertions in 0.40s. The same quota map now reaches burn tracking, running job checks and later admission with the old 0% sample replaced by unknown.
- `tools/sabotage.py --check auto_dispatch` caught both failures when the quota refresh was disabled and passed after restoration (1 of 1). The first wrapper attempt passed the spec on stdin, which the waiter drops. Using a temporary spec file fixed that invocation.
- Changed QC on `d6e04f23`: 2,771 passed, 4 failed in 464.8s. Three completion scenarios selected a fallback because the real heavy Codex slot was occupied. The motion system map matched the new dispatch assertion's wording. The first preflight command also hit PowerShell's native quoting before QC started, then the stdin version confirmed Windows temp. QC reported an OpenVINO GPU plugin warning and two Python escape warnings.
- Isolated heavy-slot admission in the completion fixture and renamed the matching assertion. `python tools/systems.py verify` passed and all eight pre-QC web files were byte-identical.
- Changed QC on `035d09b7`: 2,775 passed, 0 failed in 463.9s (`qc/last_run.log`). Warnings covered a media fixture, isolated rules-age notices, Python escape syntax, an empty worked-memory fixture and an unavailable OpenVINO GPU plugin. All eight unrelated web files still matched their pre-QC bytes. Quota recovery and the RPC outage were simulated.
- Claimed on `claude/quota-early-reset` and checked live Codex app-server. The worktree board reported Codex free from the read-only quota RPC despite the saved future deadline.
- Claude reviews found stale-hit reporting, partial Antigravity data, forecast holds, stale launch receipts after a newer live denial, and overly frequent retries after a missing CLI. Fixed each case. Final review pending.
- Smoke check passed stale/fresh samples for all four providers. `compileall`, change-log validation and whitespace checks passed. Comparison with origin/main confirmed the Codex ping command is identical and no excluded paths have tracked changes.
- Local regression, sabotage and changed QC are queued behind the machine QC lock. The holder reported available memory below its 6 GB threshold. Push the scoped checkpoint and run the same code on GitHub while the local queue waits.
- First GitHub full QC run 51925709138 found plan-path coverage, a watcher idle fixture without a pinger, and a Codex slot already occupied by a preceding fixture. Listed the paths and fixed both fixture interactions. Also verified forecast refill, repeat-limit backoff, and model-only Claude exhaustion in an isolated smoke test.
- Second GitHub full QC run 51926422180 on 6c70eed4: 1 failure of 2622, the missing plan review by another AI. Plan review round 1 (gemini) led to the `_blocked_at()` fix and four-provider tests. Local ai_watch_lease, ai_failover and auto_dispatch: 238 passed.
- 2026-12-27: resumed after the explicit 16:45 pause for the computer move. `check` confirmed the managed Codex lease at `ca2e4adc`. AI Watch is running, with tracked job evidence. Quick QC 51985542604 failed because the new dispatch test comment matched the motion PASS name in the system map. Preserved earlier results and the generated web files in the worktree.
- Both isolated sabotage checks caught rejection of fresh quota and acceptance of stale quota at `77e1e1da`, for queued dispatch and stopped-watcher send. Restored versions passed. Live Codex app-server reported both windows at 00:59 +0700 without a model turn. At 17:21, the focused pinger and receipt checks reproduced the exact GitHub failure on draft `a5bfd970` (80 passed, 1 failed in 21.42s) and passed with the preserved patch (81 passed in 22.33s). GitHub shard 6 had 2,175 passes and that one failure in 103.1s, as it did on `baeb7ed0` in 98.5s.
- Changed QC at `3dce0a8d`: 2,675 passed, 7 failed. Quota and completion checks passed. The saved-state board fixture used the live quota reader, and token-budget fixtures inherited a `.local` temp path that the progress check intentionally excludes. The fake Codex dispatch also timed out under the first run. Rerun in the normal Windows temp directory after stubbing the board fixture.
- Main advanced to `22230eda` through PR #742 while local QC waited. Integrated it by retaining both imports in `completion.py`: the upstream heavy-slot deferral and this task's quota marking. Rerun QC on the combined tree.
- 2026-12-27: combined source `67e6643d` passed local `python qc/run_qc.py --changed --quiet --jobs 2` with **2,740 passed, 0 failed**. The saved-state board, token-budget and fake Codex dispatch checks all passed with the corrected fixture and standard Windows temp data. GitHub `quick-qc` and [full-qc 51988713950](https://github.com/Mannaja78520/final_proj_mice/actions/runs/51988713950) passed on the same source. PR #744 is still draft with `auto-merge`. No controlled live resets were triggered.
- 2026-12-27 01:32 +0700: fetched both branches and reconciled the live Codex lease at `dd255568`. Only this handoff changed since `67e6643d`. GitHub quick QC passed at `dd255568` and [full QC 51990163363](https://github.com/Mannaja78520/final_proj_mice/actions/runs/51990163363) was running. AI Watch tracked this writer as a live hard-tier job. Existing generated web edits are outside this task's ownership.
- 2026-12-27 review fix: before the patch, the disk fixture returned 0% after cache expiry and prevented dispatch. Focused `ai_failover auto_dispatch ai_watch_lease handoff_live ai_completion` passed 392 assertions after the fix, including cold send, current worker continuity, RPC outage and a newer exhaustion reading.
- 2026-12-27 01:51 +0700: live Codex app-server reported both windows without a model turn. First sabotage caught missing refresh. The outage sabotage passed silently because the fake stop had no observable effect, so the test now asserts the outage reading and records every stop request without accessing a real PID.
- Both revised sabotages were caught and the restored check passed. Two changed QC runs on `a2599542` reported 2,697 passed and 7 failed. The fake Codex launch found the real task lease, and token-budget fixtures under `.local` were excluded from progress. Python resolves `TMPDIR` before `TEMP` and `TMP`, so the second run still used the repo temp. The next run asserts that Python selects the Windows temp directory before starting QC.
- Verified changed QC on `a2599542` with Windows temp selected by Python: 2,759 passed, 0 failed in 453.3s. Fake dispatch passed 50 assertions and token-budget checks passed 38. Main advanced to `e194839e` during QC. Refreshed rules and confirmed the only merge conflict is `docs/CHANGELOG.md`.
- Merged `e194839e` at `27555824` and regenerated the changelog from both sets of entries. Generated rules and changelog validation passed. Focused quota, dispatch, token-budget and changelog QC on the combined tree passed 301 assertions in 77.7s. The full suite on the new head remains a GitHub gate. No controlled live quota reset was triggered.

## Next
1. AI Watch follows draft PR #744 with `auto-merge` and starts independent review once the managed writer exits and the GitHub checks pass. Leave the PR draft for AI Watch.
2. Verify both GitHub QC gates for the released head and confirm the squash merge. Archive the result and clear the `stall-cases` dependency once merge is evidenced.

## Blocked
- Shutdown, reboot, an explicit stop or a killed watcher can leave work waiting until AI Watch starts again. No quota polls execute during sleep.
- Task pause, unknown owner process, an unavailable board or remote, and unmerged dependencies continue to block automatic dispatch. Read-only questions without task identity are reported for retry.

## Plan review
- Round 1, gemini: CHANGES
  - 1. [quota.py:328-330](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/quota.py#L328-L330) + [pinger.py:132](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L132): `_read_agy()` hardcodes `complete = {"5h", "week"}`, but `claude_agy` (`Claude and GPT models`) only reports `"weekly"` ([check_ai_failover.py:114-116](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_ai_failover.py#L114-L116)), so `reconcile_quota()` always rejects `claude_agy` (`board`/`send` never recover it; `pinger.tick()` falls back to 15m pings); configure expected windows per agent in [ai_agents.json](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/config/ai_agents.json).
  - 2. [watcher.py:224-266](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/watcher.py#L224-L266): in `on_hit()`, `last_ok > hit.written_at` skips `mark_limit` but still falls through to log `LIMIT`/`READ_ONLY_LIMIT`, run `_handoff()`, or queue a `resume` job for an already-recovered hit; return early when `last_ok and last_ok > hit.written_at`.
  - 3. [pinger.py:139-141](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L139-L141) + [pinger.py:309-316](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L309-L316): `_unclear()` sets `availability` unavailable without updating `limit_observed_at`, and `reconcile_quota()` ignores `rec["last_ping"]` while an expired key stays in `state["limited"]`, letting a pre-`last_ping` reading clear the newer block; call `mark_limit()` in `_unclear()` or take the newer of active `limit_observed_at` and unavailable `last_ping`.
  - 4. [check_ai_failover.py:740-800](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_ai_failover.py#L740-L800) + [check_ai_watch_lease.py:194-233](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_ai_watch_lease.py#L194-L233): `RealQuota` bypasses `QuotaReader` (hiding #1), `OldQuota` and stopped-watcher `send` only test `codex`, and no test verifies `Watcher.tick()`/`auto_dispatch()` dispatches waiting work (`Queue: auto` or `auto_jobs`) on fresh quota and keeps it waiting on stale quota across all 4 providers.
  - Answer 1 (rejected, evidence): on 2026-12-26 16:31 the real `QuotaReader` returned claude_agy week 0% and 5h 100%, `complete=True`. The weekly-only text is a test fixture. A partial answer stays unproven on purpose and falls back to the 15-minute ping, so recovery still happens.
  - Answer 2 (rejected): an early return would drop the interrupted session's unfinished work. With the dispatcher on, `_fire_due` already turns session resumes into SKIP and board dispatch picks the work, so no double start follows. A read-only question must still be reported after recovery.
  - Answer 3 (accepted, fixed): `AgentPinger._blocked_at()` takes the newest confirmed denial; `reconcile_quota()` and `limit_snapshot()` both use it. Tests in `check_ai_watch_lease.py` cover the old reading and the old launch receipt.
  - Answer 4 (accepted, fixed): `check_auto_dispatch.py` runs `pinger.tick()` plus `auto_dispatch()` for all four AIs, stale reading waits and fresh reading starts the task. `check_ai_failover.py` runs `send` stale and fresh for all four with no watcher. `check_ai_failover.py` also reads through the real `QuotaReader` separately.
- Round 2, gemini: CHANGES
  - 1. [pinger.py:72-73](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L72-L73) + [pinger.py:162-166](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L162-L166) + [pinger.py:229](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L229): `mark_limit(..., predicted=...)` records every active bucket with `reset_at is None` (e.g. an untouched 100% `week` window or a Claude `/usage` line without a reset time), so `remaining.get(window, 0) <= left` stays true even after the depleting window refills (100% can never increase) and `tick()` skips the fallback ping; record only the bucket(s) flagged by `BurnRate.runs_out()`.
  - 2. [pinger.py:157-159](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L157-L159) + [pinger.py:218-228](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L218-L228): after a contradicted recovery (`previous`), each watcher tick seeing live 0%/blocked calls `mark_limit(..., now)`, sliding `limit_observed_at` forward inside `[previous, previous + backoff)` and stretching `now < marked + backoff` up to ~2x `unavailable_recheck` (~30m); keep the contradiction backoff anchored instead of advancing it on every live-exhaustion poll.
  - 3. [watcher.py:134-155](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/watcher.py#L134-L155) + [pinger.py:293-297](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L293-L297): `has_active_work()` checks `state["limited"]` and `last_quota_recovery` but ignores `availability[owner]["unavailable_until"]` (set by `_unclear()` without writing `state["limited"]`), so AI Watch can auto-stop while a stopped owner's task waits on a quota-limited AI; include non-`NOT_FOUND` `unavailable_until` in `limit_times`.
  - 4. [check_ai_failover.py:783-795](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_ai_failover.py#L783-L795): `if inbox_item.is_file():` silently skips all three recovery-receipt checks if the inbox file is missing; assert `t.ok(inbox_item.is_file(), ...)` first, and add a regression check for a predicted hold alongside an untouched `reset_at=None` window.

Plan decision: Codex accepted all four second-round findings. Forecast only the windows BurnRate identifies, anchor backoff at the first denial while tracking the latest separately, keep the watcher on for availability records that confirm quota exhaustion, and require the stopped-watcher receipt in QC. The code still requires independent review on PR #744.

## Follow-up review
By gemini, 2026-12-27 03:10 +0700. Fix each one, or write here why it is wrong.
- [tools/limitwatch/pinger.py:296-304](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L296-L304) + [tools/limitwatch/watcher.py:201-207](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/watcher.py#L201-L207): `_unclear()` marks an agent `"unavailable"` with `last_ping = now` from any low `status == "ok"` quota without checking freshness or `quota.live`, so when a `handoff.py send` recovery runs >= `unavailable_recheck` (15m) after a limit mark and the watcher's first `_tick()` hits a Codex outage (RPC falls back to the pre-recovery `0%` rollout and the fallback ping times out/fails unclearly), `pinger.tick()` runs before `auto_dispatch()`/`adopt()`, stamps `last_ping = now` from the stale non-live rollout, advances `_blocked_at()`/`limit_snapshot()`, causes `adopt_recovery()` to reject the valid receipt, leaves `quotas["codex"]` at `0%`, and kills the newly launched worker — in `_unclear()` compute `age` against `max_age_minutes` before the `low` branch and require a fresh reading (`age is not None and 0 <= age <= limit`) plus `quota.live and quota.observed_at == now` when `self.has_limit(agent_id, now)` is already true (otherwise fall through to `"unknown"` so `state["limited"]` and `_blocked_at()` stay intact), and add a regression in [qc/checks/check_auto_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_auto_dispatch.py) or [qc/checks/check_ai_watch_lease.py](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_ai_watch_lease.py) running `pinger.tick()` (with an unclear/timed-out ping >= 15m after the mark during a Codex RPC outage) before `auto_dispatch()` adopts the `send` receipt.
VERDICT: CHANGES
Resolution (Codex, 2026-12-29): integrated origin/main at 7ed78127. Its heavy-slot fixture and both branches' quota assertions are retained. Extended the receipt fixture to run the timed-out pinger first. Before the fix, auto_dispatch reported 60 passed and 5 failed in 67.3s, including one attempted stop of the new worker. After the fix the focused auto_dispatch check passed 65 assertions in 0.8s. Changed QC and independent review follow.

## Tried
- Tried 2026-12-29 16:32:06 codex:ai-watch (hard): Run changed QC with the managed worker temporary directory - failed: Fake launch timed out and token-budget checks lost progress: Python resolved TMPDIR to the excluded .local/ai-scratch directory
- Tried 2026-12-29 20:11 claude (architect): intentional sabotage of the review fix. QC recorded the expected red auto_dispatch run; it is not a failed approach.

## Review findings
By gemini, 2026-12-29 18:01 +0700. Fix each one, or write here why it is wrong.

- [tools/limitwatch/pinger.py:123-131](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L123-L131) + [tools/limitwatch/pinger.py:191-193](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L191-L193) + [tools/limitwatch/pinger.py:319-330](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/tools/limitwatch/pinger.py#L319-L330): `_unclear()` marks an agent `"unavailable"` from low quota without calling `mark_limit()`, so when a later fallback ping times out during a Codex RPC outage (or any provider outage), `_unclear()` overwrites `availability[agent]` to `"unknown"` with `last_ping = now` while `state["limited"]` has no future entry — this flips `has_limit()` to `False` (disabling future `reconcile_quota()`/`read_live()` early recovery and letting `watcher.has_active_work()` auto-stop) and mutates `_blocked_at()`/`limit_snapshot()`, causing `adopt_recovery()` to reject a valid `send` recovery receipt and `completion._check_running()` to stop the newly launched worker on the stale `0%` rollout; fix by calling `mark_limit(self.state, agent_id, until, now)` when `_unclear()` returns `"unavailable"` (keeping predicted holds intact), using the active non-`NOT_FOUND` `unavailable_until` as the fallback deadline in `limit_snapshot()`, preserving any existing availability-only `"unavailable"` `(unavailable_until, last_ping)` into `mark_limit()` before `_unclear()` returns `"unknown"` while `already_limited` is true, and adding a regression case for an `_unclear()`-created limit in [qc/checks/check_auto_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/quota-early-reset/qc/checks/check_auto_dispatch.py).

VERDICT: CHANGES

Resolution (claude, 2026-12-29 20:15 +0700): accepted, fixed.
- `_unclear()` saves a low-quota denial with `mark_limit()` and the latest active deadline. Under a predicted hold it only updates `limit_observed_at`, so forecast windows stay intact.
- When `_unclear()` returns `unknown` while a denial exists only in `availability` (older state file), the denial moves to the mark with its own `_blocked_at()` time first. `has_limit()`, `_blocked_at()` and the receipt snapshot stay unchanged.
- `limit_snapshot()` takes the latest of the mark deadline and a non-`NOT_FOUND` availability deadline, through the new `_deadlines()` helper. Sender and watcher use the same code, so receipts still match.
- Regression in `check_auto_dispatch.py`, two origins (unclear ping, availability-only state): timed-out ping during the RPC outage, then receipt adoption. Unpatched: 74 passed, 6 failed, one attempted stop of the sent worker. Patched: 81 passed. Sabotage of each half fails its own assertions (1 and 3 failures). Restored: 81 passed.
- Not covered: a send receipt written by the older code before this deploy differs only when the availability deadline is later than the mark or the mark is missing. Such a receipt is rejected once, which is the behaviour before this fix. Not tested.

