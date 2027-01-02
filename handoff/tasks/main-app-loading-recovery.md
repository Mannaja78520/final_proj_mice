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
Lease-until: 2027-01-02 09:55 +0700
Status: doing
Waiting-for:
After:
Updated: 2027-01-02 09:10 +0700
Branch: claude/main-app-loading-recovery
Last commit: a151f858
Plan: main-app-loading-recovery

## Goal
Keep Main usable during app launch, fix the verified cause of blank screens, and reuse a friendly animated loading state in related apps.

## Requirements and decisions
- User chat, 2026-12-28: begin only after Photobooth APOE warning is delivered. Keep Main visible until the target app is ready. A repeated click must reuse the in-flight attempt and its elapsed time.
- Respond immediately with the app or operation name and a small looping animation. Use true progress when measurable. Support reduced motion and accessible status updates.
- On prolonged wait or failure, show Try again and Back to Main. A deliberate retry starts a new attempt. Cancel or ignore stale results after leaving or retrying.
- Decision 2026-12-29 (claude, from user words "stay on the same page until the app is ready"): no blank tab first. A browser blocks a tab opened after a long wait, so a ready app that could not open by itself gets one Open button. Reversible.
- Share the loading UI with Main waits and relevant related apps. Identify compatible existing entry points and shared assets before selecting consumers. Keep readiness and retry behavior under the owning operation.
- 2027-01-02 user continuation: keep PR #764 draft with `auto-merge`; AI Watch owns the independent hard review, readiness, CI and merge follow-through. Verify the squash merge on `origin/main`. The existing hardware pause still applies.

## Objections
- 2027-01-02 review-fix round, PR #764: a direct game URL cannot report prizes as required by ADR 0001. On a Hub proxy failure the launcher should offer retry and keep the Hub route. A Stop must guard both process sweeps and cleanup, while allowing other apps to start.
- 05:46 review-fix round: `apps/all-jao/index.html` allows 15 s of start polling, so a 30 s recovery timer can miss ordinary slow launches. Show recovery after 10 s for staff and visitors to retain the 15 s start limit. The desktop visitor screenshot also exposed pale-on-pale Retry and low-contrast slow text under the mixed guest and staff themes. Use guest palette tokens for that stage.
- 2027-01-02 codex, PR #764 and `git merge-tree --write-tree HEAD origin/main`: the old green checks cover 476d7b42. Current draft 3625f869 conflicts with d06802073 in generated changelog and QC docs and six translation files. Merge and verify each side's strings before handing the resulting head to AI Watch.
- GitHub records removal of `auto-merge` on 2027-01-01 by the repository account. The 2027-01-02 instruction explicitly requests a labeled draft. Restore the label after pushing the green checkpoint and leave readiness to AI Watch. Hardware smoke testing stays paused per `lab-hardware-1023.md`.
- 2027-01-02 claude, full-qc run 53223485491: the only failure was `check_handoff_first`, this file at 194 lines over the 150 limit. Shortened it; older rounds stay in git history. No objection to the ask itself.

