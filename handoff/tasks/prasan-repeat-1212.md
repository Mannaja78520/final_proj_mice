# Stop repeated blocked task handoffs and questions

Owner: gemini:ai-watch
Last commit: ef9662e3
Updated: 2026-12-12 09:52 +0700
Conversation: agy dispatch
Lease-until: 2026-12-12 10:37 +0700
Status: doing
Branch: codex/prasan-repeat-1212

## Goal
Stop repeated confirmation prompts and redispatch of tasks awaiting a person. User approved phase 2b with compatibility and phase 3 when the machine is idle.

## Doing now
Fix blocked task handoffs and preserve a waiting reason across release; cover dispatch and handoff regressions. User approved phase 2b rename and phase 3 when machine is free; do not interfere with its live lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-stop-blocked-handoffs.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_watch.py` | - | modified | not run | uncommitted |
| `tools/handoff_lease.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/brief.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |

## Facts found
- tools/handoff_lease.py release resets Status to doing; ai-watch brief.find_tasks selects blocked tasks from transcripts and brief.open_tasks excludes only done.
- User wants waiting reasons including person versus work that can continue.
- ai-watch events repeatedly dispatch mice-ids-1210 despite BLOCKED events.
- 2026-12-12: user approved 2b including GPT, Gemini, Claude, and phase 3 when the machine is idle.

## Done
- AI-watch fix in progress: changed QC 890/0; sabotage 3/3 caught (repeat restored green).
- Prasan separate checkout codex/prasan-wait-state: queue reads and displays status/reason; coordinator prompt avoids repeat questions; 39 unit tests passed and JS syntax passed. Browser verification and integration with pre-existing local edits remain.
- Read relevant rules and logs; created isolated worktree.

## Next
1. Review diffs, verify Prasan in a browser, commit and open PRs. Preserve existing local Prasan edits.

## Blocked
- Phase 3 waits until the whole machine is idle; another AI currently owns the rename task.
