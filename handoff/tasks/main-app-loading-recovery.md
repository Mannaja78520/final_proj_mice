# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Late: missed 2026-12-30 03:30: only a generated file conflicts; review round about 30-60 min (was left: AI Watch re-review of draft PR 764, then ready and merge) / missed 2026-12-31 20:00: Eight merge conflicts and the independent review queue determine delivery time (was left: merge main (CHANGELOG conflict), QC, push, AI Watch re-review, merge)
ETA: 2027-01-02 10:30
Left: AI Watch independent review of draft #764, then ready, CI, squash merge, verify on origin/main
ETA-why: all checks green on c326c29f9; review queue timing unknown, full QC about 20-30 min
Queue-reason: wake
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270102091045
Lease-until: 2027-01-02 10:06 +0700
Status: doing
Waiting-for:
After:
Updated: 2027-01-02 09:23 +0700
Branch: claude/main-app-loading-recovery
Last commit: d4ac400b
Plan: main-app-loading-recovery

## Goal
Keep Main usable during app launch, fix the verified cause of blank screens, and reuse a friendly animated loading state in related apps.

## Requirements and decisions
- User 2026-12-28: start after Photobooth APOE warning. Keep Main visible until target app is ready; repeated click reuses in-flight attempt + elapsed time; show app name, looping loader, true progress when known, reduced motion, accessible status; prolonged wait/failure offers Try again and Back to Main; retry starts new attempt and ignores stale results.
- Decision 2026-12-29 (claude): no blank tab first; ready app blocked by pop-up rule gets one Open button. Share `MICE.Wait` across Main waits and compatible apps (Photobooth, APOE, All-Jao; Faces `ensure()` deferred).
- User 2027-01-02: keep PR #764 draft with `auto-merge`; AI Watch owns independent hard review, readiness, CI and squash-merge verification on `origin/main`. Hardware pause (`lab-hardware-1023.md`) stays active.

