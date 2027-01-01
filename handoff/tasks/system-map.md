# System map: what connects to what, impact of a change, why an app will not open

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:ai-watch
ETA: 2027-01-02 00:20
Left: Run changed QC, refresh web_look if required, fix failures, sync file status, push and open draft PR with auto-merge
ETA-why: Second review fixes and main merge have not run changed QC yet
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270101234606
Lease-until: 2027-01-02 00:31 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 00:08 +0700
Branch: claude/system-map
Last commit: f4cc05e5
Plan: -

## Goal
User 2027-01-01 (project chat): a map of the system: which app links to which, by which API, what a change affects, why an app does not open; AI reads it before editing; a buyer can click through what the system does.

## Requirements and decisions
- 2027-01-01 (user, project chat): auto-generate the system map from code/configs into `apps/room/map.json`, show buyer + technician views on `apps/room/map.html`, print `affects:` in `tools/systems.py which`, and gate drift in `check_system_map`.
- 2027-01-01 (Plan review R1 codex + R2 claude): Hub routes resolved from `main_python/api_index.json` + `main_python/*.py`, unowned calls fail `check_system_map`, Ollama added as outside program, browser test scoped to map/CSS changes, `which` catches map errors.

## Doing now
tools/system_map.py + config/system_map.json generate apps/room/map.json from code and configs; apps/room/map.html shows it (buyer view, technician view); `tools/systems.py which` prints what a file affects; qc/checks/check_system_map.py fails when map.json is stale.

Files, why, how checked:
- apps/room/map.html, apps/room/map.js, apps/room/room.css, apps/room/map.json: the new page; checked by pictures, worst-case data and layout-shift runs.
- apps/room/index.html: one button to the map; checked by picture.
- apps/room/lang/th.json, apps/room/lang/zh.json, apps/room/lang/ja.json: new words; checked by check_system_map and help/language checks.
- apps/room/help/th.html, apps/room/help/en.html, apps/room/help/zh.html, apps/room/help/ja.html: one Help line about the button; checked by help checks.
- config/system_map.json, tools/system_map.py, qc/checks/check_system_map.py: data, builder, check.
- tools/systems.py, docs/systems.json, docs/systems/app-gacha.md, docs/systems/bench.md, docs/systems/fw-core.md, docs/systems/hub-apps.md, docs/systems/installer.md: ownership and generated headers; checked by check_systems.
- qc/data/scope.json: every branch runs check_system_map; checked by check_system_map itself.
- docs/changelog/entries/2027-01-01-system-map.md, docs/CHANGELOG.md, docs/changelog/looks/system-map.json: change log and picture record.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fb472e1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/room/help/en.html` | - | modified | not run | af3daec4 |
| `apps/room/help/ja.html` | - | modified | not run | af3daec4 |
| `apps/room/help/th.html` | - | modified | not run | af3daec4 |
| `apps/room/help/zh.html` | - | modified | not run | af3daec4 |
| `apps/room/index.html` | - | modified | not run | af3daec4 |
| `apps/room/lang/ja.json` | - | modified | not run | 053631a1 |
| `apps/room/lang/th.json` | - | modified | not run | 053631a1 |
| `apps/room/lang/zh.json` | - | modified | not run | 053631a1 |
| `apps/room/map.html` | - | added | not run | d0537fd8 |
| `apps/room/map.js` | - | added | not run | ca447567 |
| `apps/room/map.json` | - | added | not run | 053631a1 |
| `apps/room/room.css` | - | modified | not run | d0537fd8 |
| `config/system_map.json` | - | added | not run | 053631a1 |
| `docs/CHANGELOG.md` | - | modified | not run | bb9256a6 |
| `docs/changelog/entries/2027-01-01-system-map.md` | - | added | not run | bb9256a6 |
| `docs/changelog/looks/system-map.json` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | af3daec4 |
| `docs/systems/agents.md` | - | modified | not run | a4cd2f00 |
| `docs/systems/app-gacha.md` | - | modified | not run | af3daec4 |
| `docs/systems/app-voice.md` | - | modified | not run | a4cd2f00 |
| `docs/systems/bench.md` | - | modified | not run | af3daec4 |
| `docs/systems/fw-core.md` | - | modified | not run | af3daec4 |
| `docs/systems/hub-apps.md` | - | modified | not run | af3daec4 |
| `docs/systems/hub.md` | - | modified | not run | a4cd2f00 |
| `docs/systems/installer.md` | - | modified | not run | af3daec4 |
| `docs/systems/qc.md` | - | modified | not run | a4cd2f00 |
| `qc/checks/check_system_map.py` | - | added | not run | 053631a1 |
| `qc/data/scope.json` | - | modified | not run | ca447567 |
| `tools/system_map.py` | - | added | not run | 053631a1 |
| `tools/systems.py` | - | modified | not run | 053631a1 |

## Facts found
- The map is generated: `tools/system_map.py build` -> `apps/room/map.json`; hand-written descriptions live in `config/system_map.json`.
- Screenshots 2027-01-01 (QC hub, headless Edge): 1280 and 390 px, console errors 0, no sideways scroll; refreshed after `map.js` edit (`docs/changelog/looks/system-map.json`, 14 shots, cross-vendor reviewed and all 8 notes answered).
- `check_voice_move` + `check_voice_settings` failed once under 96% CPU during parallel `--changed` QC, then passed 50/50 in isolation (53.7s).

## Done
- System map builder, UI, 4-lang strings/Help, `systems.py which` impact output, and Round 1/2 review fixes committed (`af3daec4`..`a4cd2f00`); `check_system_map` passed 16/16.
- Updated `docs/changelog/looks/system-map.json` (14 fresh screenshots + cross-vendor review + 8 answers) and recorded `Plan decision:` under `## Plan review`.

