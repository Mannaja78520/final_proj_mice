# Wire web/UI/motion skill packs manifest and CLIs into MICE and Prasan

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 20:31 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 20:01 +0700
Branch: gemini/skills-wiring-1212
Last commit: -
Plan: -

## Goal
Wire newly installed web/UI/motion/browser/video skill packs (`config/skills_packs.json`) into MICE and Prasan rules, and install + test `agent-browser` and `hyperframes` CLIs.

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open MICE PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 1ba7969c; Prasan baseline 0a127e4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/skills_packs.json` | Portable manifest of installed skill packs and CLIs | added | pending QC | uncommitted |
| `docs/systems.json` | Register config/skills_packs.json under agents | modified | systems.py build ok | uncommitted |
| `docs/systems/agents.md` | Rebuilt system header | modified | systems.py build ok | uncommitted |
| `docs/ai_rules/architecture_and_ui.md` | Wire full web/motion/browser/video skills and skills_packs.json | modified | build_ai_rules.py ok | uncommitted |
| `docs/ai_rules/workflow_plan_qc.md` | List external skill packs and config/skills_packs.json | modified | build_ai_rules.py ok | uncommitted |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt AI rule files | modified | build_ai_rules.py ok | uncommitted |
| `docs/changelog/entries/2026-12-12-skills-wiring.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/skills-wiring-1212.md` | Grill decisions and task handoff | modified | pending QC | uncommitted |
| `prasan:config/orchestrator.md` | Direct Prasan sub-agents to use web/motion skills and skills_packs.json | committed | Prasan PR #12 | 2db876c |

## Facts found
- Grill decisions (user 2026-12-12): (1) store skill names + install links in `config/skills_packs.json` instead of copying all skill folders; (2) enforce full web/motion set (`impeccable`, `frontend-design`, `animation-performance`, `fix-layout-shift`, `review-animations`, `agent-browser`/Playwright) while keeping `themes.css`, 4 languages + Help, Chrome 93+; (3) install and test both `agent-browser` and `hyperframes` CLIs; (4) apply to `mice_system` + `prasan` first, then partner apps when editing them.

## Done
- Installed `agent-browser 0.45.0` globally (`agent-browser skills list` ok, live `open`/`get text`/`close` on `data:text/html` ok).
- Verified `hyperframes v0.10.38` (`hyperframes doctor` required checks passed).
- Opened Prasan PR https://github.com/Mannaja78520/prasan/pull/12 (`2db876c`).

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open MICE PR with `auto-merge`, and release lease.

## Blocked
- nothing
