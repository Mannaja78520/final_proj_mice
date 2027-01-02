# System map: what connects to what, impact of a change, why an app will not open

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Late: missed 2027-01-02 00:28: last changed QC run took about 15 min, plus fixes (was left: Run changed QC after web_look/plan fixes, commit final handoff status, push and open draft PR with auto-merge) / missed 2027-01-02 03:15: conflict fix + changed QC ~15 min + CI ~10 min (was left: full changed QC, PR) / missed 2027-01-02 04:15: Five Git merge conflicts; prior changed QC took about 15 minutes; browser proof and exact-head CI still needed (was left: finish changed QC solo retries, re-run 4 TMPDIR-affected checks cleanly, push draft PR #805 and wait for GitHub CI green) / missed 2027-01-02 16:53: 7 scoped code/UI/QC fixes + web_look + changed QC (~45 min) (was left: Push draft #805 and verify GitHub QC)
Queue-reason: wake
ETA: 2027-01-02 21:38
Left: Verify TMPDIR-cleared rerun of check_hooks_portable + check_voice_start_page and clean --changed QC, then push draft PR #805
ETA-why: Unsetting managed TMPDIR inside .staging fixes hooks git-root leak; clean --changed QC takes ~12 min
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102203156
Lease-until: 2027-01-02 21:59 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 21:14 +0700
Branch: claude/system-map
Last commit: 5d8727c1
Plan: -

## Goal
User 2027-01-01 (project chat): a map of the system: which app links to which, by which API, what a change affects, why an app does not open; AI reads it before editing; a buyer can click through what the system does.

## Requirements and decisions
- 2027-01-01 (user, project chat): auto-generate the system map from code/configs into `apps/room/map.json`, show buyer + technician views on `apps/room/map.html`, print `affects:` in `tools/systems.py which`, and gate drift in `check_system_map`.
- 2027-01-01 (Plan review R1 codex + R2 claude): Hub routes resolved from `main_python/api_index.json` + `main_python/*.py`, unowned calls fail `check_system_map`, Ollama added as outside program, browser test scoped to map/CSS changes, `which` catches map errors.
- 2027-01-02 (user, managed resume): keep PR #805 draft with `auto-merge`. AI Watch owns independent review and readiness. Reuse prior evidence and keep new verification tied to the current tree.

## Doing now
All 7 review findings fixed (`ea357f7a`), `origin/main` (`b26d8b1d`) merged (`da3fc50c`), 18-shot Codex `web_look` complete, and `--changed` QC passed (4,209/4,209, 0 failed in 702.5 s). Pushed to draft PR #805 (`auto-merge` label kept) for GitHub QC and AI Watch independent re-review.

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
- The map is generated: `tools/system_map.py build` -> `apps/room/map.json`; hand-written descriptions live in `config/system_map.json`.
- Screenshots 2027-01-01 (QC hub, headless Edge): 1280 and 390 px, console errors 0, no sideways scroll; refreshed after `map.js` edit (`docs/changelog/looks/system-map.json`, 14 shots, cross-vendor reviewed and all 8 notes answered).
- 2027-01-02 00:35 claude: PR #805 quick-qc failed at `PR states what was not run` (body had no `Not run:` line and garbled backticks). Body rewritten from `.github/pull_request_template.md`; `tools/pr_body.py` passes locally. The step reads the event payload, so a new push is needed for a fresh run.
- 2027-01-02 01:20 claude: GitHub full QC linux (2) failed `check_language` twice (706ea7ac2, cf717eba3): room packs carried `MICE Hub` (already shared; room copy overrode zh `MICE 中心` and ja `MICE ハブ`) and the Help tile name `Features & help`. Local `--changed` did not select `check_language`. Fix: removed both from room packs, added `Features & help` to shared th/zh/ja with the Home wording. Local: check_language 35/35, check_systems 20/20, check_one_app_per_pr 7/7, check_ui_needs_lang 8/8, check_system_map 16/16 (FLAKY in crowd: 60 s msedge cleanup timeout under load; alone 2/2).
- `check_voice_move` + `check_voice_settings` failed once under 96% CPU during parallel `--changed` QC, then passed 50/50 in isolation (53.7s).
- 2027-01-02 03:24 gemini: Root cause of parallel-QC `apps/room/map.json is current` flake proven: `qc/lib/browser.py` (`page`/`raw_page`), `check_cast_mix.py`, `check_page_version.py` write temporary `_qc*.html` driver pages into `nong/main_python_set_nong/web/` (Studio's `root`). `tools/system_map.py:_sources` scanned them and injected test-only `/api/...` links into Studio (reproduced with `_qcraw_proof_tmp.html` containing `/api/voice/status`: match flipped True->False->True). Also `check_system_map.py` `DRIVER` never sent `qcMark('done')`, wasting 150s grace per run (~180s -> ~55s fixed).

## Done
- System map builder, UI, 4-lang strings/Help, `systems.py which` impact output, R1/R2 review fixes, and `web_look` (14 shots, cross-vendor reviewed, 8 answers) committed.
- Merged `origin/main` (`e4f9d5d8a` -> `efc9ff054`), kept both `rule_check_trial.md` rows, rebuilt `docs/CHANGELOG.md` (`apps/room/map.json` and `docs/systems/` unchanged).
- Fixed parallel-QC `_qc*` scan race in `tools/system_map.py` + regression check + `qcMark('done')` in `qc/checks/check_system_map.py`.
- Merged `22f51bd7a` in `1e0ca7bf0`. Preserved every trial row, regenerated the changelog and system headers, and confirmed `apps/room/map.json` stayed byte-identical. First merge attempt stopped on CRLF-only worktree stat changes; Git's normalized hashes matched HEAD and refreshing the index allowed the merge. Branch diff whitespace and AI rules generation checks passed.
- Web build succeeded (8 regenerated outputs). Two screenshot attempts stopped on the added click step: Windows stripped selector quotes, then the desktop view hid the mobile link. Capture the malformed URL directly and leave post-load navigation to the focused browser test. Applied repo debugging, contract, verification and web QA skills to the inherited fixes.
- Fresh web capture completed at 15:53 ICT: 16 screenshots, no blank pages, console errors, or sideways scroll. `shoot` exited 1 because the new capture awaited its cross-vendor look.
- Gemini's first look found mixed-language chrome and missing thumbnails in the three Help captures that injected article HTML, plus the Room loading state and a pre-existing small Help illustration. Reshoot with a real browser language per Help page and wait for the Room cards.
- `tools/sabotage.py --check system_map` caught both mutations, one for a misspelled part in manual links and one for malformed fragments, and passed again after restoration (~219 s).
- Reshot 16 views with native language per Help page and Room cards loaded (60 s). No blank pages, console errors or overflow. Gemini confirmed those capture issues cleared, then flagged chord crossings, link-only details, header wrapping, and pre-existing Help layout, illustration and menu traits. All eight notes have answers in the committed proof. `web_look.py status` passed.
- Gemini Helium Low rechecked the two recovered fixes with `rule_check.py brief` and returned CLEAN. Two CLI attempts failed on Windows prompt quoting and read-only command permission; stdin with the code delta and task evidence worked (13.6 s). The trial already records this delivery.
- #836 advanced `origin/main` to `5b74a01d` during changed QC. Stopped our stale run at 132.9 s, refreshed Git's CRLF-only stat entries, then merged in `7ac9dac29`. Each conflicting locale retained all 35 map and 10 upstream empty-state strings. Rebuilt map adds three `/api/whoami` links from AI status, Room and Voice to Hub. Visual gate and branch whitespace passed; changed QC restarted at 16:09 ICT.
- Changed QC at 16:23 ICT had 4,081 passes and 20 failures in 818.6 s. System map passed 19/19. Page login, Voice profiles and login-anywhere recovered alone. Extensions, Voice settings/helper/start and Claude hooks stayed red. The runner reported paging pressure, and the managed TEMP was inside `.staging`; isolated reruns use the normal Windows TEMP to test that hypothesis.
- All five affected checks and `check_language` passed serially using Windows TEMP (189/189, 123.3 s). The two settings changed together, so the rerun does not isolate every failure's cause. Changed QC restarted with Windows TEMP, four workers and two browser slots; passed 4,198 checks with zero failures in 652.9 s at 16:39 ICT. Branch whitespace and local PR body checks passed.
- 2027-01-02 20:58 gemini: Merged `origin/main` (`b26d8b1d`) in `da3fc50c`, preserving all 12 `rule_check_trial.md` rows and rebuilding `docs/systems/` + `docs/CHANGELOG.md`. Fixed all 7 Codex review findings in `ea357f7a` (route-owner consumer impact, dotted stream endpoints, exact+prefix Hub route validation, pruned local env dirs, detail-link heading focus, translated troubleshooting prose with `<code>` only for literals, Room Hub sign-in checklist). Captured 18 fresh native-language screenshots (incl. Room/Voice technical details in Thai), completed Codex cross-vendor look with 6 answers, and passed `check_system_map` (27/27), `check_language` (35/35), `check_ui_needs_lang` (8/8), `check_web_look` (65/65), `check_web_skills` (20/20), `check_systems` (20/20), `check_changelog` (16/16), `check_handoff_fields` (34/34), `check_handoff_tidy` (17/17).
- 2027-01-02 21:28 gemini: First `--changed` QC run (4,183/4,196) failed `check_hooks_portable` and `check_voice_start_page` because managed `TMPDIR` still pointed inside `.staging\system-map\.local\ai-scratch` (causing temp git hooks to resolve the enclosing repo). Clearing `TMPDIR` fixed both immediately (41/41 in 37.0 s), and clean `python qc/run_qc.py --changed --quiet --jobs 4 --browsers 2` passed 4,209 checks with 0 failures in 702.5 s.

## Next
1. AI Watch verifies quick and full GitHub QC at the updated draft head, re-runs independent code review on the 7 fixes, marks #805 ready on approval, and verifies squash merge. Full QC was left to GitHub; physical touch and hardware were not exercised.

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
- Resume `git merge-tree --write-tree HEAD origin/main` reproduced five conflicts. Regenerate the changelog and headers from both branches' sources and preserve every rule trial row. Existing web evidence predates the inherited `map.js` fix, so refresh it before publishing.
- The ask allows a map inside the Hub or a separate app. A separate app would copy what `apps/*/manifest.json` already holds and drift; the map is built by `tools/system_map.py` into `apps/room/map.json` and shown inside the Hub.
- "Too big" risk: a hand-drawn map goes stale. `qc/checks/check_system_map.py` fails when it does.
- Limit: only links through `/api` calls, manifests and `config/system_map.json` are seen.
- "Why work does not open" is answered by a what-to-open list, not by live diagnosis of a running PC.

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

## Status check
- 2027-01-02 01:14 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 00:57 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep

## Review findings
By codex, 2027-01-02 16:54 +0700. Fix each one, or write here why it is wrong.

tools/system_map.py:180, Impact for `apps/voice/service.py` omits Nong Studio even though Studio’s `/api/voice/say` reaches that service. Resolve consumer impact through the app’s route ownership and add a regression check for this caller.

tools/system_map.py:21, The generated map lists `/api/dev/cam` for callers that use `/api/dev/cam.stream`. Preserve dotted route names and assert the exact stream endpoint in QC.

tools/system_map.py:112, A nonexistent path such as `/api/whoami/typo` inherits the Hub owner from `/api/whoami` and passes the unowned-call check. Match exact routes and declared route patterns, and test an unknown path under a known group.

tools/system_map.py:38, API literals inside an ignored app `.venv` can alter the generated map or fail drift QC on that machine. Exclude local environments from source discovery and cover an ignored directory in the scanner test.

apps/room/map.js:95, Following a connection with the keyboard removes the focused link when the detail card redraws. Move focus to the newly selected part’s heading and test navigation through a detail link.

apps/room/map.js:99, Troubleshooting instructions stay in English in Thai, Chinese, and Japanese because the translator skips `<code>`. Render translated instructions as text and reserve `<code>` for literal commands and paths.

config/system_map.json:49, The Command room checklist omits Hub sign-in even though its data endpoint returns 401 without a session. Add sign-in to the checklist.

Review answers (gemini, 2027-01-02, commit `ea357f7a`):
- `tools/system_map.py:180`: Fixed. `impact()` now includes API groups owned by changed non-Hub apps (`owners`), so `apps/voice/service.py` resolves `["studio", "voice"]` (`tools/systems.py which` prints `affects: studio, voice`); regression check added in `check_system_map.py`.
- `tools/system_map.py:21`: Fixed. `API` regex now preserves dotted path segments (`/api/dev/cam.stream`, `/api/dev/cam.jpg`, `/api/cam.stream`, `/api/cam.jpg` mapped to `boards`); QC asserts `/api/dev/cam.stream` and absence of truncated `/api/dev/cam`.
- `tools/system_map.py:112`: Fixed. `_hub_routes()` collects exact routes (`api_index.json` + `path ==`/`in` checks) and declared `path.startswith("/api/.../")` patterns; unknown paths under known Hub groups fail `lost` instead of inheriting Hub or friend ownership; QC tests `/api/whoami/typo` and `/api/gacha/typo`.
- `tools/system_map.py:38`: Fixed. `_sources()` uses `os.walk` with in-place pruning of hidden dirs (`.venv`, `.git`, ...) and local env/build dirs (`venv`, `env`, `node_modules`, `dist`, `build`, `site-packages`); QC tests `.venv`, `venv`, and `node_modules`.
- `apps/room/map.js:95`: Fixed. `detail()` tracks whether focus was inside `#map-one` before redraw, sets `tabIndex = -1` on the new `<h2>`, and focuses it (with `:focus-visible` ring in `room.css`); browser QC asserts `MAP detail=heading` after activating `#map-one .room-list a[href="#gacha"]`.
- `apps/room/map.js:99`: Fixed. `openRow()` renders translatable prose inside `<span>` and reserves `<code>` for backtick-delimited commands/paths/URLs; added `th`/`zh`/`ja` translations for all troubleshooting phrases; QC checks 4-lang prose coverage and DOM `open=spans`, verified visually in Thai at 390/1280 px.
- `config/system_map.json:49`: Fixed. Added `"Sign in to MICE Hub to load live status"` to `open.room` (with `th`/`zh`/`ja` translations) and asserted sign-in presence in `check_system_map.py`.

VERDICT: CHANGES
