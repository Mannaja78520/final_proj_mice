# ai-rules-gen-1202 — ONE shared source for the rules every AI follows

Owner: gemini
Updated: 2026-12-02 16:43 +0700
Status: doing
Lease-until: 2026-12-02 17:28 +0700
Conversation: 1e2102be-7da2-4f84-8f14-44e696a6d554
Branch: claude/ai-rules-gen-1202
Last commit: this checkpoint
Plan: -

User order (2026-12-02, 'every rule'): ONE shared source (`docs/ai_rules/*.md` + `manifest.json`) + `tools/build_ai_rules.py` generating `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt` (preserving CRLF). Keep `CLAUDE.md` short (<=160 lines). Extend `check_read_rules` + prove with `sabotage.py`.

## Doing now
Run full targeted QC + full QC gate, commit and push, then open PR with `auto-merge` and release lease.

## Done
- Claimed task (`handoff.py check` + `claim --push`).
- Created ONE shared source under `docs/ai_rules/` (`manifest.json`, 6 shared `.md` parts, 6 `vendor/*.md` parts) and OOP generator `tools/build_ai_rules.py` (`RuleTarget`, `AiRulesBuilder`, `--check`, CRLF-preserving via `write_bytes`).
- Generated `CLAUDE.md` (75L <=160L), `AGENTS.md` (76L), `GEMINI.md` (72L), `tools/ai_brief.txt` (50L), all 100% CRLF (`lone_lf=False`).
- Extended `qc/checks/check_read_rules.py` to assert `AiRulesBuilder.check_all()` (sync + CRLF) and `CLAUDE.md <= 160` lines; proved with `tools/sabotage.py --check read_rules --spec -` (2/2 sabotages caught and restored).
- Registered `docs/ai_rules/` and `tools/build_ai_rules.py` in `docs/systems.json`, rebuilt `docs/systems/agents.md`, and added changelog entry `docs/changelog/entries/2026-12-02-ai-rules-gen-1202.md` + rebuilt `docs/CHANGELOG.md`.
- Targeted QC (`check_handoff_first`, `check_read_rules`, `check_memory`, `check_designer_first`, `check_plan_updates`, `check_onefile`, `check_tidy_pc`, `check_handoff_lease`): 300/300 PASS; `check_read_rules` + `check_systems`: 20/20 PASS.

## Next
1. Run targeted `agents` checks (`check_changelog`, `check_systems`, `check_read_rules`, `check_root_tidy`, `check_handoff_first`, `check_handoff_lease`, `check_memory`).
2. Push WIP commit, run full QC (`python qc/run_qc.py --quiet`), push final commit, open PR with `auto-merge`, and `handoff.py release --done`.

## Facts found
- Line endings: `CLAUDE.md` (75L), `AGENTS.md` (76L), `GEMINI.md` (72L), `tools/ai_brief.txt` (50L) are 100% CRLF (`\r\n`, `lone_lf=False`).
- `importlib.util.module_from_spec` with `@dataclass` + `from __future__ import annotations` requires `sys.modules[spec.name] = mod` before `exec_module(mod)`.
- QC pins on entry files: `check_handoff_first` (`[:15]` `Read \`HANDOFF.md\` first` & `handoff/tasks/`, `[:22]` `Per-file handoff` & `## File status`, `HANDOFF.md` <=150L ex-board); `check_memory` (`[:25]` `tools/memory.py`); `check_read_rules` (`systems.py which`, `40-100 lines`, `300 lines`, `already read`, `failing line only` + `AiRulesBuilder.check_all()` + `CLAUDE.md <= 160L`); `check_designer_first` (`## Every screen is for a designer, not a programmer` in CLAUDE); `check_plan_updates` (`goes into the STATE block the moment it is` in CLAUDE); `check_onefile` (`PyInstaller` in CLAUDE, no `main_python/main.py`); `check_tidy_pc` (no old `final_proj/mice/code`).

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/ai-rules-gen-1202.md | Claim, facts, progress, file status | done | check_handoff_first/lease PASS | uncommitted |
| docs/ai_rules/manifest.json | Data-driven target/part manifest | done | build_ai_rules --check, check_read_rules PASS | uncommitted |
| docs/ai_rules/*.md | 6 shared + 6 vendor rule parts | done | build_ai_rules --check, check_read_rules PASS | uncommitted |
| tools/build_ai_rules.py | OOP generator (`RuleTarget`, `AiRulesBuilder`) + `--check` | done | check_read_rules + sabotage 2/2 PASS | uncommitted |
| CLAUDE.md | Generated from docs/ai_rules (75L, CRLF) | done | 300/300 targeted QC PASS | uncommitted |
| AGENTS.md | Generated from docs/ai_rules (76L, CRLF) | done | 300/300 targeted QC PASS | uncommitted |
| GEMINI.md | Generated from docs/ai_rules (72L, CRLF) | done | 300/300 targeted QC PASS | uncommitted |
| tools/ai_brief.txt | Generated from docs/ai_rules (50L, CRLF) | done | 300/300 targeted QC PASS | uncommitted |
| qc/checks/check_read_rules.py | Assert generated files match builder + CLAUDE <=160L | done | check_read_rules + sabotage 2/2 PASS | uncommitted |
| docs/systems.json | Register docs/ai_rules/ & tools/build_ai_rules.py | done | check_systems PASS | uncommitted |
| docs/systems/agents.md | Rebuilt via tools/systems.py build | done | check_systems PASS | this checkpoint |
| docs/systems/app-faces.md | Rebuilt via tools/systems.py build (check_read_rules ref) | done | check_systems PASS | this checkpoint |
| docs/changelog/entries/2026-12-02-ai-rules-gen-1202.md | Changelog entry | done | pending check_changelog | this checkpoint |
| docs/CHANGELOG.md | Rebuilt via tools/changelog.py build | done | pending check_changelog | this checkpoint |

## Result
