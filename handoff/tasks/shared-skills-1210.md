# Bundle shared AI skills in git

Owner: gemini
Conversation: 20d56cca-b3a0-430c-9b3e-fbf863c33ecf
Lease-until: 2026-12-10 17:52 +0700
Status: done
Updated: 2026-12-10 17:10 +0700
Branch: gemini/shared-skills-1210
Last commit: this checkpoint
Plan: -

## Goal
User requested bundling 5 shared AI skills (`frontend-design`, `webapp-design`, `caveman`, `plain-speak`, `token-thrift`) into git across `mice_system` and all 4 friend repos (`Photobooth`, `Photobooth-APOE`, `All-Jao-Games`, `Face_Regonize`) so every PC and AI uses the same skills.

## Doing now
Committing, pushing `gemini/shared-skills-1210`, opening PR with `auto-merge`.

## File status
Baseline: 6c5d8ff4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.agents/skills/frontend-design/*` | Add Apache-2.0 frontend-design skill | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `.agents/skills/webapp-design/*` | Add webapp-design skill + references | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `.agents/skills/caveman/*` | Add caveman skill | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `.agents/skills/plain-speak/SKILL.md` | Add plain-speak skill | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `.agents/skills/token-thrift/SKILL.md` | Add token-thrift skill | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `docs/ai_rules/workflow_plan_qc.md` | Document the 5 bundled skills | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt via `tools/build_ai_rules.py` | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `docs/systems/agents.md` | Rebuilt via `tools/systems.py build` | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `docs/changelog/entries/2026-12-10-shared-skills-1210.md` + `docs/CHANGELOG.md` | Changelog entry + rebuilt index | done | `run_qc --changed` PASS 578/0 | this checkpoint |
| `handoff/tasks/shared-skills-1210.md` | Task handoff record | done | this checkpoint | this checkpoint |

## Facts found
- `frontend-design` is Apache-2.0 (`LICENSE.txt` preserved inside `.agents/skills/frontend-design/`).
- `.agents/` is excluded in `docs/systems.json`, while `docs/ai_rules/` updates require `python tools/systems.py build` to refresh `docs/systems/agents.md`.

## Done
- Copied 5 skill folders into `.agents/skills/`, updated `docs/ai_rules/workflow_plan_qc.md`, rebuilt AI rules + systems map + changelog, verified `python qc/run_qc.py --changed --quiet` (578 passed, 0 failed).

## Next
1. Push `gemini/shared-skills-1210`, open PR, add `auto-merge` label. GitHub runs `full-qc` and merges when green.

## Blocked
- nothing
