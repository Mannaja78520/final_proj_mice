# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-29 23:30
Left: shared Wait UI in MICE-ui.js, Partner open/retry rewrite, stop forgets process, words in 4 languages, Help, tests, QC, draft PR
ETA-why: cause proven by browser repro; one shared file plus a server fix, similar UI tasks took 2 to 2.5 h
Queue-reason: token limit, turn 2
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20261229222142
Lease-until: 2026-12-29 23:08 +0700
Status: doing
Waiting-for:
After:
Updated: 2026-12-29 22:23 +0700
Branch: claude/main-app-loading-recovery
Last commit: d00a3585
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
1. 2026-12-29 22:00 claude: plan steps 1-5 implemented, browser-verified and committed on claude/main-app-loading-recovery. Next: changed QC, push, draft PR with auto-merge, track CI.

Files, why, how each is checked:
- `shared/web/MICE-ui.js`: new `MICE.Wait`, `Partner.open` without a blank tab, `restart`, `PartnerPage.admin/visit`, `Stage.box`. Checked by .local/repro/wait_check.py (28 cases), real_open.py, worst.py, shift.py, check_partner_launch, check_faces_app, check_old_browser.
- `shared/web/MICE-lang.js`: `node()` writes a `{}` status text only when it changed; the 8 identity English entries made the wait's status line re-translate itself every tick and crash the tab. Checked by .local/repro/probe2.py (crash with old file, none with new) and wait_check.py 28/28.
- `apps/all-jao/index.html`: `openGames` and the guest `look` use the same wait. Checked by wait_check.py case 8 and web_look.
- `main_python/partner_launch.py`: `forget(pids)`, so the Stop list does not leave dead process records. Checked by check_stop_chooser (fails with the call switched off).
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
4. Consumers: Photobooth, Photobooth APOE (PartnerPage, admin entry), guest Stage.say, Faces, All-Jao keep their contract (open() resolves to the address or "").
5. Words in en/th/ja/zh, Help for photobooth pages, changelog, changed QC, browser check 360/768/1440, keyboard, reduced motion, draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 66369893

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/all-jao/index.html` | openGames/look use MICE.Wait, no blank tab | modified | wait_check.py case 8; web_look | 4e7b69d2 |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md` | - | added | not run | uncommitted |
| `docs/changelog/looks/main-app-loading-recovery.json` | look record | added | web_look status complete | 4e7b69d2 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `main_python/partner_launch.py` | forget(pids) | modified | check_stop_chooser (fails with fix off) | 4e7b69d2 |
| `main_python/stop_chooser.py` | choose() calls partner_launch.forget | modified | check_stop_chooser | 4e7b69d2 |
| `main_python/web/help.html` | - | modified | not run | 4e7b69d2 |
| `main_python/web/help/parts/hub.html` | - | modified | not run | 4e7b69d2 |
| `promt.md` | - | modified | not run | uncommitted |
| `qc/checks/check_stop_chooser.py` | stopped app is forgotten | modified | pass on, fail off | 4e7b69d2 |
| `shared/web/MICE-lang.js` | node(): write a {} status text only when it changes (identity en entries crashed the tab) | modified | probe2.py crash with old file, none with new; wait_check.py 28/28 | 1d1052c2 |
| `shared/web/MICE-ui.js` | MICE.Wait; Partner.open/_go/_again/_send; restart; PartnerPage admin/visit; Stage.box | modified | wait_check.py 28/28; real_open.py 18.5 s; worst/shift; check_partner_launch, check_faces_app, check_old_browser | 1d1052c2 |
| `shared/web/lang/en.json` | 8 identity entries for check_ui_needs_lang | modified | wait_check.py 28/28 | 1d1052c2 |
| `shared/web/lang/help/en.json` | - | modified | not run | 4e7b69d2 |
| `shared/web/lang/help/ja.json` | - | modified | not run | 4e7b69d2 |
| `shared/web/lang/help/zh.json` | - | modified | not run | 4e7b69d2 |
| `shared/web/lang/ja.json` | - | modified | not run | 4e7b69d2 |
| `shared/web/lang/th.json` | - | modified | not run | 4e7b69d2 |
| `shared/web/lang/zh.json` | - | modified | not run | 4e7b69d2 |

`promt.md` is AI Watch's prompt log, not this task's file: not committed.

## Next
Changed QC, push, draft PR labelled auto-merge (AI Watch has it reviewed), track CI to merge. Follow-ups, not in this PR:
- apps/voice/app.js openReconize still opens about:blank first (asserted by qc/checks/check_voice_reconize.py).
- The page head #stat line does not wrap a very long unbroken error (864 px sideways at 360 px; same on origin/main; MICE.css lives in board flash).
- One measured 150 s white tab on 2026-12-29 was not explained and did not repeat.
- In .local/repro/real_open.py the tab opened by itself at 18.5 s although the script emulates the 5 s click rule; why is not known. The Open now path is proven in wait_check.py case 2 (mocked start, emulated rule), not yet in a real browser that blocks the tab.

## Blocked
None.