## Doing now
2027-01-02 claude: full-qc linux (2) on 2345a48b failed only `check_handoff_first` (this file over 150 lines). Merged origin/main (#823, clean), shortened this file (older rounds: `git log -p -- handoff/tasks/main-app-loading-recovery.md`), changed QC, push, then AI Watch review. Evidence kept (details in git history of this file):
1. 2026-12-30 claude: Codex code review round 4 (7 points) answered in c69d67d9; CI fixes check_plan_first and check_browser_budget in 476d7b42; all 12 checks green at 476d7b42.
2. 2027-01-02 codex: merged d06802073 (c9713f9ad, disjoint translation keys kept). Changed QC 3494/3494 in 618.7 s. Fixed the seven Codex review findings (dispositions in ## Review findings); focused checks 182/182 in 35.8 s; `tools/sabotage.py` caught each regression in check_stop_chooser and check_wait_open. Gemini marked 12 screenshots GOOD (390/1280 px, four Help languages, fake camera). GPT-6 Luna rule trial CLEAN. PyInstaller build passed; packaged runtime paused (hardware pause). `check_partners` now writes its malformed registry to a temp file via `MICE_PARTNERS` (it broke Host checks in parallel CI, run 53207856209).
3. 2027-01-02 claude: merged #819 (b0032d968, rule_check_trial rows kept). `check_board_frame` raced TopBar mount (failed 4/10 alone); it now waits for `header.topbar[data-mounted]`, 6/6 pass (f5a7c408). No product change. `check_dev_tools` twice left its own sabotage mutation in `tools/ai_panel.py` after a failed restore under load (cause unproven, guess Windows file lock); removed byte-for-byte, alone 106/106. This branch does not touch those files.
4. Merged #821/#822 (e1b735f31), systems rebuilt (a1697530e). Changed QC 3862/3862 in 582.3 s.
5. 2027-01-02 08:3x claude: merged #823 (9a2a702fc, clean); changed QC on 0ccac6f72: 3863 pass, 0 fail in 591.6 s; `check_handoff_first` alone 199/199.
6. CI on 4d66f83bd: quick-qc and linux (8) red only on stale `docs/systems/motion-smooth.md` and `qc.md` (main moved: #815, #824). Merged, rebuilt (e0236583a); changed QC 3864 pass, 0 fail in 792.8 s. Merged #818 (ead7bd454, rule_check_trial rows from both sides kept); changed QC 3864/3864 in 602.3 s. Merged #825 (a151f858f, `docs/systems/motion-smooth.md` regenerated); changed QC 3864/3864 in 593.6 s. Finding: each main PR that adds a check makes the generated systems counts stale here, so CI needs a fresh merge each time.
Files, why and checks: see ## File status.

## Facts found
- Source chat: Codex session 2026-12-28 19:26 +0700 (cwd E:/final_proj/mice). "Main" = the installed MICE Hub (installer folder `Main`), live on 127.0.0.1:8642. Apps from Main that need a start: Photobooth, Photobooth APOE, Faces (Reconize), All-Jao (config/partners.json).
- Path: Main card -> /app/photobooth-apoe/ (hub page, loads fast) -> "Open booth screen" -> `MICE.Partner.open()` (shared/web/MICE-ui.js). open() opens `about:blank` in a new tab inside the click (pop-up rule), then polls POST /api/partners/start every 2 s up to 120 s, then POST /api/partners/enter, then sets the tab URL.
- Measured 2026-12-29 (headless Chrome, live Main, script .local/repro/timeline.py): new tab stays `about:blank` (white, no text) the whole start: 16.1 s; API-only start 30.2 s; one run about 150 s (cause not found, not repeated in 2 later runs). Main's status line says "starting" but the person is looking at the white tab. Reloading about:blank shows nothing. This matches the user report (white, refresh does nothing, long).
- Second fault, proven: after Main's Stop (POST /api/stop/chosen) the next Open fails in 0.6 s: "the part 1 part of Photobooth APOE stopped on its own (exit 0) - see the log", and the tab closes. partner_launch._procs keeps the killed Popen; stop_chooser.choose never clears it. The click after that works.
- No console errors in any run. APOE server needs no camera (partners.json hasCamera false); browser runs used fake camera flags.
- shared/web/MICE.css is compiled into board flash (nearly full): new look goes into MICE-ui.js injected style, like VISITOR_LOOK.
- Status text is translated by English key with {} slots, only inside .statline or [role=status] (MICE-lang.js).

## Plan
1. Server: partner_launch.forget(keys); stop_chooser.choose calls it for the apps it stopped. Test in qc. Shared `MICE.Wait` in MICE-ui.js: app or operation name, small looping animation, elapsed seconds, optional real progress, role=status, reduced motion, Try again and Back to Main slots.
3. Partner.open(): no blank tab. Main stays visible with Wait. One attempt per Partner: a repeated click reuses it and its elapsed time. Slow (30 s) shows Try again and Back to Main; failure shows them too. Try again starts a new attempt; the old result is ignored. When ready: open the tab; if the browser blocks the pop-up (no click for over 5 s), show one "Open {} ↗" button.
4. Consumers: Photobooth, Photobooth APOE (PartnerPage, admin entry), guest Stage.say, All-Jao keep their contract (open() resolves to the address or ""). Faces keeps the same open() contract, but its page-load `ensure()` (apps/faces/index.html) shows Reconize inside the page with its status line, not in a tab: no blank tab there, and moving it to MICE.Wait is a follow-up, not this PR. Words in en/th/ja/zh, Help for photobooth pages, changelog, changed QC, browser check 360/768/1440, keyboard, reduced motion, draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 28f75f8f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/all-jao/help/en.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/help/ja.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/help/th.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/help/zh.html` | describe waiting and retry through the Hub | modified | not run | eff5ae14 |
| `apps/all-jao/index.html` | share visitor and staff recovery, including abandonment and Hub-only play | modified | check_wait_open pass | 699afbfa |
| `dist/MiceHub.exe` | locally rebuilt packaged Hub | modified | final PyInstaller build passed; excluded from commit per packaging rules | uncommitted |
| `docs/CHANGELOG.md` | rebuild the entry with review changes and browser evidence | modified | rebuilt; changed QC in progress | f5a7c408 |
| `docs/HUB_API.md` | built by tools/api_index.py (all-jao start takes try) | modified | check_api_index pass | c69d67d9 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md` | update the single entry for recovery repair, scope and browser proof | added | changed QC in progress | f5a7c408 |
| `docs/changelog/looks/main-app-loading-recovery.json` | refresh proof for loader and All-Jao Help | added | 12 screenshots, Gemini GOOD with no findings | e945562a |
| `docs/experiments/rule_check_trial.md` | record the checker trial | modified | GPT-6 Luna CLEAN, 0 findings at eff5ae146 | d0282f89 |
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
| `main_python/partner_launch.py` | guard both sweeps and automatic resume, bound launch ID retention, keep surviving parts | modified | check_stop_chooser pass | eff5ae14 |
| `main_python/stop_chooser.py` | hold the launch guard through both sweeps and cleanup | modified | check_stop_chooser pass | eff5ae14 |
| `main_python/web/help.html` | built Help with the new step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `main_python/web/help/parts/hub.html` | one Help step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `promt.md` | AI Watch prompt log, not this task's file | modified | not committed | uncommitted |
| `qc/checks/check_board_frame.py` | - | modified | not run | f5a7c408 |
| `qc/checks/check_partners.py` | keep the deliberately malformed registry out of other checks' processes | modified | check_partners and check_local_program pass | eff5ae14 |
| `qc/checks/check_stop_chooser.py` | cover Stop interleavings, resume, IDs, expiry and the bound | modified | check_stop_chooser pass | eff5ae14 |
| `qc/checks/check_wait_open.py` | cover real progress, stale poll counts, navigation and All-Jao visitor timeout | added | check_wait_open pass | 699afbfa |
| `qc/data/usability_apps.js` | set the staff page's path and query in the fixture | modified | Node fixture pass | eff5ae14 |
| `shared/web/MICE-lang.js` | node(): write a {} status text only when it changes (identity en entries crashed the tab) | modified | probe2.py crash with old file, none with new; wait_check.py 28/28 | 1d1052c2 |
| `shared/web/MICE-ui.js` | real progress, lifecycle cancellation and stale results for Partner waits | modified | check_wait_open pass | 699afbfa |
| `shared/web/lang/en.json` | identity entries for the three new recovery messages | modified | not run | eff5ae14 |
| `shared/web/lang/help/en.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/ja.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/zh.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/ja.json` | three new recovery messages | modified | not run | eff5ae14 |
| `shared/web/lang/th.json` | three new recovery messages | modified | not run | eff5ae14 |
| `shared/web/lang/zh.json` | three new recovery messages | modified | not run | eff5ae14 |

## Next
AI Watch: when worker `auto-20270102051329` exits, independently review the updated draft PR #764. On approval, mark it ready, follow quick/full QC on that head and squash merge, then verify the merge commit on `origin/main`. The worker must exit before `_check_ended` enters `_follow_merge` and invokes the review gate. Keep Track/Queue active until merged evidence is available.

Follow-ups, not in this PR:
- Packaged Stop then Open smoke test on a PC with no hardware pause: a second hub sweeps the network and probes known boards (scan_modules, route_probe_loop have no off switch).
- Faces' page-load `ensure()` (apps/faces/index.html) to use MICE.Wait with slow state and Try again.; apps/voice/app.js openReconize still opens about:blank first (asserted by qc/checks/check_voice_reconize.py).
- The page head #stat line does not wrap a very long unbroken error (864 px sideways at 360 px; same on origin/main; MICE.css lives in board flash).
- One measured 150 s white tab on 2026-12-29 was not explained and did not repeat.; Open now in a real browser that blocks the tab: only emulated (check_wait_open, wait_check.py).

## Blocked
None.

## Plan review
- Round 1, codex: CHANGES. All answered 2026-12-29 23:20: (1) no about:blank before /enter: `_send` asks the door first; (2) `_send` drops a superseded attempt (case 10); (3) Admin gets the 30 s slow state and a run token (case 11), All-Jao gives up at 15 s; (4) Faces page-load start narrowed out (follow-up); (5) `forget()` keeps parts still alive (check_stop_chooser).
- Round 2, codex: CHANGES. Answered 23:45: (1) Open now opens its tab inside the click (case 12); (2) Admin shares the `going` attempt (case 13); (3) `playHere()` gives up after 5 s (case 14); (4) each Open sends `try`, Stop halts it; (5) repo browser check and (6) exe rebuild deferred then; both done in round 4 below.
Plan decision: claude - plan round 1 points 1 to 5 and round 2 points 1 to 4 fixed with proofs; round 2 points 5 and 6 first deferred, then done in the round 4 code review (repo browser check; exe built, not run as a hub during the hardware pause).

## Tried
- Tried 2027-01-02 05:45:45 codex (hard): a code change - failed: still red: check_stop_chooser
- Tried 2027-01-02 05:48:57 codex (architect): a code change - failed: still red: check_wait_open
- Tried 2027-01-02 05:49:58 codex (architect): a code change - failed: still red: check_wait_open
- Tried 2027-01-02 05:50:45 codex (architect): a code change - failed: still red: check_wait_open
- Stronger 2027-01-02 06:00:02 claude (architect): claude answered as advisor, model opus

## Review findings
By claude, 2027-01-02 08:47 +0700. Fix each one, or write here why it is wrong.

I found one problem I am over 80% sure of. I checked the seven earlier codex findings against the code, and all seven are fixed as the task file says.

- `main_python/partner_launch.py:329`: the launch ID table holds at most 1024 IDs across all apps. When it is full, `start()` refuses every new ID for up to 180 s.
  - **Who can fill it:** a visitor with no login. `/api/partners/start?view=guest` passes `start_refused()` when the Hub Origin is present and the app is ticked for visitors (`main_python/hub_api_apps.py:65-67`).
  - **Effect:** one phone on the venue WiFi sends 1024 POSTs with random `try` values. After that, every Open fails with "Too many app launch attempts" for 3 minutes. This hits every app, staff included. Before this PR there was no such limit.
  - **Fix:** when the table is full, drop the oldest entry (`next(iter(_attempts))`) instead of refusing. The table is already in expiry order, so the oldest entry is first. Another option: keep a limit per app and refuse only the caller that is over it. In both cases, update the full-table test in `qc/checks/check_stop_chooser.py`.

I read the code only. I ran no checks and did not test this attack; both steps above come from reading the two lines cited.

VERDICT: CHANGES
