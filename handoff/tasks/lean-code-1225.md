# Rule: write no more code than needed (Ponytail, short)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: rules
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
1. Add ONE bullet after "Five steps" in `docs/ai_rules/start_here.md`.
2. `python tools/build_ai_rules.py` rewrites `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`. `brief_style.md` / `tools/ai_brief.txt` stay: advisor prompts only answer questions.
3. Friend rules (`tools/shared_rules/friend_rules.md`, `prasan_AGENTS.md`) do NOT get the line (the user asked for this project's AIs; sending it to friends' repos is their own decision). Read them, then `python tools/share_rules.py confirm` updates `tools/shared_rules/checked.txt`.
4. Entry in `docs/experiments/experiment-records.md`; one change-log file in `docs/changelog/`, then `python tools/changelog.py build` (`docs/CHANGELOG.md`).
5. Baseline: median added lines per commit (excluding `docs/`, `handoff/`, generated web files) over the last 50 commits of origin/main, by `git log --numstat`. Check after 50 more merged commits. Roll back (delete the bullet, rebuild) if the user reports worse quality, or fix-type changelog entries rise while added lines did not fall. Commit sizes vary with task mix, so this number is a hint, not proof.
6. Verify: `python qc/run_qc.py --changed --quiet`.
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

## Plan review
- Round 1, gemini: CHANGES
  - `tools/share_rules.py:390` hashes `docs/ai_rules/*.md`, so editing `docs/ai_rules/start_here.md` fails `qc/checks/check_share_rules.py:259` unless you review `tools/shared_rules/friend_rules.md` and `prasan_AGENTS.md` and run `python tools/share_rules.py confirm` to update `tools/shared_rules/checked.txt`.
  - `tools/plan_gate.py:66` (`is_code`) counts `tools/shared_rules/checked.txt` as code, so `check_plan_first` will reject this risky (`docs/ai_rules/`) branch unless the reviewed plan names `tools/shared_rules/checked.txt` (or `tools/shared_rules/`).
  - `docs/ai_rules/manifest.json` builds `start_here.md` into `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`—not `tools/ai_brief.txt`, which reads only `docs/ai_rules/brief_style.md`; fix step 2 to list `AI_RULES.md` and decide whether to also edit `brief_style.md` (naming it in the plan) so advisor/subagent prompts get the rule.
  - `handoff/tasks/lean-code-1225.md:5` sets `Kind: rules`, contradicting `docs/ai_rules/start_here.md:5` ("Rules/governance tasks use Kind: rules and explicit dispatch only").
  - Plan omits `python tools/changelog.py build` (`docs/CHANGELOG.md`), scoped QC (`check_read_rules`, `check_share_rules`, `check_changelog`, `check_plan_first`), and the exact baseline metric/source and rollback threshold to record in `docs/experiments/experiment-records.md`.
