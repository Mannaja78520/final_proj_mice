# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-29 23:30
Left: shared Wait UI in MICE-ui.js, Partner open/retry rewrite, stop forgets process, words in 4 languages, Help, tests, QC, draft PR
ETA-why: cause proven by browser repro; one shared file plus a server fix, similar UI tasks took 2 to 2.5 h
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20261229205525
Lease-until: 2026-12-29 22:00 +0700
Status: doing
Waiting-for:
After:
Updated: 2026-12-29 21:16 +0700
Branch: claude/main-app-loading-recovery
Last commit: 18e46343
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
1. 2026-12-29: verified Photobooth APOE delivery via Kittifirst/Photobooth-APOE#34, merged to main at 72a127eded3b9a7c53ecd0231311011f1adfa4b4. The cross-repo After gate has been cleared so AI Watch can dispatch this task.
2. Once eligible, fetch main and trace click, launch response, readiness, navigation, and first render. Compare successful and blank launches, capture timings and browser/server errors, and verify the cause before changing behavior. Check overlap with app-switcher-1223 without taking its branch.
3. Plan file ownership from the subsystem map and existing shared UI. Review readiness and recovery semantics before implementation. Keep rollout scoped to relevant shared consumers and split independent changes only where that reduces risk.
4. Verify slow, failed, successful, repeated-click, retry, stale-response, and return-to-Main cases. Verify related consumers, mobile/desktop, keyboard and reduced motion. Use fake camera if applicable. Complete four-language UI and Help, changelog, changed QC, independent review, and merged delivery.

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
| `promt.md` | - | modified | not run | uncommitted |

## Next
After verified delivery of photobooth-apoe-start-attention, reproduce the Main blank-screen symptom and identify the first failing step in the launch and render path.

## Blocked
ETA unknown until a managed worker is available and reproduces the issue.
