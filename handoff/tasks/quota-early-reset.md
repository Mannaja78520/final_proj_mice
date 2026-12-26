# Notice an early quota reset and resume waiting work, for every AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Kind: project
Conversation: direct-202612261541
Lease-until: 2026-12-26 16:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-26 15:41 +0700
Branch: claude/quota-early-reset
Tier: hard
Last commit: -
Plan: -

## Goal
User 2026-12-26 (project chat): Codex quota came back before the announced time; is that detected and does work continue? "You said every case was covered."

## Requirements and decisions
- 2026-12-26, user (project chat): detect it and continue the work by itself.
- 2026-12-26, coordinator note: decide from a live quota reading, not the remembered reset time; every AI; cheap and script-based; AI Watch starts with AI work; test a simulated early reset with the watcher not running; list uncovered cases.
- Standing: user 2026-10-29, no start at Windows logon. Keep that; if a case can only be closed by a logon start or scheduled task, write it under Blocked for the user.

## Doing now
Read tools/limitwatch/{quota,pinger,watcher,lease_dispatch}.py, then make a fresh quota reading clear a stale limited mark. Files: tools/limitwatch/, tools/handoff.py, tools/ai_watch.py, their checks under qc/checks/. Checked by simulated tests and QC --changed.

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
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/quota-early-reset.md` | task | done | not run | this checkpoint |

## Facts found
- tools/limitwatch/pinger.py:99 ready() is False while state["limited"] is in the future; 114-116 a known reset waits for unavailable_recheck.
- State file: _out/ai_watch/state.json in the main worktree. 2026-12-26 15:35: codex marked limited until 2026-12-27 04:54 while the live reading shows 5h 86%, week 98%; send --dry-run said "skipped codex: limited".
- AI Watch auto-stopped 00:52 (no lease, no queue) and auto-started 15:35 on a claim.

## Done
- nothing yet

## Next
1. Read the four files, write the failing checks first.

## Blocked
- nothing
