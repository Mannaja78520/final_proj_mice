# System map: what connects to what, impact of a change, why an app will not open

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Late: missed 2027-01-02 00:28: last changed QC run took about 15 min, plus fixes (was left: Run changed QC after web_look/plan fixes, commit final handoff status, push and open draft PR with auto-merge) / missed 2027-01-02 03:15: conflict fix + changed QC ~15 min + CI ~10 min (was left: full changed QC, PR) / missed 2027-01-02 04:15: Five Git merge conflicts; prior changed QC took about 15 minutes; browser proof and exact-head CI still needed (was left: finish changed QC solo retries, re-run 4 TMPDIR-affected checks cleanly, push draft PR #805 and wait for GitHub CI green) / missed 2027-01-02 16:53: 7 scoped code/UI/QC fixes + web_look + changed QC (~45 min) (was left: Push draft #805 and verify GitHub QC) / missed 2027-01-02 21:38: Trimmed system-map.md from 180 to 121 lines (<150); local checks ~1m, GitHub full-qc ~3.5m (was left: Verify TMPDIR-cleared rerun of check_hooks_portable + check_voice_start_page and clean --changed QC, then push draft PR #805)
Queue-reason: wake
ETA: 2027-01-02 23:40
Left: Verify local handoff/plan/system-map checks, push draft PR #805, verify GitHub quick-qc + full-qc green
ETA-why: Trimmed system-map.md from 180 to 121 lines (<150); local checks ~1m, GitHub full-qc ~3.5m
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102232208
Lease-until: 2027-01-03 00:07 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 23:30 +0700
Branch: claude/system-map
Last commit: dcdc9454
Plan: -

## Goal
User 2027-01-01 (project chat): a map of the system: which app links to which, by which API, what a change affects, why an app does not open; AI reads it before editing; a buyer can click through what the system does.

## Requirements and decisions
- 2027-01-01 (user, project chat): auto-generate the system map from code/configs into `apps/room/map.json`, show buyer + technician views on `apps/room/map.html`, print `affects:` in `tools/systems.py which`, and gate drift in `check_system_map`.
- 2027-01-01 (Plan review R1 codex + R2 claude): Hub routes resolved from `main_python/api_index.json` + `main_python/*.py`, unowned calls fail `check_system_map`, Ollama added as outside program, browser test scoped to map/CSS changes, `which` catches map errors.
- 2027-01-02 (user, managed resume): keep PR #805 draft with `auto-merge`. AI Watch owns independent review and readiness. Reuse prior evidence and keep new verification tied to the current tree.

## Doing now
Trimmed `handoff/tasks/system-map.md` under 150 lines to fix Full QC `linux (8)` (`check_handoff_first`), verifying handoff/plan/system-map QC locally, pushing draft PR #805 (`auto-merge` kept), and verifying GitHub `quick-qc` + `full-qc` green for AI Watch re-review.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b26d8b1d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/room/help/en.html` | add System map bullet | modified | check_web_look 65/65 (18-shot Codex review) + check_ui_needs_lang 8/8 | af3daec4 |
| `apps/room/help/ja.html` | add System map bullet | modified | check_web_look 65/65 (18-shot Codex review) + check_ui_needs_lang 8/8 | af3daec4 |
| `apps/room/help/th.html` | add System map bullet | modified | check_web_look 65/65 (18-shot Codex review) + check_ui_needs_lang 8/8 | af3daec4 |
| `apps/room/help/zh.html` | add System map bullet | modified | check_web_look 65/65 (18-shot Codex review) + check_ui_needs_lang 8/8 | af3daec4 |
| `apps/room/index.html` | add System map header link | modified | check_web_look 65/65 (18-shot Codex review) | af3daec4 |
| `apps/room/lang/ja.json` | add map UI, says, and troubleshooting strings; no shared/tile keys | modified | check_language 35/35 and check_system_map 27/27 | ea357f7a |
| `apps/room/lang/th.json` | add map UI, says, and troubleshooting strings; no shared/tile keys | modified | check_language 35/35 and check_system_map 27/27 | ea357f7a |
| `apps/room/lang/zh.json` | add map UI, says, and troubleshooting strings; no shared/tile keys | modified | check_language 35/35 and check_system_map 27/27 | ea357f7a |
| `apps/room/map.html` | new System map page | added | check_system_map 27/27 + check_web_look 65/65 | d0537fd8 |
| `apps/room/map.js` | SystemMapPage ring/detail/focus, heading focus on detail links, translated troubleshooting prose | added | check_system_map 27/27 (ring + detail heading focus + spans + badlink) + 18-shot Codex look | ea357f7a |
| `apps/room/map.json` | generated map data with dotted stream routes, Room sign-in, and structured open steps | added | rebuilt from b26d8b1d; check_system_map 27/27 | ea357f7a |
| `apps/room/room.css` | System map responsive styles + heading `:focus-visible` outline | modified | check_system_map 27/27 + check_web_look 65/65 (390/1280) | ea357f7a |
| `config/system_map.json` | descriptions, API owners (`cam.jpg`/`cam.stream` -> boards), Ollama, Room sign-in checklist | added | check_system_map 27/27 (lost empty) | ea357f7a |
| `docs/CHANGELOG.md` | rebuilt changelog | modified | check_changelog 16/16 | bb9256a6 |
| `docs/changelog/entries/2027-01-01-system-map.md` | changelog + Web skills/proof | added | check_web_skills 20/20 + check_changelog 16/16 | bb9256a6 |
| `docs/changelog/looks/system-map.json` | 18 fresh shots incl. Room/Voice technical details in Thai, malformed URL, and 4-lang Help | added | 390/1280 px, zero errors/blanks/overflow; Codex review complete with 6 answers; check_web_look 65/65 | ea357f7a |
| `docs/experiments/rule_check_trial.md` | record system-map checker trial row alongside all upstream rows | modified | merged origin/main (`da3fc50c`), preserved all 12 rows | c37b3e81 |
| `docs/systems.json` | register system map files | modified | check_systems 20/20 | af3daec4 |
| `docs/systems/agents.md` | rebuilt system header | modified | check_systems 20/20 | a4cd2f00 |
| `docs/systems/app-gacha.md` | rebuilt system header | modified | check_systems 20/20 | af3daec4 |
| `docs/systems/app-voice.md` | rebuilt system header | modified | check_systems 20/20 | a4cd2f00 |
| `docs/systems/bench.md` | rebuilt system header | modified | check_systems 20/20 | af3daec4 |
| `docs/systems/fw-core.md` | rebuilt system header | modified | check_systems 20/20 | af3daec4 |
| `docs/systems/hub-apps.md` | rebuilt system header | modified | check_systems 20/20 | af3daec4 |
| `docs/systems/hub.md` | rebuilt system header | modified | check_systems 20/20 | a4cd2f00 |
| `docs/systems/installer.md` | rebuilt system header | modified | check_systems 20/20 | af3daec4 |
| `docs/systems/qc.md` | rebuilt system header | modified | check_systems 20/20 | a4cd2f00 |
| `qc/checks/check_system_map.py` | map/impact/focus/i18n checks + regressions for all 7 review findings | added | check_system_map 27/27 passed | ea357f7a |
| `qc/data/scope.json` | run check_system_map on branches | modified | check_system_map 27/27 | ca447567 |
| `shared/web/lang/ja.json` | add Help tile name `Features & help` | modified | check_language 35/35 | 292c9e77 |
| `shared/web/lang/th.json` | add Help tile name `Features & help` | modified | check_language 35/35 | 292c9e77 |
| `shared/web/lang/zh.json` | add Help tile name `Features & help` | modified | check_language 35/35 | 292c9e77 |
| `tools/system_map.py` | map builder + impact CLI: route-owner consumer impact, dotted routes, exact/prefix Hub matching, pruned env dirs, translatable open steps | added | check_system_map 27/27 + CLI impact/app verified | ea357f7a |
| `tools/systems.py` | print affects line in which | modified | check_system_map 27/27 + `which apps/voice/service.py` -> `studio, voice` | 053631a1 |

## Facts found
- Map is generated (`tools/system_map.py build` -> `apps/room/map.json`); descriptions/owners live in `config/system_map.json`.
- Parallel-QC `apps/room/map.json` flake root cause: temporary `_qc*.html` driver pages in Studio's root were scanned by `_sources`; fixed by excluding `_qc*` and sending `qcMark('done')` in `check_system_map.py` (~180s -> ~55s).
- Managed `TMPDIR` inside `.staging` caused `check_hooks_portable` + `check_voice_start_page` failures; clearing `TMPDIR` passed both (41/41) and `--changed` QC (4,209/4,209).
- GitHub Full QC runs 53310775970 & 53324388113 passed all 8 other jobs (`windows`, `linux 1..7`) and failed only `linux (8)` (`check_handoff_first`: `system-map.md` was 180 lines > 150-line limit).

## Done
- System map builder (`tools/system_map.py`), buyer/tech UI (`apps/room/map.html`, `map.js`, `room.css`), 4-lang strings/Help, `tools/systems.py which` `affects:` output, R1/R2 plan-review fixes, and `_qc*` scan-race fix committed.
- Merged `origin/main` (`b26d8b1d`) in `da3fc50c`, preserving all 12 `docs/experiments/rule_check_trial.md` rows and rebuilding `docs/systems/` + `docs/CHANGELOG.md`.
- Fixed all 7 Codex review findings (`ea357f7a`), captured 18 native-language shots (`docs/changelog/looks/system-map.json`, 390/1280 px, 0 errors/blanks/overflow, Codex look complete with 6 answers), and passed `tools/sabotage.py --check system_map` + `rule_check.py brief` (CLEAN).
- Passed clean `python qc/run_qc.py --changed --quiet --jobs 4 --browsers 2` (4,209/4,209, 0 failed in 702.5 s) and GitHub CI `quick-qc` + 8/9 Full QC jobs (`windows`, `linux 1..7`).
- Trimmed `handoff/tasks/system-map.md` under 150 lines to resolve the lone `linux (8)` `check_handoff_first` failure.

## Next
1. Verify GitHub `quick-qc` and `full-qc` (all 9 shards) green on draft PR #805 (`auto-merge` kept); leave draft for AI Watch independent re-review, readiness, and squash merge. Full QC on GitHub; physical touch/hardware not exercised.

## Blocked
- nothing

## Tried
- Tried 2027-01-01 20:23:49 claude (normal): a code change - failed: still red: check_web_skills
- Stronger 2027-01-02 00:09:14 gemini:ai-watch (hard): gemini:ai-watch works on it now, model gemini-4-neon-high, effort high
- Tried 2027-01-02 04:49:03 claude (hard): a code change - failed: still red: check_system_map
- Stronger 2027-01-02 15:46:14 codex:ai-watch (architect): codex:ai-watch works on it now, model gpt-6.2-sol, effort high
- Tried 2027-01-02 15:59:19 codex (architect): a code change - failed: still red: check_system_map
- Stronger 2027-01-02 20:47:41 gemini (architect): gemini works on it now, model gemini-4-neon-high, effort high

## Objections
(written 2027-01-02, after the code: the rule arrived when `origin/main` was merged)
- Kept map inside Hub (`apps/room/map.json` generated by `tools/system_map.py`, gated by `qc/checks/check_system_map.py`) instead of a separate app that would duplicate `apps/*/manifest.json` and drift.
- Limits: sees `/api` calls, manifests, and `config/system_map.json`; "why work does not open" is a checklist, not live PC diagnosis.

## Plan review
- Round 1, codex: CHANGES
  - Fixed all 5: partner routes (`faces /api/people -> reconize`), `voice -> gacha` via `/api/voice/ask`, Room `--alone` + partner install checklist, `check_system_map` in `alwaysRunInBranch`, ring keyboard focus test.
- Round 2, claude: CHANGES
  - Fixed all 5: `impact` on `main_python/main.py`, served routes from `main_python/api_index.json` + Python files, fail on unowned calls + Ollama outside program, browser check scoped to map/CSS changes, `which` catches map errors.
Plan decision: gemini:ai-watch - keep the current plan and implementation; all 5 Round 1 (codex) and 5 Round 2 (claude) findings are implemented and verified by check_system_map (27 passed).

## Review findings
By codex, 2027-01-02 16:54 +0700. All 7 findings fixed in `ea357f7a` (checked by `check_system_map` 27/27 + 18-shot Codex look):
- `tools/system_map.py:180`: `impact()` now resolves app-owned route callers (`apps/voice/service.py` -> `studio, voice`).
- `tools/system_map.py:21`: `API` regex preserves dotted endpoints (`/api/dev/cam.stream`, `/api/dev/cam.jpg` -> `boards`).
- `tools/system_map.py:112`: `_hub_routes()` matches exact routes + declared `startswith` patterns; `/api/whoami/typo` fails `lost`.
- `tools/system_map.py:38`: `_sources()` prunes hidden/env/build dirs (`.venv`, `venv`, `node_modules`, `dist`, `build`, `site-packages`).
- `apps/room/map.js:95`: `detail()` focuses the new `<h2>` (`tabIndex=-1`, `:focus-visible` ring) when navigating from `#map-one` links.
- `apps/room/map.js:99`: `openRow()` renders translated prose in `<span>` and reserves `<code>` for literals (4-lang verified).
- `config/system_map.json:49`: Added Hub sign-in step to `open.room` (with `th`/`zh`/`ja` translations).
