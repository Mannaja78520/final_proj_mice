# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-30 00:30
Left: plan review round 2, retake look, changed QC, push, draft PR, CI
ETA-why: Codex plan review found 4 real gaps; fixed and re-proven 36/36, remaining steps took about 45 min last round
Queue-reason: token limit, turn 2
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20261229222142
Lease-until: 2026-12-29 23:48 +0700
Status: doing
Waiting-for:
After:
Updated: 2026-12-29 23:15 +0700
Branch: claude/main-app-loading-recovery
Last commit: 4bf937ac
Plan: main-app-loading-recovery

## Goal
Keep Main usable during app launch, fix the verified cause of blank screens, and reuse a friendly animated loading state in related apps.

## Requirements and decisions
- User chat, 2026-12-28: begin only after Photobooth APOE warning is delivered. Keep Main visible until the target app is ready. A repeated click must reuse the in-flight attempt and its elapsed time.
- Respond immediately with the app or operation name and a small looping animation. Use true progress when measurable. Support reduced motion and accessible status updates.
- On prolonged wait or failure, show Try again and Back to Main. A deliberate retry starts a new attempt. Cancel or ignore stale results after leaving or retrying.
- Decision 2026-12-29 (claude, from user words "stay on the same page until the app is ready"): no blank tab first. A browser blocks a tab opened after a long wait, so a ready app that could not open by itself gets one Open button. Reversible.
- Share the loading UI with Main waits and relevant related apps. Identify compatible existing entry points and shared assets before selecting consumers. Keep readiness and retry behavior under the owning operation.

## Doing now
1. 2026-12-29 23:55 claude: both Codex plan rounds answered (8 fixes with proofs, 2 follow-ups), look complete, changed QC 2686/2686 pass. Next: push, draft PR labelled auto-merge, track CI; AI Watch has another AI review it.

Files, why, how each is checked:
- `shared/web/MICE-ui.js`: new `MICE.Wait`, `Partner.open` without a blank tab, `restart`, `PartnerPage.admin/visit`, `Stage.box`. Checked by .local/repro/wait_check.py (28 cases), real_open.py, worst.py, shift.py, check_partner_launch, check_faces_app, check_old_browser.
- `shared/web/MICE-lang.js`: `node()` writes a `{}` status text only when it changed; the 8 identity English entries made the wait's status line re-translate itself every tick and crash the tab. Checked by .local/repro/probe2.py (crash with old file, none with new) and wait_check.py 28/28.
- `apps/all-jao/index.html`: `openGames` and the guest `look` use the same wait. Checked by wait_check.py case 8 and web_look.
- `main_python/partner_launch.py`: `forget(pids)`, so the Stop list does not leave dead process records. Checked by check_stop_chooser (fails with the call switched off).
- `main_python/hub_api_apps.py`: `/api/partners/start` passes the page's `try` attempt to `partner_launch.start`, so a Stop ends that attempt. Checked by check_stop_chooser and wait_check.py.
- `main_python/stop_chooser.py`: `choose()` calls `forget` for the stopped apps. Checked by check_stop_chooser.
- `qc/checks/check_stop_chooser.py`: the regression test for the item above.
- `shared/web/lang/{en,th,ja,zh}.json`: the 8 new words. Checked by check_language, check_ui_needs_lang, and Thai shown in the browser.
- `main_python/web/help/parts/hub.html` and the built `main_python/web/help.html`: one Help step. `shared/web/lang/help/{en,ja,zh}.json`: its translations. Checked by tools/help_texts.py and web_look.
- `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md`, `docs/CHANGELOG.md`, `docs/changelog/looks/main-app-loading-recovery.json`: change log and look record. Checked by changelog check and web_look status.

