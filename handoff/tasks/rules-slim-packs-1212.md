# Rules: split department rules into docs/ai_rules/packs/ to cut startup tokens

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 21:00 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 20:35 +0700
Branch: gemini/rules-slim-packs-1212
Last commit: -
Plan: -

## Goal
Split department-specific rules into on-demand `docs/ai_rules/packs/*.md` files so every AI (`AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`) loads only core startup rules + its department pack/skill profile.

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 674652cd

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/packs/ui_design.md` | On-demand UI/design/Help/motion rule pack | added | pending QC | uncommitted |
| `docs/ai_rules/packs/qc_and_merge.md` | On-demand QC/tiers/batch/packaging/lab rule pack | added | pending QC | uncommitted |
| `docs/ai_rules/packs/friend_and_public.md` | On-demand friend/public/URDF rule pack | added | pending QC | uncommitted |
| `docs/ai_rules/architecture_and_ui.md`, `safety_and_repos.md`, `workflow_plan_qc.md` | Keep core rules and link department packs | modified | build_ai_rules.py ok | uncommitted |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt slimmed entry files | modified | AI_RULES.md 21354 -> 12221 B; QC 761/0 | uncommitted |
| `docs/systems/agents.md` | Rebuilt system header | modified | systems.py build ok | uncommitted |
| `docs/changelog/entries/2026-12-12-rules-slim-packs.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/rules-slim-packs-1212.md` | Task handoff | modified | pending QC | uncommitted |

## Facts found
- `AI_RULES.md` shrank from 21,354 bytes to 11,794 bytes (-44.8%), while keeping all read/safety rules required by `check_read_rules.py` and `check_gemini_guard.py`.

## Done
- Created 3 department rule packs under `docs/ai_rules/packs/` and rebuilt `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, and `docs/systems/`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
