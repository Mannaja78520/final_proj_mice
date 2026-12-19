# Gemini Helium tiers and daily model-list check

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-19 13:10 +0700
Branch: claude/model-check-1219
Last commit: c19de8c3
Plan: -

## Goal
Switch Gemini simple/normal tiers from Hydrogen to Helium, and add a daily model-list check (user 2026-12-19: "แก้เอาเลย", "เอาเลย").

## Requirements and decisions
- 2026-12-19 user (project thread): use Helium in place of Hydrogen for simple/normal; keep Neon for hard and advisor; build tools/check_models.py plus a daily hidden scheduled task. User dropped the Helium-vs-Hydrogen trial: web sources answer it.
- Rule files (CLAUDE.md etc.) changed only through docs/ai_rules sources + build_ai_rules.py, under that order.

## Doing now
Running qc --changed, then push and PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c19de8c3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `config/ai_agents.json` | - | modified | not run | uncommitted |
| `config/ai_model_tiers.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/brief_style.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/qc_and_merge.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/workflow_plan_qc.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-19-model-helium.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/rl-compare.md` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_model_tiers.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | - | modified | not run | uncommitted |
| `qc/checks/check_models_list.py` | - | added | not run | uncommitted |
| `tools/ai_brief.txt` | - | modified | not run | uncommitted |
| `tools/check_models.py` | - | added | not run | uncommitted |
| `tools/check_models_install.ps1` | - | added | not run | uncommitted |
| `tools/check_models_uninstall.ps1` | - | added | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- agy models 2026-12-19 lists gemini-helium-{low,medium,high,xhigh} (no `4` in the id). qc/checks/check_ai_model_tiers.py and check_ai_watch_lease.py pinned the Hydrogen ids and were updated.

## Done
- Config, dispatcher, rules, check script, installer, QC check written; see File status.

## Next
1. After merge, run `powershell -File tools/check_models_install.ps1` from the main checkout (E:\final_proj\MICE\mice_system).

## Blocked
- nothing