## Facts found
- Source chat: Codex session 2026-12-28 19:26 +0700 (cwd E:/final_proj/mice). "Main" = the installed MICE Hub (installer folder `Main`), live on 127.0.0.1:8642. Apps from Main that need a start: Photobooth, Photobooth APOE, Faces (Reconize), All-Jao (config/partners.json).
- Path: Main card -> /app/photobooth-apoe/ (hub page, loads fast) -> "Open booth screen" -> `MICE.Partner.open()` (shared/web/MICE-ui.js). open() opens `about:blank` in a new tab inside the click (pop-up rule), then polls POST /api/partners/start every 2 s up to 120 s, then POST /api/partners/enter, then sets the tab URL.
- Measured 2026-12-29 (headless Chrome, live Main, script .local/repro/timeline.py): new tab stays `about:blank` (white, no text) the whole start: 16.1 s; API-only start 30.2 s; one run about 150 s (cause not found, not repeated in 2 later runs). Main's status line says "starting" but the person is looking at the white tab. Reloading about:blank shows nothing. This matches the user report (white, refresh does nothing, long).
- Second fault, proven: after Main's Stop (POST /api/stop/chosen) the next Open fails in 0.6 s: "the part 1 part of Photobooth APOE stopped on its own (exit 0) - see the log", and the tab closes. partner_launch._procs keeps the killed Popen; stop_chooser.choose never clears it. The click after that works.
- No console errors in any run. APOE server needs no camera (partners.json hasCamera false); browser runs used fake camera flags.
- shared/web/MICE.css is compiled into board flash (nearly full): new look goes into MICE-ui.js injected style, like VISITOR_LOOK.
- Status text is translated by English key with {} slots, only inside .statline or [role=status] (MICE-lang.js).

