# Per-provider AI Watch routing controls

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Kind: rules
Tier: hard
Conversation: rules-provider-control
Lease-until: 2026-12-22 10:55 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 10:23 +0700
Branch: codex/ai-watch-provider-control-1222
Last commit: d984e612
Plan: -

## Goal
Add local persistent ON/OFF control by AI provider. Reserve Codex/GPT for user-directed rules work now; keep hard project work eligible on enabled capable providers.

## Requirements and decisions
- 2026-12-22 user chat: stop other managed GPT work now; allow independent provider ON/OFF controls and user-directed choice; keep difficult project tasks progressing on eligible enabled AI. Disabled provider cannot be dispatched, resumed or pinged by AI Watch. Existing managed jobs preserve work before transferring; direct user sessions remain under user control. Local preferences shared across worktrees.

## Doing now
Inspect routing and legacy resume entry points; add local switches and checks, then apply Codex OFF and verify worker/board evidence. Avoid UI expansion and extra model calls unless required.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f929a2c5

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | provider control rule or documentation | modified | changed QC passed (1785/0) | uncommitted |
| `AI_RULES.md` | provider control rule or documentation | modified | changed QC passed (1785/0) | uncommitted |
| `CLAUDE.md` | provider control rule or documentation | modified | changed QC passed (1785/0) | uncommitted |
| `GEMINI.md` | provider control rule or documentation | modified | changed QC passed (1785/0) | uncommitted |
| `docs/CHANGELOG.md` | changelog | modified | changed QC passed (1785/0) | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/ai_rules/start_here.md` | provider control rule or documentation | modified | changed QC passed (1785/0) | uncommitted |
| `docs/changelog/entries/2026-12-22-ai-watch-provider-control.md` | changelog | added | changed QC passed (1785/0) | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | provider control rule or documentation | modified | changed QC passed (1785/0) | uncommitted |
| `qc/checks/check_ai_completion.py` | disposable provider switch regression | modified | changed QC passed (1785/0) | uncommitted |
| `qc/checks/check_ai_dispatch.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_watch.py` | disposable provider switch regression | modified | changed QC passed (1785/0) | uncommitted |
| `tools/ai_advisor.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/ai_watch.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/codex_dispatch.py` | - | modified | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/handoff_live.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/limitwatch/agents.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/limitwatch/completion.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/limitwatch/pinger.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/limitwatch/planner.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |
| `tools/limitwatch/watcher.py` | provider switch enforcement | modified | changed QC passed (1785/0) | uncommitted |

## Facts found
- The installed main checkout is behind remote and contains unrelated merge conflicts. Watcher had been running older code; paused it and started switch development in a new worktree.
- AI Watch owns no live or pending managed worker in its shared state at inspection; the board showed a GPT lease for a VM project. A lease is insufficient evidence to kill or seize its process.
- Shared marker is under the main worktree's _out/ai_watch/provider_disabled. Codex OFF is applied; Claude/Gemini ON.
- Targeted initial QC: 294 passed, 0 failed (147.1 seconds); additional changes require final changed QC.

## Done
- Final changed QC passed: 1,785 passed, 0 failed in 270.9 seconds. Both review findings now have passing regression evidence.
- Independent Gemini review found two concrete defects: released lease was not pushed with WIP, and standalone dispatch wrappers bypassed OFF. Both fixed; added isolated regression checks for remote lease release and wrapper refusal.
- Provider switches, live routing/status, managed transfer, legacy gating, planner and advisor controls implemented. Initial targeted QC green.

## Next
- Push the reviewed green diff, open auto-merge PR, install/start the verified watcher, confirm CI/merge.

## Blocked
- No implementation blocker. Main checkout must not be overwritten while conflicts exist.
