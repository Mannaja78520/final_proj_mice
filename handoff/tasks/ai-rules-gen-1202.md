# ai-rules-gen-1202 — ONE shared source for the rules every AI follows

Owner: gemini
Updated: 2026-12-02 14:47 +0700
Status: doing
Lease-until: 2026-12-02 15:29 +0700
Conversation: 1e2102be-7da2-4f84-8f14-44e696a6d554
Branch: claude/ai-rules-gen-1202
Last commit: this checkpoint
Plan: -

User order (2026-12-02, 'every rule'): ONE shared source (`docs/ai_rules/*.md` + `manifest.json`) + `tools/build_ai_rules.py` generating `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt` (preserving CRLF). Keep `CLAUDE.md` short (<=160 lines). Extend `check_read_rules` + prove with `sabotage.py`.

## Doing now
Create `docs/ai_rules/` shared + vendor parts, `docs/ai_rules/manifest.json`, and OOP `tools/build_ai_rules.py`, then generate all 4 rule files and verify zero rule loss.

## Done
- Claimed task (`handoff.py check` + `claim --push`).
- Baseline QC (`check_handoff_first`, `check_read_rules`, `check_memory`, `check_designer_first`, `check_plan_updates`, `check_onefile`, `check_systems`, `check_handoff_lease`): 285/287 (only missing header fields in this task file + stale `docs/systems/agents.md`).

## Next
1. Write `docs/ai_rules/*.md`, `docs/ai_rules/vendor/*.md`, `docs/ai_rules/manifest.json`, `tools/build_ai_rules.py`; run generator.
2. Extend `qc/checks/check_read_rules.py` to assert generated files match `AiRulesBuilder`; prove with `tools/sabotage.py`.
3. Update `docs/systems.json` + `python tools/systems.py build`, add changelog entry + build, run targeted + full QC, open PR with `auto-merge`.

## Facts found
- Line endings: `CLAUDE.md` (160L), `AGENTS.md` (162L), `GEMINI.md` (67L), `tools/ai_brief.txt` (45L) are 100% CRLF (`\r\n`).
- QC pins on entry files: `check_handoff_first` (`[:15]` `Read \`HANDOFF.md\` first` & `handoff/tasks/`, `[:22]` `Per-file handoff` & `## File status`, `HANDOFF.md` <=150L ex-board); `check_memory` (`[:25]` `tools/memory.py`); `check_read_rules` (`systems.py which`, `40-100 lines`, `300 lines`, `already read`, `failing line only` in AGENTS/GEMINI/ai_brief); `check_designer_first` (`## Every screen is for a designer, not a programmer` in CLAUDE); `check_plan_updates` (`goes into the STATE block the moment it is` in CLAUDE); `check_onefile` (`PyInstaller` in CLAUDE, no `main_python/main.py`); `check_tidy_pc` (no old `final_proj/mice/code`).

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/ai-rules-gen-1202.md | Claim, facts, plan, file status | done | pending | this checkpoint |
| docs/ai_rules/manifest.json | Data-driven target/part manifest | pending | not run | uncommitted |
| docs/ai_rules/*.md | Shared + vendor rule parts | pending | not run | uncommitted |
| tools/build_ai_rules.py | OOP generator + --check | pending | not run | uncommitted |
| CLAUDE.md | Generated from docs/ai_rules | pending | not run | uncommitted |
| AGENTS.md | Generated from docs/ai_rules | pending | not run | uncommitted |
| GEMINI.md | Generated from docs/ai_rules | pending | not run | uncommitted |
| tools/ai_brief.txt | Generated from docs/ai_rules | pending | not run | uncommitted |
| qc/checks/check_read_rules.py | Assert generated files match builder | pending | not run | uncommitted |
| docs/systems.json | Register docs/ai_rules/** & build_ai_rules.py | pending | not run | uncommitted |
| docs/systems/agents.md | Rebuilt via tools/systems.py build | pending | not run | uncommitted |

## Result
