# Rule: write no more code than needed (Ponytail, short)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: lean-1225
Lease-until: 2026-12-25 10:44 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 09:59 +0700
Branch: claude/lean-code-1225
Last commit: -
Plan: one line in docs/ai_rules/start_here.md, regenerate entry files, record baseline

## Goal
Make every AI write no more code than the task needs, without losing quality.

## Requirements and decisions
- 2026-12-25, user (project chat): use the Ponytail idea even for a 0.5-1% gain if quality is not worse, or if some spots are worse but the total is better. This replaces the 8-10% bar of the 2026-12-09 trial (experiment-records).
- Never cut tests, error handling, security or UX to shorten code. Keep the rule short so it costs less than it saves. Give a way back and numbers to check later.

## Plan
1. Add ONE bullet after "Five steps" in `docs/ai_rules/start_here.md` (all four entry files get it).
2. Run `python tools/build_ai_rules.py` (rewrites `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt` as the manifest says).
3. Add a decision entry with a baseline to `docs/experiments/experiment-records.md`; one change-log entry under `docs/changelog/`.
4. Way back: delete the bullet, rebuild.
Not done on purpose: the full 2,860-byte Ponytail text, its hooks or package. The short line itself has NOT been measured.

## Doing now
Plan review, then the edit.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/start_here.md` | lean-code bullet | pending | not run | uncommitted |

## Next
1. `python tools/plan_gate.py review lean-code-1225 --by claude`, then edit.

## Blocked
nothing