## Objections
- 2027-01-02 codex/claude (resolved): Hub-only All-Jao play (ADR 0001), Stop guard across sweeps+cleanup, 10 s All-Jao recovery + guest contrast tokens, merged main conflicts, trimmed task file under 150 lines.
- 2027-01-02 gemini (review fix): checked `main_python/partner_launch.py:329`, `hub_api_apps.py:65-67,224-238,341-352`, `check_stop_chooser.py:152-168`, CI `linux (8)` run 53234237811. Claude's finding is real (guest flood on `/api/partners/start?view=guest` DoS'd all apps for 180 s). Objected to naive global FIFO eviction (guest flood on `all-jao` could evict a stopped staff app's ID): split into per-app `_attempts[pid]` and `_halted[pid]` capped at `ATTEMPT_LIMIT` by dropping oldest. Also trimmed this file from 153 lines (`linux (8)` failure) and merged `#827`.

## Doing now
2027-01-02 gemini: merged `origin/main` (#827, clean), fixed Claude's `partner_launch.py:329` review finding with per-app `_attempts`/`_halted` eviction (never refuses starts, isolates apps, preserves halted IDs under post-Stop traffic), removed unused `"Too many app launch attempts..."` string in en/th/ja/zh, updated `check_stop_chooser.py` and changelog, rebuilt `dist/MiceHub.exe`, recorded `flash_lite` rule-check trial (CLEAN), restored `## Plan review` markers for `check_plan_first` (changed QC 3873/3874 before restore). Next: final changed QC, release lease, push draft PR #764.
Prior rounds (full history in `git log -p -- handoff/tasks/main-app-loading-recovery.md`): Codex review rounds 1-4 + 7 review-fix items fixed (`eff5ae14`, `699afbfa`), 12 screenshots Gemini GOOD (`e945562a`), `check_board_frame` mount wait (`f5a7c408`), merged #818-#825 with green changed QC (3864/3864).

## Facts found
- Main (installed Hub, 127.0.0.1:8642) launches Photobooth, Photobooth APOE, Faces (Reconize), All-Jao (`config/partners.json`). Old `MICE.Partner.open()` opened `about:blank` before polling `/api/partners/start` (measured 16.1 s white tab, once ~150 s; 0 console errors).
- Second fault (proven): Stop (`POST /api/stop/chosen`) left killed `Popen` in `partner_launch._procs`, causing next Open to fail in 0.6 s with "stopped on its own".
- `shared/web/MICE.css` lives in nearly-full board flash: new styles go in `MICE-ui.js`. Status text translates by English key with `{}` slots inside `.statline`/`[role=status]` (`MICE-lang.js`).

## Plan
1. Server (`partner_launch.py`, `stop_chooser.py`, `hub_api_apps.py`): guard Stop through sweeps+cleanup, forget exited procs, bound per-app active/halted launch IDs without refusing opens (`check_stop_chooser`).
2. UI (`MICE-ui.js`, `MICE-lang.js`, `apps/all-jao/index.html`): shared `MICE.Wait` with looping loader, elapsed time, real progress, reduced motion, 30 s / 10 s recovery (Try again + Back), pop-up fallback Open button, single attempt reuse; en/th/ja/zh strings + 4-lang Help; browser check `check_wait_open`; draft PR #764 with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c098509b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/all-jao/help/en.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/help/ja.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/help/th.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/help/zh.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/index.html` | share visitor and staff recovery, including abandonment and Hub-only play | modified | check_wait_open pass | 699afbfa |
| `dist/MiceHub.exe` | locally rebuilt packaged Hub | modified | final PyInstaller build passed; excluded from commit per packaging rules | uncommitted |
| `docs/CHANGELOG.md` | rebuild with per-app attempt cap note | modified | check_changelog pass (focused 324/324) | d4ac400b |
| `docs/HUB_API.md` | built by tools/api_index.py (all-jao start takes try) | modified | check_api_index pass | c69d67d9 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md` | update entry for per-app attempt cap eviction | added | check_changelog pass (focused 324/324) | d4ac400b |
| `docs/changelog/looks/main-app-loading-recovery.json` | refresh proof for loader and All-Jao Help | added | 12 screenshots, Gemini GOOD with no findings | e945562a |
| `docs/experiments/rule_check_trial.md` | record checker trial rows (latest: gemini flash_lite CLEAN on d4ac400bd) | modified | 0 found, 0 real | uncommitted |
| `docs/friend/all_jao_help_package/help/en.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/friend/all_jao_help_package/help/ja.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/friend/all_jao_help_package/help/th.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/friend/all_jao_help_package/help/zh.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/systems.json` | shared-web lists check_wait_open | modified | systems build; changed QC | c69d67d9 |
| `docs/systems/hub-apps.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `docs/systems/hub.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `docs/systems/motion-smooth.md` | - | modified | not run | e0236583 |
| `docs/systems/qc.md` | rebuilt with both branches' checks | modified | systems build and changed QC pass | e0236583 |
| `docs/systems/shared-web.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `main_python/api_index.json` | built by tools/api_index.py | modified | check_api_index pass | c69d67d9 |
| `main_python/hub_api_apps.py` | /api/partners/start and /api/all-jao/start pass try to start() | modified | check_stop_chooser 27/27; check_wait_open jao_try | c69d67d9 |
| `main_python/partner_launch.py` | per-app active/halted ID caps with oldest-drop eviction; Stop guard; keep surviving parts | modified | check_stop_chooser + check_partner_launch + check_partner_resume pass (324/324) | d4ac400b |
| `main_python/stop_chooser.py` | hold the launch guard through both sweeps and cleanup | modified | check_stop_chooser pass | eff5ae14 |
| `main_python/web/help.html` | built Help with the new step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `main_python/web/help/parts/hub.html` | one Help step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `promt.md` | AI Watch prompt log, not this task's file | modified | not committed | uncommitted |
| `qc/checks/check_board_frame.py` | - | modified | not run | f5a7c408 |
| `qc/checks/check_partners.py` | keep the deliberately malformed registry out of other checks' processes | modified | check_partners and check_local_program pass | eff5ae14 |
| `qc/checks/check_stop_chooser.py` | cover Stop interleavings, resume, per-app active/halted caps without refusal, expiry | modified | check_stop_chooser pass (focused 324/324) | d4ac400b |
| `qc/checks/check_wait_open.py` | cover real progress, stale poll counts, navigation and All-Jao visitor timeout | added | check_wait_open pass | 699afbfa |
| `qc/data/usability_apps.js` | set the staff page's path and query in the fixture | modified | Node fixture pass | eff5ae14 |
| `shared/web/MICE-lang.js` | node(): write a {} status text only when it changes (identity en entries crashed the tab) | modified | probe2.py crash with old file, none with new; wait_check.py 28/28 | 1d1052c2 |
| `shared/web/MICE-ui.js` | real progress, lifecycle cancellation and stale results for Partner waits | modified | check_wait_open pass | 699afbfa |
| `shared/web/lang/en.json` | identity entries for recovery messages (removed unused Too-many string) | modified | check_language pass (focused 324/324) | d4ac400b |
| `shared/web/lang/help/en.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/ja.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/zh.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/ja.json` | recovery messages (removed unused Too-many string) | modified | check_language pass (focused 324/324) | d4ac400b |
| `shared/web/lang/th.json` | recovery messages (removed unused Too-many string) | modified | check_language pass (focused 324/324) | d4ac400b |
| `shared/web/lang/zh.json` | recovery messages (removed unused Too-many string) | modified | check_language pass (focused 324/324) | d4ac400b |

## Next
AI Watch: after worker `auto-20270102091045` exits, independently re-review draft PR #764. On approval, mark ready, follow quick/full QC and squash merge, then verify on `origin/main`.
Follow-ups (not this PR): packaged Stop->Open smoke test once hardware pause lifts; Faces `ensure()` (`apps/faces/index.html`) + Voice `openReconize` loader; `#stat` unbroken-error wrap in flash `MICE.css`; unexplained 150 s white tab (not repeated); non-emulated browser pop-up block.

## Blocked
None.

## Plan review
- Round 1, codex: CHANGES. Answered 2026-12-29 23:20: door before tab, stale drop, Admin 30 s / All-Jao 15 s, Faces deferred, `forget()` keeps live parts.
- Round 2, codex: CHANGES. Answered 23:45: Open now inside click, Admin shares attempt, `playHere()` 5 s, Stop halts `try`; browser check + exe rebuild done in round 4.
Plan decision: claude - plan round 1 points 1 to 5 and round 2 points 1 to 4 fixed with proofs; round 2 points 5 and 6 done in round 4 (check_wait_open; exe built, runtime paused).

## Tried
- Tried 2027-01-02 05:45:45 codex (hard): a code change - failed: still red: check_stop_chooser
- Tried 2027-01-02 05:48:57 codex (architect): a code change - failed: still red: check_wait_open
- Tried 2027-01-02 05:49:58 codex (architect): a code change - failed: still red: check_wait_open
- Tried 2027-01-02 05:50:45 codex (architect): a code change - failed: still red: check_wait_open
- Stronger 2027-01-02 06:00:02 claude (architect): claude answered as advisor, model opus

## Review findings
By claude, 2027-01-02 08:47 +0700 (VERDICT: CHANGES):
- `main_python/partner_launch.py:329`: global 1024-ID cap refused new starts for 180 s (guest DoS via `/api/partners/start?view=guest`).
  - Fixed by gemini 2027-01-02: split into per-app `_attempts[pid]` (active) and `_halted[pid]` (stopped), each capped at `ATTEMPT_LIMIT` by dropping the oldest entry on overflow. `start()` never refuses on capacity, flooding one app cannot affect another, and post-Stop traffic cannot evict stopped IDs. Removed unused `"Too many app launch attempts..."` string from `shared/web/lang/{en,th,ja,zh}.json` and updated `qc/checks/check_stop_chooser.py`.