## Next
1. Run `python qc/run_qc.py --changed --quiet` to verify green, update File status verification, push `claude/system-map`, and open a draft PR with label `auto-merge` for AI Watch independent review.

## Blocked
- nothing

## Tried
- Tried 2027-01-01 20:23:49 claude (normal): a code change - failed: still red: check_web_skills

## Plan review
- Round 1, codex: CHANGES
  - The map assigns Reconize’s `/api/people` to Hub and Hub’s `/api/play` to Studio. Resolve Hub routes from the existing API index, use partner contracts for external calls, and test both assignments.
  - Voice-triggered prizes appear as a Gacha → Voice pairing with no API. Hub processes `/api/voice/ask` and calls `gacha().dispense()`. Show that path so the impact view includes Voice.
  - The launch guide omits Room’s supported standalone route and leaves Faces’ required Reconize installation out of its opening checklist. Derive both from the existing runtime rules.
  - `--changed` can skip `check_system_map` after a Voice-only edit, even though the builder scans Voice. Wire the check into branch QC and verify selection with an app-only change.
  - Desktop selection replaces the focused SVG link. Preserve focus across selection and add a keyboard test that verifies users can reach the selected part’s details.
- Round 1 answers (claude, all five fixed; check_system_map 13 passed):
  - A call the Hub does not answer now goes to the caller's outside program (faces /api/people -> reconize); /api/play and /api/seqsteps are the Hub's.
  - voice -> gacha by /api/voice/ask is on the map (config/system_map.json "calls").
  - Room has its --alone route; a part that needs an outside program says it must be installed.
  - check_system_map is in alwaysRunInBranch, tested with an app-only change.
  - The ring keeps keyboard focus after a choice; tested in a real browser.
- Round 2, claude: CHANGES
  - I checked the builder, the check and the config against the code. Four problems are serious enough to need changes:
  - 1. **`impact` on `main_python/main.py` names nothing.** Lines 157 and 168 of `tools/system_map.py` both skip `main.py`, and no `web/home` file gets added. So `systems.py which main_python/main.py` prints no "affects" line. That file holds most Hub routes, for example `/api/voice/ask` at `main_python/main.py:1946`. It should name the Hub and the callers of its routes. Add a test for this case.
  - 2. **The round-1 answer on Hub routes is only partly done.** `served` (`system_map.py:99`) counts any `"/api/x"` text in `main_python`. That includes the Hub page's own calls in `main_python/web/home` and docstrings, not only real routes. The list of real routes already exists in `main_python/api_index.json`, built by `tools/api_index.py`. Use that list, as codex asked.
  - 3. **Calls with no owner are dropped without a warning** (`system_map.py:104-106`). Voice calls Ollama at `/api/tags` and `/api/generate` (`apps/voice/local_ai.py:102,107`). Those calls match no part, so the local AI is missing from the map and from voice's "to open" list. `check_system_map` should fail on any unassigned call, and the local AI should be added as an outside program.
  - 4. **The check is slow on every branch.** `check_system_map` is in `alwaysRunInBranch` (`qc/data/scope.json:29`), so every branch runs it, even docs-only ones. Each run starts a Hub plus a headless browser for up to 20 s. Keep the quick stale-map test on every branch. Run the browser part only when `apps/room/map.*` or `room.css` change.
  - 5. **`tools/systems.py:329` now rebuilds the whole map inside `which`.** The rules tell every AI to run `which` before reading code. Catch errors there so a map bug can never break `which`, and add a test that checks the "affects" line.
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2 answers (claude):
  - 1 fixed: `impact` on `main_python/main.py` names the Hub and the parts that call its routes; tested.
  - 2 fixed: served routes come from `main_python/api_index.json` plus the Hub's Python files, not the Hub page.
  - 3 fixed: an unowned call is reported as lost and the check fails on it; Ollama is on the map as an outside program.
  - 4 fixed: the browser part runs only when `apps/room/map.*` or `room.css` change.
  - 5 fixed: `which` catches map errors and prints "affects: unknown"; the "affects" line is tested.
Plan decision: gemini:ai-watch - keep the current plan and implementation; all 5 Round 1 (codex) and 5 Round 2 (claude) findings are implemented and verified by check_system_map (16 passed).
