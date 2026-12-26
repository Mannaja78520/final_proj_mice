# Notice an early quota reset and resume waiting work, for every AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:ai-watch
Queue: auto
Kind: project
Conversation: claude dispatch
Lease-until: 2026-12-26 17:03 +0700
Status: doing
Waiting-for:
Updated: 2026-12-26 16:18 +0700
Branch: claude/quota-early-reset
Tier: hard
Last commit: 0e1269bf
Plan: -

## Goal
User 2026-12-26 (project chat): Codex quota came back before the announced time; is that detected and does work continue? "You said every case was covered."

## Requirements and decisions
- 2026-12-26, user (project chat): detect it and continue the work by itself.
- 2026-12-26, coordinator note: decide from a live quota reading, not the remembered reset time; every AI; cheap and script-based; AI Watch starts with AI work; test a simulated early reset with the watcher not running; list uncovered cases.
- Standing: user 2026-10-29, no start at Windows logon. Keep that; if a case can only be closed by a logon start or scheduled task, write it under Blocked for the user.

## Doing now
Run regression checks, sabotage both timestamp outcomes and get independent review on the final code. Skills used: mice-debugging, mice-contract-check, mice-verification and token-thrift.
- `config/ai_agents.json`, `tools/limitwatch/quota.py` and `tools/limitwatch/pinger.py`: read current quota, validate recovery and bound fallback. Check with fake quota windows and a real read-only Codex probe.
- `tools/handoff.py`, `tools/handoff_live.py`, `tools/limitwatch/watcher.py`, `tools/limitwatch/failover.py`, `tools/limitwatch/completion.py` and `tools/limitwatch/one_shot.py`: share recovery across send, board and watcher, with lease, forecast and retry protections. Check watcher-off send and managed waiting work with simulated processes.
- `qc/checks/check_ai_failover.py`, `qc/checks/check_ai_watch.py`, `qc/checks/check_ai_watch_lease.py`: regression checks for timestamps, limits, retry, stopped-watcher dispatch and read-only reporting. Run sabotage and changed QC.

## Plan and ownership
1. state["limited"] and state["availability"] are cleared when a reading taken after the mark shows every window above min_left_percent. An old reading must not clear it.
2. When no AI has run since the mark, the reading is old: get a live one without spending model tokens (try codex app-server account/rateLimits/read, unverified; claude /usage and agy usage are already live). Fall back to the existing ping on a sensible interval (unavailable_recheck_seconds is 21600 today, too slow).
3. handoff.py send, queue, claim and board use the same rule, so they work with the watcher off.
4. The watcher stays on while work waits for a limited AI. A read-only dispatch that hit a limit is queued or reported, not dropped (events.log 2026-12-26 00:18:28).
5. List every other case where waiting work is not resumed (reboot, sleep, killed process, unknown owner).
- Not yours: config/ai_agents.json codex ping argv (task codex-ping-tokens). No face, camera, voice or local-summary files.

## Acceptance
- A check simulates: limit mark with a future reset, fresh reading with quota left, watcher not running: the AI is used again and waiting work is dispatched. A second check: old reading keeps the mark. Both fail without the fix.
- Same behaviour for claude, codex, gemini, claude_agy.
- QC --changed green, change-log entry, other-vendor review, PR merged.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | configure quota probe and fallback cadence | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | generated change log | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-26-quota-early-reset.md` | log the fix | added | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | stopped-watcher dispatch and board regression | modified | not run | uncommitted |
| `qc/checks/check_ai_watch.py` | verify interrupted read-only request report | modified | not run | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | verify watcher recovery and fallback cadence | modified | not run | uncommitted |
| `tools/handoff.py` | use quota recovery during send | modified | not run | uncommitted |
| `tools/handoff_live.py` | show recovered provider in board | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | adopt sender proof and distinguish predicted holds | modified | not run | uncommitted |
| `tools/limitwatch/failover.py` | record limit observation time | modified | not run | uncommitted |
| `tools/limitwatch/one_shot.py` | preserve predicted holds | modified | not run | uncommitted |
| `tools/limitwatch/pinger.py` | validate quota evidence against limit time | modified | not run | uncommitted |
| `tools/limitwatch/quota.py` | read live Codex quota without a model turn | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | reconcile limits before dispatch, report read-only quota failures | modified | not run | uncommitted |

## Facts found
- tools/limitwatch/pinger.py:99 ready() is False while state["limited"] is in the future; 114-116 a known reset waits for unavailable_recheck.
- State file: _out/ai_watch/state.json in the main worktree. 2026-12-26 15:35: codex marked limited until 2026-12-27 04:54 while the live reading shows 5h 86%, week 98%; send --dry-run said "skipped codex: limited".
- AI Watch auto-stopped 00:52 (no lease, no queue) and auto-started 15:35 on a claim.
- `account/rateLimits/read` worked on the installed Codex CLI after initializing app-server over stdio. It returned both primary and secondary windows without creating a model turn.
- `claim` protects ownership, `queue` records authorized work, and both ensure AI Watch starts. `send` makes the immediate provider selection and `board` reads the same availability state.

## Done
- Claimed on `claude/quota-early-reset` and checked live Codex app-server. The worktree board reported Codex free from the read-only quota RPC despite the saved future deadline.
- Claude reviews found stale-hit reporting, partial Antigravity data, forecast holds, stale launch receipts after a newer live denial, and overly frequent retries after a missing CLI. Fixed each case. Final review pending.
- Smoke check passed stale/fresh samples for all four providers. `compileall`, change-log validation and whitespace checks passed. Comparison with origin/main confirmed the Codex ping command is identical and no excluded paths have tracked changes.
- Local regression, sabotage and changed QC are queued behind the machine QC lock. The holder reported available memory below its 6 GB threshold. Push the scoped checkpoint and run the same code on GitHub while the local queue waits.
- First GitHub full QC run 51925709138 found plan-path coverage, a watcher idle fixture without a pinger, and a Codex slot already occupied by a preceding fixture. Listed the paths and fixed both fixture interactions. Also verified forecast refill, repeat-limit backoff, and model-only Claude exhaustion in an isolated smoke test.

## Next
1. Verify the regression with and without recovery, run changed QC, then open the draft PR and follow both GitHub gates to merge.

## Blocked
- Shutdown, reboot, an explicit stop or a killed watcher can leave work waiting until AI Watch starts again. No quota polls execute during sleep.
- Task pause, unknown owner process, an unavailable board or remote, and unmerged dependencies continue to block automatic dispatch. Read-only questions without task identity are reported for retry.
