# Skills: department profiles, last30days on-demand, and conditional new lib/font rule

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 20:49 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 20:24 +0700
Branch: gemini/skills-profiles-1212
Last commit: -
Plan: -

## Goal
Install `last30days` on-demand, group skills into department/task `profiles` in `config/skills_packs.json` (pruning redundant overlaps), and allow new libraries/fonts when genuinely needed (user 2026-12-12).

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d8c914d6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/skills_packs.json` | Add department/task profiles, prune overlaps, register last30days on-demand | modified | pending QC | uncommitted |
| `docs/ai_rules/architecture_and_ui.md` | Allow new library/font when genuinely needed and point to web-ui/motion profiles | modified | build_ai_rules.py ok; pending QC | uncommitted |
| `docs/ai_rules/workflow_plan_qc.md` | Direct workers to load only their department/task skill profile | modified | build_ai_rules.py ok; pending QC | uncommitted |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt shared AI rule files | modified | build_ai_rules.py ok; pending QC | uncommitted |
| `docs/changelog/entries/2026-12-12-skills-profiles.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/skills-profiles-1212.md` | Task handoff | modified | pending QC | uncommitted |

## Facts found
- `npx --yes skills add mvanhorn/last30days-skill -g -y` installed `last30days` at `~\.agents\skills\last30days` (symlinked to Antigravity). Security scan flagged Gen Agent Trust Hub HIGH / Socket WARN CRITICAL / Snyk FAIL CRITICAL (browser cookie/keychain/background script capabilities); kept strictly `on_demand_only` with no cookie/keychain use.

## Done
- Installed `mvanhorn/last30days-skill` globally and added department `profiles` to `config/skills_packs.json`.
- Updated `docs/ai_rules/architecture_and_ui.md` + `docs/ai_rules/workflow_plan_qc.md` and ran `python tools/build_ai_rules.py`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
