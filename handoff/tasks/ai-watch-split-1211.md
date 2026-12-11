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
PR, then pull mice_system and restart AI Watch.

## Facts found
- `claude -p /usage --output-format json` costs 0 and makes no model call. Run it without Git Bash, which rewrites /usage into a path.
- rl-songs-1211 sat 45 min on 2026-12-11: stale gemini_dispatch.py on the task branch passed --effort low with a medium model.

## Done
- split command, burn-rate hand-off, free Claude quota, fast death check, backoff, loop and same-error detection, never-moved stop, wrapper path.
- --changed QC 946 passed, 0 failed; sabotage 10/10 for the new behaviour; real split trial with Claude + Gemini (n = 1).

## Next
1. After merge: git pull --ff-only in mice_system, restart AI Watch from there.
2. Not proven: a real usage limit, a long task, a real looping AI.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| config/ai_agents.json | split/hand-off | committed | --changed 946/0 | this branch |
| config/ai_watch.json | split/hand-off | committed | --changed 946/0 | this branch |
| tools/ai_watch.py | split/hand-off | committed | --changed 946/0 | this branch |
| tools/limitwatch/{agents,burn,completion,lease_dispatch,planner,quota}.py | split/hand-off | committed | --changed 946/0 | this branch |
| qc/checks/check_ai_{completion,failover,watch_lease}.py | split/hand-off | committed | --changed 946/0 | this branch |
| docs/experiments/experiment-records.md | split/hand-off | committed | --changed 946/0 | this branch |
| docs/systems/*.md | split/hand-off | committed | --changed 946/0 | this branch |
| docs/changelog/entries/2026-12-11-ai-watch-split.md | split/hand-off | committed | --changed 946/0 | this branch |

## Blocked
- nothing
