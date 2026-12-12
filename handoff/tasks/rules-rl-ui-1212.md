# Rules+Skills: add RL department pack/profile and DOM-first UI verification

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 21:31 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 21:11 +0700
Branch: gemini/rules-rl-ui-1212
Last commit: -
Plan: -

## Goal
Add dedicated RL department rule pack/skill profile (`rl_experiments.md` + `rl` profile) and bake DOM-first (`eval`/`get text`/`errors`) before screenshots into `ui_design.md` so AI follows it automatically.

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 1e309a54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/packs/rl_experiments.md` | RL/MuJoCo/VRAM-plan department rule pack | added | pending QC | uncommitted |
| `docs/ai_rules/packs/ui_design.md` | Require DOM-first check before screenshots | modified | pending QC | uncommitted |
| `docs/ai_rules/architecture_and_ui.md` | Link rl_experiments.md + rl profile | modified | build_ai_rules.py ok | uncommitted |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt shared AI rule files | modified | build_ai_rules.py ok | uncommitted |
| `config/skills_packs.json` | Add rl profile for rl-compare/nong-sim/vram-plan | modified | pending QC | uncommitted |
| `docs/changelog/entries/2026-12-12-rules-rl-ui.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/rules-rl-ui-1212.md` | Task handoff | modified | pending QC | uncommitted |

## Facts found
- RL subsystems in `docs/systems.json`: `rl-compare`, `nong-sim`, `vram-plan`.

## Done
- Added `docs/ai_rules/packs/rl_experiments.md`, `rl` profile in `config/skills_packs.json`, and DOM-first rule in `docs/ai_rules/packs/ui_design.md`; rebuilt AI rule files.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
