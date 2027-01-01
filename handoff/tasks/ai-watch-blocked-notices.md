# Surface blocked tasks and show consistent provider readiness

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
ETA: unknown
Left: Replay person gates, align provider output, verify and land draft PR
ETA-why: Cross-path behavior and independent review duration are not measured
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270101120657
Lease-until: 2027-01-01 13:27 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:42 +0700
Branch: claude/ai-watch-blocked-notices
Last commit: b23f33b9
Plan: A53-7

## Goal
Surface blocked tasks and show consistent provider readiness.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Send each actual person blocker through an existing authorized local board/chat notification surface with task link, concrete decision, blocked step and evidence. Deduplicate and never resend a writer on a still-unresolved person gate. Other eligible and independent tasks continue. Eliminate contradictory readiness by reporting quota recovery, enabled state, active slots and task fit separately. Use already-authorized access; do not bypass safety or approval checks.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Plan
1. Replay an explicit person gate in the tracked exit, waiting/backoff, open PR and lost-owner paths. Preserve managed review and merge reconciliation for normal PRs.
2. Use task metadata to stop writers and publish a single redacted, actionable notice on the existing local board and AI Watch events. Separate provider switch, quota, weighted load, and tier fit using dispatcher data.
3. Prove the failed behavior and fix in isolated fixtures. Run changed QC. Open a draft labeled auto-merge for AI Watch review and verify delivery.

## Facts found
- Live lease codex/auto-20270101120657; fetched task branch matches 01e37b75, rule generation clean. Correct remote branch includes claude/ prefix.
- Local events.log 2027-01-01 10:57–11:15 shows one REASSIGN and four RESEND launches of tech-room-1224 before 5afc3f94 recorded the person gate. Its old merge/reopened interpretation is separate from holding a recorded gate.
- completion._check_ended diverts open PRs before its late Status-only test. _start_next may requeue a waiting writer; final claim can also bypass verdict on forced reassignment. Lost owner alone cannot prove a person gate.
- Claude plan review (configured architect tier, 2027-01-01) confirmed the above exit path and advised distinguishing person from idle/hardware waits. Local response: .local/ai_watch/briefs/blocked-notices-plan-review.txt. Provider status still requires local verification.
- handoff_live.ai_statuses says free using pinger state alone. AI Watch status prints old availability; dispatch also checks current quota, failover, measured burn, active load and tier fit.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d6f3aeea

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Generated changelog | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-01-ai-watch-blocked-notices.md` | Internal changelog | added | not run | uncommitted |
| `qc/checks/check_ai_completion.py` | Gate replay and event delivery | modified | not run | uncommitted |
| `qc/checks/check_ai_failover.py` | Quota recovery and capacity output regression | modified | not run | uncommitted |
| `qc/checks/check_handoff_live.py` | Board gates and stale lease status | modified | not run | uncommitted |
| `tools/ai_watch.py` | Common provider output and local events | modified | not run | uncommitted |
| `tools/handoff_lease.py` | Shared wait metadata and safe notice text | modified | not run | uncommitted |
| `tools/handoff_live.py` | Live board notices and common provider status | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | Hold gates before exits, wakes and PR repairs | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Wait guards, notice deduplication and slot accounting | modified | not run | uncommitted |
| `tools/limitwatch/review_gate.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |

## Next
1. Write isolated regression cases and run them against the current source before applying the fix.

## Status check
- 2027-01-01 12:35 +0700 (codex): status query failed: Command '['codex', 'exec', '--skip-git-repo-check', '-m', 'gpt-6-luna', '-c', 'model_reasoning_effort=low', 'resume', 'auto-20270101120657', 'Status check on ai-watch-blocked-notices: what step are you on, any blocker,
