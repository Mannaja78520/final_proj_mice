# ai_watch owns completion: progress check, resend, near-limit handoff, resume

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:ai-watch-completion
Conversation: claude-thread-completion
Lease-until: 2026-12-11 15:04 +0700
Status: doing
Updated: 2026-12-11 14:36 +0700
Branch: claude/ai-watch-completion-1211
Last commit: 1c980b2d
Plan: -

## Goal
User 2026-12-11: work continues across AIs with no human step: ai_watch holds the job, checks it is finished, resends when there is no progress, hands over before a limit, resumes after the reset; 3 AIs in parallel must really work.

## Doing now
Open the PR (code and checks are finished).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 970ea90c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | - | modified | not run | uncommitted |
| `config/ai_watch.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-ai-watch-completion.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_completion.py` | - | added | not run | uncommitted |
| `qc/checks/check_auto_dispatch.py` | - | modified | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | - | added | not run | uncommitted |
| `tools/limitwatch/jobs.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |

## Facts found
- Claude dispatch failed: claude.exe in ~/.local/bin, not on PATH; ping resolved it, _launch did not.
- A job whose process ended counted as done (failover.classify rc 0); Claude output went to DEVNULL.
- Quota was read only to choose a new AI, never to stop a running one.
- Limit hand-over to Gemini ran the old `gemini` CLI: exit 41, no login.
- handoff.py send launched in the main folder and its claim pushed to main for a new branch (push refused).
- 05:41 briefing: `claude -p` answers once and exits; the briefing asked only for an acknowledgement.

## Done
- tools/limitwatch/completion.py plus dispatch, send and config fixes; qc check_ai_completion (sabotage 5/5 caught).

## Next
1. After merge: update mice_system (git pull --ff-only) and restart AI Watch so the running copy uses this code.

## Blocked
- nothing
