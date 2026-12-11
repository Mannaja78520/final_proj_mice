# AI Watch: split long work, burn-rate hand-off, fast restart

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation: projthread
Lease-until: 2026-12-11 15:36 +0700
Status: doing
Updated: 2026-12-11 14:51 +0700
Branch: claude/ai-watch-split-1211
Last commit: -
Plan: -

## Goal
User 2026-12-11: ai_watch splits long work into small tasks (one fresh session each); hand off by burn rate, not a fixed 8%; read quota for free all the time (Claude too); restart a dropped AI within seconds.

## Doing now
Burn-rate hand-off, `claude -p /usage` reader, fast death check with backoff.

## Facts found
- `claude -p /usage --output-format json` costs 0 and makes no model call (turns 0, api_ms 0, 2026-12-11). Run it without Git Bash, which rewrites /usage into a path.
- Watcher pass was every 180 s (config/ai_watch.json poll_seconds).

## Done
- `handoff.py split` + tools/limitwatch/planner.py (check_ai_completion).

## Next
1. QC, sabotage, real test, PR.

## Blocked
- nothing