## Plan
1. Server: partner_launch.forget(keys); stop_chooser.choose calls it for the apps it stopped. Test in qc.
2. Shared `MICE.Wait` in MICE-ui.js: app or operation name, small looping animation, elapsed seconds, optional real progress, role=status, reduced motion, Try again and Back to Main slots.
3. Partner.open(): no blank tab. Main stays visible with Wait. One attempt per Partner: a repeated click reuses it and its elapsed time. Slow (30 s) shows Try again and Back to Main; failure shows them too. Try again starts a new attempt; the old result is ignored. When ready: open the tab; if the browser blocks the pop-up (no click for over 5 s), show one "Open {} ↗" button.
4. Consumers: Photobooth, Photobooth APOE (PartnerPage, admin entry), guest Stage.say, All-Jao keep their contract (open() resolves to the address or ""). Faces keeps the same open() contract, but its page-load `ensure()` (apps/faces/index.html) shows Reconize inside the page with its status line, not in a tab: no blank tab there, and moving it to MICE.Wait is a follow-up, not this PR.
5. Words in en/th/ja/zh, Help for photobooth pages, changelog, changed QC, browser check 360/768/1440, keyboard, reduced motion, draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 66369893

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/all-jao/index.html` | openGames/look use MICE.Wait, no blank tab; playHere gives up after 5 s | modified | wait_check.py 42/42 (cases 8, 11, 14); web_look complete; changed QC pass | d455425e |
| `docs/CHANGELOG.md` | built from the entry | modified | changelog check in changed QC pass | d455425e |
| `docs/PLAN.html` | QC status line written by run_qc (not committed) | modified | not committed | uncommitted |
| `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md` | change-log entry | added | changelog check in changed QC pass | d455425e |
| `docs/changelog/looks/main-app-loading-recovery.json` | look record | added | web_look status complete | 4bf937ac |
| `docs/plan_state.js` | QC status line written by run_qc (not committed) | modified | not committed | uncommitted |
| `main_python/hub_api_apps.py` | /api/partners/start passes try to start() | modified | check_stop_chooser 25/25; wait_check.py 42/42 | d455425e |
| `main_python/partner_launch.py` | forget(pids) keeps live parts, halts the stopped attempt; start(attempt) | modified | check_stop_chooser 25/25 (fails with fix off) | d455425e |
| `main_python/stop_chooser.py` | choose() calls partner_launch.forget | modified | check_stop_chooser | 4e7b69d2 |
| `main_python/web/help.html` | built Help with the new step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `main_python/web/help/parts/hub.html` | one Help step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `promt.md` | AI Watch prompt log, not this task's file | modified | not committed | uncommitted |
| `qc/checks/check_stop_chooser.py` | stopped app is forgotten | modified | pass on, fail off | d455425e |
| `shared/web/MICE-lang.js` | node(): write a {} status text only when it changes (identity en entries crashed the tab) | modified | probe2.py crash with old file, none with new; wait_check.py 28/28 | 1d1052c2 |
| `shared/web/MICE-ui.js` | MICE.Wait; Partner.open/_go/_again/_send (no blank tab, stale presses dropped, Open now inside the click); restart; try id; PartnerPage admin/visit; Stage.box | modified | wait_check.py 42/42; agent-browser click-through; web_look complete; changed QC 2686/2686 | d455425e |
| `shared/web/lang/en.json` | identity entries for new words | modified | check_language, check_ui_needs_lang pass | d455425e |
| `shared/web/lang/help/en.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/ja.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/zh.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/ja.json` | new words | modified | check_language pass | d455425e |
| `shared/web/lang/th.json` | new words | modified | check_language pass; Thai shown in wait_check case 4 | d455425e |
| `shared/web/lang/zh.json` | new words | modified | check_language pass | d455425e |

`promt.md` is AI Watch's prompt log, not this task's file: not committed.

## Next
Changed QC, push, draft PR labelled auto-merge (AI Watch has it reviewed), track CI to merge. Follow-ups, not in this PR:
- MiceHub.exe rebuild and a packaged smoke test of the Stop fix (installed Main gets the Python change at its next install).
- Faces' page-load `ensure()` (apps/faces/index.html) to use MICE.Wait with slow state and Try again.
- A repo QC browser check for MICE.Wait: the 36 cases live in .local/repro/wait_check.py (Playwright, live Main with routes); the repo browser harness (qc/lib/browser.py) has no route mocking.
- apps/voice/app.js openReconize still opens about:blank first (asserted by qc/checks/check_voice_reconize.py).
- The page head #stat line does not wrap a very long unbroken error (864 px sideways at 360 px; same on origin/main; MICE.css lives in board flash).
- One measured 150 s white tab on 2026-12-29 was not explained and did not repeat.
- In .local/repro/real_open.py the tab opened by itself at 18.5 s although the script emulates the 5 s click rule; why is not known. The Open now path is proven in wait_check.py case 2 (mocked start, emulated rule), not yet in a real browser that blocks the tab.

## Blocked
None.

## Plan review
- Round 1, codex: CHANGES
  - Paired booths still open `about:blank` before `/api/partners/enter` returns. Wait for the entry URL before opening the tab. [MICE-ui.js](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/shared/web/MICE-ui.js:925)
  - `_send()` ignores whether its attempt was superseded. A delayed booth reply can open the old destination or replace the newer admin wait with an error. Test switching buttons while `/enter` is pending. [MICE-ui.js](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/shared/web/MICE-ui.js:955)
  - Bookmarked Admin and All-Jao show recovery actions only after failure. Add a slow-state check that verifies Try again and Back to Main appear while the request is pending. [Admin](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/shared/web/MICE-ui.js:992), [All-Jao](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/apps/all-jao/index.html:85)
  - Faces starts Reconize on page load through `ensure()`, bypassing the shared wait and recovery UI. Cover that entry point or narrow the plan’s claim. [Faces](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/apps/faces/index.html:244)
  - Stop forgets every selected process record even if termination fails. Keep live records so the next Open cannot start a duplicate, and test both successful and failed stops. [Stop chooser](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/main_python/stop_chooser.py:98), [launch guard](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/main_python/partner_launch.py:296)
- Answer to round 1 (claude, 2026-12-29 23:20):
  1. Agreed. `_send(which, where, run)` now asks the door first and calls `window.open(target)`, so no tab ever starts at `about:blank`; a blocked tab still gets Open now, which asks the door again. Proof: wait_check.py case 9 records every `window.open` address.
  2. Agreed. `_send` returns null without opening or writing an error when its attempt is done or no longer `this.going`. Proof: case 10 (door delayed 3 s, Open booth then Open admin: one tab, at admin, no error).
  3. Agreed for Admin: `admin()` now has the 30 s slow state with Try again and back to the hub, and a run token so a dropped attempt cannot `location.replace` later. Proof: case 11. All-Jao needs no change: its start gives up at 15 s (`startWait: 15000`) with Try again and back to the hub, before the 30 s mark; case 11 checks that path.
  4. Narrowed: plan step 4 no longer claims Faces' page-load start; follow-up listed under ## Next.
  5. Agreed. `forget()` drops only parts that ended (waits up to 2 s for a killed tree); a part still alive keeps its record. Proof: check_stop_chooser has both a stopped and a still-running part.
- Round 2, codex: CHANGES
  - Open now** still awaits `/api/partners/enter` before opening the tab. A slow reply can exhaust click activation again. Use a synchronous click handoff and test it with a delayed reply. [MICE-ui.js](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/shared/web/MICE-ui.js:931)
  - Bookmarked Admin and the visible Open booth button track attempts separately. A late Admin reply can still navigate the page after the user chooses the booth. Test that switch with Admin pending. [MICE-ui.js](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/shared/web/MICE-ui.js:997)
  - All-Jao’s 15-second limit covers startup polling. Its `/play/all-jao/` fetch has no timeout, so a stalled response can leave both launch paths waiting without recovery actions. [All-Jao](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/apps/all-jao/index.html:66)
  - A launch already polling can restart an app immediately after Stop clears its process record. Test Stop during startup and invalidate the pending attempt. [Stop chooser](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/main_python/stop_chooser.py:98), [launch loop](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/shared/web/MICE-ui.js:842)
  - Commit a browser regression for the launch and retry paths. The existing QC harness can load test HTML and stub API calls in-page. [Browser harness](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/qc/lib/browser.py:476)
  - Rebuild and smoke-test `MiceHub.exe`. The live browser check swaps in JavaScript, leaving the packaged Python Stop fix unverified. [Build spec](/E:/final_proj/MICE/wt_claude-main-app-loading-recovery/MiceHub.spec:56)
- Answer to round 2 (claude, 2026-12-29 23:45):
  1. Agreed. Open now opens its tab inside the click and then sends it to the door's address. Proof: wait_check.py case 12 (blocked tab rule, door 6 s).
  2. Agreed. `admin()` now holds the partner's `going` attempt, so a button press drops it. Proof: case 13.
  3. Agreed. `playHere()` gives up after 5 s (AbortController, Chrome 66+). Proof: case 14 (play page never answers).
  4. Agreed. Each Open attempt sends `try`; `forget()` marks the attempt that launched the parts as halted, and `start()` refuses a halted attempt with "{} was stopped from the Stop list." (4 languages). A new Open is a new attempt and starts normally. Proof: check_stop_chooser.
  5. Not in this PR (follow-up). Reason: the 42 browser cases run in Playwright with routed answers; qc/lib/browser.py raw_page serves pages from the Studio web folder, not the hub's shared/web, so porting needs a harness change of its own.
  6. Not in this PR. Reason: the tracked MiceHub.exe has not been rebuilt in any PR since 2026-08-20 although main_python changed in many; the installer builds it. The Python fix is proven by check_stop_chooser; a packaged smoke test would start real partner apps beside the live Main.
Plan decision: claude - points 1 to 4 fixed with proofs; points 5 and 6 recorded as follow-ups with the reasons above, after two rounds.

