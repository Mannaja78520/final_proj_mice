# Stop repeated blocked task handoffs and questions

Owner: gemini:ai-watch
Last commit: c048aed7
Updated: 2026-12-12 10:12 +0700
Conversation: agy dispatch
Lease-until: 2026-12-12 10:37 +0700
Status: doing
Branch: codex/prasan-repeat-1212
Plan: -

## Goal
Stop repeated confirmation prompts and redispatch of tasks awaiting a person. User approved phase 2b with compatibility and phase 3 when the machine is idle.

## Doing now
Commit, push `codex/prasan-repeat-1212`, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/handoff_fields.json` | allow Waiting-for header values | modified | changed QC 1164/0 (simulated) | uncommitted |
| `docs/CHANGELOG.md` | built changelog entry | modified | changed QC 1164/0 (simulated) | c048aed7 |
| `docs/changelog/entries/2026-12-12-stop-blocked-handoffs.md` | changelog entry | added | changed QC 1164/0 (simulated) | c048aed7 |
| `docs/experiments/experiment-records.md` | record QC, sabotage, Prasan browser verify | modified | changed QC 1164/0 (simulated) | uncommitted |
| `handoff/TEMPLATE.md` | add blocked status and Waiting-for field | modified | changed QC 1164/0 (simulated) | uncommitted |
| `qc/checks/check_ai_watch.py` | test blocked/Waiting-for exclusion & release | modified | changed QC 1164/0, sabotage 3/3 (simulated) | uncommitted |
| `qc/checks/check_handoff_first.py` | exempt legacy task files from Waiting-for | modified | changed QC 1164/0 (simulated) | uncommitted |
| `tools/handoff.py` | clear Waiting-for placeholder on cmd_new | modified | changed QC 1164/0 (simulated) | uncommitted |
| `tools/handoff_lease.py` | preserve Status: blocked on release | modified | changed QC 1164/0, sabotage 3/3 (simulated) | uncommitted |
| `tools/limitwatch/brief.py` | exclude blocked & Waiting-for: person tasks | modified | changed QC 1164/0, sabotage 3/3 (simulated) | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | skip blocked & Waiting-for: person dispatch | modified | changed QC 1164/0 (simulated) | uncommitted |
| `tools/limitwatch/watcher.py` | stop handoff when no runnable tasks remain | modified | changed QC 1164/0 (simulated) | uncommitted |

## Facts found
- tools/handoff_lease.py release resets Status to doing; ai-watch brief.find_tasks selects blocked tasks from transcripts and brief.open_tasks excludes only done.
- User wants waiting reasons including person versus work that can continue.
- ai-watch events repeatedly dispatch mice-ids-1210 despite BLOCKED events.
- 2026-12-12: user approved 2b including GPT, Gemini, Claude, and phase 3 when the machine is idle.

## Done
- AI-watch & handoff fix: `tools/handoff_lease.py` preserves `Status: blocked` on release; `tools/limitwatch/brief.py`, `lease_dispatch.py`, `watcher.py` filter `Status: blocked` and `Waiting-for: person`; `config/handoff_fields.json`, `tools/handoff.py`, `handoff/TEMPLATE.md`, `qc/checks/check_handoff_first.py` accept `Waiting-for`; changed QC 1164 passed, 0 failed (169.5s, simulated); sabotage 3/3 caught.
- Prasan (`codex/prasan-wait-state` `22c7711`): queue displays Thai status/waiting labels; coordinator prompt stops repeat questions; 39/39 unit tests, `node --check web/app.js` exit 0, headless Edge verified `กำลังทำ · รอคนตอบ` and `ติดรอ` with 0 console/page errors; PR #5 (`https://github.com/Mannaja78520/prasan/pull/5`) green and merged.
- Read relevant rules and logs; created isolated worktree.

## Next
1. GitHub `full-qc` + `auto-merge` merges MICE PR for `codex/prasan-repeat-1212`.

## Blocked
- Phase 3 waits until the whole machine is idle; another AI currently owns the rename task.
