# Live status board: one truth for all AIs (git + leases + GitHub CI)

Owner: claude:livebd-1210
Conversation: project thread: finish my final project
Lease-until: 2026-12-10 23:40 +0700
Status: doing
Updated: 2026-12-10 22:55 +0700
Branch: claude/live-board-1210
Last commit: this checkpoint
Plan: -

## Goal
User 2026-12-10: many AIs with different memory must never report stale status. One live command reads every repo,
PR, CI and lease; add a repo with one line; every AI runs it first; work can be sent to any AI (Codex, Gemini, later ones).

## Doing now
Gemini does the part below ("Work for the helper AI"); Claude reviews it.

## Work for the helper AI (only this)
1. New command `python tools/handoff.py send <task> [--tier simple|normal|hard] [--agent ID] [--dry-run]`:
   start the task on the first AI that is free. Reuse, do not copy: `tools/limitwatch/agents.py` AgentRegistry
   (config/ai_agents.json fallback_order, tier_dispatch argv), the pinger / watcher state built in
   `tools/limitwatch/watcher.py` (limit state), and `LeaseDispatcher._claim_and_push` / `_launch`
   in `tools/limitwatch/lease_dispatch.py`. Refuse when the live check says another AI holds a lease
   (`handoff._truth`). `--dry-run` prints the chosen AI and argv, claims and starts nothing.
   Adding an AI must stay one config entry. Print which AI was chosen and why others were skipped.
2. Make `handoff.py board` end with one line per configured AI: `id | free or limited until` from the watcher's
   saved state (read only, no ping, no network; "unknown" when there is no state).
3. New check `qc/checks/check_handoff_live.py` (no network, no real agy/codex: fakes for run/Popen, temp git repos):
   repo list from the configs and `board add/remove`; newest copy wins and a release cancels an older lease;
   two live owners = CLASH; auto-merge label on red CI is flagged; a failed gh call prints the do-NOT-report warning;
   a lease written only on another branch makes `check` answer HANDS_OFF; `send --dry-run` skips a limited AI.
   Prove it with `python tools/sabotage.py --check handoff_live --spec -`.
4. Add new files to docs/systems.json (system `agents`), run `python tools/systems.py build`, then
   `python qc/run_qc.py --changed --quiet` must be green.
Do not edit rule files (CLAUDE.md, AGENTS.md, GEMINI.md, docs/ai_rules, tools/ai_brief.txt). Commit on this branch; do not push.

## File status
Baseline: 6f6dd022

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/handoff_live.py` | new live board | done | run on the PC against GitHub, 6 s | this checkpoint |
| `config/board_repos.json` | repo list | done | same run | this checkpoint |
| `tools/handoff.py` | board live, add/remove, live check/claim | done | same run | this checkpoint |
| `tools/handoff_lease.py` | stored board removed | done | not run | this checkpoint |
| `HANDOFF.md` | stored board replaced by the command | done | not run | this checkpoint |
| `qc/checks/check_handoff_lease.py` | drop put_board case | done | not run | this checkpoint |
| `tools/ai_watch.py` | comment only | done | not run | this checkpoint |

## Facts found
- tools/handoff.py `_truth` = newest copy of a task across branches and checkouts.
- Dispatch already exists: config/ai_agents.json, tools/limitwatch/{agents,pinger,lease_dispatch}.py, `handoff.py queue`.

## Done
- Live board runs on the PC and already lists real problems (red PRs with auto-merge, unpushed branches).

## Next
1. Review the helper's commit, add the rule to docs/ai_rules + build_ai_rules.py, change log, PR.

## Blocked
- nothing
