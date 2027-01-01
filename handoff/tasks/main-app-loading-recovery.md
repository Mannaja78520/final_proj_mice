# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Late: missed 2026-12-30 03:30: only a generated file conflicts; review round about 30-60 min (was left: AI Watch re-review of draft PR 764, then ready and merge) / missed 2026-12-31 20:00: Eight merge conflicts and the independent review queue determine delivery time (was left: merge main (CHANGELOG conflict), QC, push, AI Watch re-review, merge)
ETA: unknown
Left: AI Watch independent review, GitHub QC, merge and origin/main verification
ETA-why: Review starts after this managed worker exits; reviewer and CI availability determine the finish time
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270102044051
Lease-until:
Status: doing
Waiting-for:
After:
Updated: 2027-01-02 05:07 +0700
Branch: claude/main-app-loading-recovery
Last commit: 31f804c5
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
- 2027-01-02 codex, PR #764 and `git merge-tree --write-tree HEAD origin/main`: the old green checks cover 476d7b42. Current draft 3625f869 conflicts with d06802073 in generated changelog and QC docs and six translation files. Merge and verify each side's strings before handing the resulting head to AI Watch.
- GitHub records removal of `auto-merge` on 2027-01-01 by the repository account. The 2027-01-02 instruction explicitly requests a labeled draft. Restore the label after pushing the green checkpoint and leave readiness to AI Watch. Hardware smoke testing stays paused per `lab-hardware-1023.md`.

## Doing now
1. 2026-12-30 01:05 claude: Codex code review (round 4, CHANGES, 7 points) answered in c69d67d9: 6 fixed with proofs, the exe built but not run (reason in ## Review findings). Changed QC 3338/3339 (web_look then retaken and answered, check_web_look and check_board_frame pass alone).
2. 2026-12-30 02:15 claude: CI on 507ddc71 failed check_plan_first (Plan decision line lost while shortening) and check_browser_budget (90 s window < 94 s of waits); fixed in 476d7b42. Changed QC 3339/3339 (check_board_frame flaky in crowd, green alone). PR #764 all 12 checks green at 476d7b42, still draft + auto-merge. Next: AI Watch has the draft reviewed again, then ready, merge, check on origin/main.
3. 2026-12-31 19:20 claude: PR #764 conflicted with main (#763) only in docs/CHANGELOG.md. Merged origin/main (ad272753), rebuilt changelog and docs/systems/qc.md (count 641->642). Changed QC 3340/3341: check_board_frame rgb.html head failed in crowd, 19/19 alone (same flaky pattern as item 2). Next: push, CI, AI Watch re-review.

4. 2027-01-02 codex: the first merge was refused on six working files. Normalized hashes matched HEAD, so refreshed only their index entries without staging content. Preserved the pre-existing QC plan snapshot in stash 892ec3ab; prompt log stays unstaged. Reconciled d06802073 in c9713f9ad: both sides had disjoint translation keys, preserved in all six conflicted files; changelog, systems docs and web rebuilt. The launch code and layouts match the prior PR head.
5. 05:04 +0700, changed QC on c9713f9ad: 3494 pass, 0 fail in 618.7 s (`qc/last_run.log`). Includes app launch browser tests 20/20, Stop 27/27, web look 65/65, and UI language/Help coverage 8/8. Python emitted escape-sequence warnings and openpyxl applied its default workbook style. Existing 390/1280 px browser evidence remains in the changelog. No additional real-camera or packaged Hub run during the hardware pause.
6. The rule checker trial using gemini-helium-low could not run its read-only Git command in headless mode. GPT-6 Luna checked the same diff and handoff from a prepared file and returned CLEAN (0 findings), recorded in 31f804c53. AI Watch's independent hard review is separate. `plan.py handoff` found no row for this id; the managed board and this task keep the next action.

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
1. Server: partner_launch.forget(keys); stop_chooser.choose calls it for the apps it stopped. Test in qc.
2. Shared `MICE.Wait` in MICE-ui.js: app or operation name, small looping animation, elapsed seconds, optional real progress, role=status, reduced motion, Try again and Back to Main slots.
3. Partner.open(): no blank tab. Main stays visible with Wait. One attempt per Partner: a repeated click reuses it and its elapsed time. Slow (30 s) shows Try again and Back to Main; failure shows them too. Try again starts a new attempt; the old result is ignored. When ready: open the tab; if the browser blocks the pop-up (no click for over 5 s), show one "Open {} ↗" button.
4. Consumers: Photobooth, Photobooth APOE (PartnerPage, admin entry), guest Stage.say, All-Jao keep their contract (open() resolves to the address or ""). Faces keeps the same open() contract, but its page-load `ensure()` (apps/faces/index.html) shows Reconize inside the page with its status line, not in a tab: no blank tab there, and moving it to MICE.Wait is a follow-up, not this PR.
5. Words in en/th/ja/zh, Help for photobooth pages, changelog, changed QC, browser check 360/768/1440, keyboard, reduced motion, draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d0680207

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/all-jao/index.html` | openGames/look use MICE.Wait, no blank tab; playHere gives up after 5 s; Open now uses Wait.openNow; whole-open slow state, Try again restarts, run token, head ready | modified | check_wait_open 20/20 (jao_*); wait_check.py 42/42; changed QC (see PR) | c69d67d9 |
| `docs/CHANGELOG.md` | rebuilt with both branches' entries | modified | changelog build and changed QC pass | c69d67d9 |
| `docs/HUB_API.md` | built by tools/api_index.py (all-jao start takes try) | modified | check_api_index pass | c69d67d9 |
| `docs/PLAN.html` | generated local QC status | modified | excluded from commit | uncommitted |
| `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md` | change-log entry | added | changelog check in changed QC pass | c69d67d9 |
| `docs/changelog/looks/main-app-loading-recovery.json` | look record | added | web_look complete (round 4 after c69d67d9; 8 notes answered: none from this branch) | 507ddc71 |
| `docs/experiments/rule_check_trial.md` | record the checker trial | modified | GPT-6 Luna CLEAN, 0 findings | 31f804c5 |
| `docs/plan_state.js` | generated local QC status | modified | excluded from commit | uncommitted |
| `docs/systems.json` | shared-web lists check_wait_open | modified | systems build; changed QC | c69d67d9 |
| `docs/systems/hub-apps.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `docs/systems/hub.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `docs/systems/qc.md` | rebuilt with both branches' checks | modified | systems build and changed QC pass | b559ea8c |
| `docs/systems/shared-web.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `main_python/api_index.json` | built by tools/api_index.py | modified | check_api_index pass | c69d67d9 |
| `main_python/hub_api_apps.py` | /api/partners/start and /api/all-jao/start pass try to start() | modified | check_stop_chooser 27/27; check_wait_open jao_try | c69d67d9 |
| `main_python/partner_launch.py` | forget(pids) keeps live parts, halts every attempt that asked; _ended() under _lock at entry and before Popen | modified | check_stop_chooser 27/27; 2 fail with the old file | c69d67d9 |
| `main_python/stop_chooser.py` | choose() calls partner_launch.forget | modified | check_stop_chooser | 4e7b69d2 |
| `main_python/web/help.html` | built Help with the new step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `main_python/web/help/parts/hub.html` | one Help step | modified | help_texts; changed QC pass | 4e7b69d2 |
| `promt.md` | AI Watch prompt log, not this task's file | modified | not committed | uncommitted |
| `qc/checks/check_stop_chooser.py` | stopped app is forgotten; Stop ends every waiting attempt | modified | pass on, fail off | c69d67d9 |
| `qc/checks/check_wait_open.py` | new browser check: 20 cases on the real APOE and All-Jao pages | added | 20/20; 7 fail with old page files, allowed_stat fails with the head fix off | 476d7b42 |
| `qc/data/usability_apps.js` | All-Jao stub partner has opts | modified | check_usability_states pass | c69d67d9 |
| `shared/web/MICE-lang.js` | node(): write a {} status text only when it changes (identity en entries crashed the tab) | modified | probe2.py crash with old file, none with new; wait_check.py 28/28 | 1d1052c2 |
| `shared/web/MICE-ui.js` | MICE.Wait (+ openNow); Partner.open/_go/_again/_send; restart; try id (also on startPath); handoff() tab text; one Open now tab; head ready after Open now; PartnerPage admin/visit; Stage.box | modified | check_wait_open 20/20; wait_check.py 42/42; agent-browser click-through; web_look complete; changed QC | c69d67d9 |
| `shared/web/lang/en.json` | identity entries for new words | modified | check_language, check_ui_needs_lang pass | 425a0563 |
| `shared/web/lang/help/en.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/ja.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/help/zh.json` | Help step translation | modified | check_language in changed QC pass | 4e7b69d2 |
| `shared/web/lang/ja.json` | new words | modified | check_language pass | 425a0563 |
| `shared/web/lang/th.json` | new words | modified | check_language pass; Thai shown in wait_check case 4 | 425a0563 |
| `shared/web/lang/zh.json` | new words | modified | check_language pass | 425a0563 |

## Next
AI Watch: when worker `auto-20270102044051` exits, independently review the updated draft PR #764. On approval, mark it ready, follow quick/full QC on that head and squash merge, then verify the merge commit on `origin/main`. The worker must exit before `_check_ended` enters `_follow_merge` and invokes the review gate. Keep Track/Queue active until merged evidence is available.

Follow-ups, not in this PR:
- Packaged Stop then Open smoke test on a PC with no hardware pause: a second hub sweeps the network and probes known boards (scan_modules, route_probe_loop have no off switch).
- Faces' page-load `ensure()` (apps/faces/index.html) to use MICE.Wait with slow state and Try again.
- apps/voice/app.js openReconize still opens about:blank first (asserted by qc/checks/check_voice_reconize.py).
- The page head #stat line does not wrap a very long unbroken error (864 px sideways at 360 px; same on origin/main; MICE.css lives in board flash).
- One measured 150 s white tab on 2026-12-29 was not explained and did not repeat.
- Open now in a real browser that blocks the tab: only emulated (check_wait_open, wait_check.py).

## Blocked
None.

## Plan review
- Round 1, codex: CHANGES. All answered 2026-12-29 23:20: (1) no about:blank before /enter: `_send` asks the door first; (2) `_send` drops a superseded attempt (case 10); (3) Admin gets the 30 s slow state and a run token (case 11), All-Jao gives up at 15 s; (4) Faces page-load start narrowed out (follow-up); (5) `forget()` keeps parts still alive (check_stop_chooser).
- Round 2, codex: CHANGES. Answered 23:45: (1) Open now opens its tab inside the click (case 12); (2) Admin shares the `going` attempt (case 13); (3) `playHere()` gives up after 5 s (case 14); (4) each Open sends `try`, Stop halts it; (5) repo browser check and (6) exe rebuild deferred then; both done in round 4 below.
Plan decision: claude - plan round 1 points 1 to 5 and round 2 points 1 to 4 fixed with proofs; round 2 points 5 and 6 first deferred, then done in the round 4 code review (repo browser check; exe built, not run as a hub during the hardware pause).

## Review findings
- Round 3, claude (2026-12-29 23:51): CHANGES, 1 point: Open now did nothing under a strict pop-up setting. Fixed 00:55 with `Wait.openNow` (wait_check.py case 15).
- Round 4, codex code review (2026-12-30 00:27, .local/ai_watch log): CHANGES. Answers (claude, 01:05), all in c69d67d9:
  1. Stop ended only the attempt that launched the parts. Agreed: `_attempts` keeps every attempt that asked since the last Stop; `forget()` halts all; `_ended()` is checked under `_lock` at entry and again before each Popen. Proof: check_stop_chooser try1/try2 fail with the old file, pass with the new.
  2. All-Jao start had no attempt id. Agreed: `/api/all-jao/start` passes `try`; `Partner._start` adds `try` to a custom startPath. Proof: check_wait_open `jao_try`.
  3. Open now made a white tab, a second press another. Agreed: `handoff()` writes "Opening {name}…" in the page's colours and language into the tab; a second press focuses `run.tab`. Proof: check_wait_open `late_blank` 1 tab with that text, `late_colour`; both fail with the old file.
  4. All-Jao's whole wait had no recovery before failure. Agreed: `openGames` has the 30 s slow state over the whole open (`partner.opts.slowAfter`), Try again calls `restart()`, a run token drops older answers. Proof: `jao_slow`, `jao_tabs`.
  5. Head stayed "blocked" after Open now worked; All-Jao head stayed "Opening". Agreed: `_send` and All-Jao `opened()` set ready. Proof: `allowed_stat` fails with the fix off; `jao_stat`.
  6. No repo browser check. Done: qc/checks/check_wait_open.py, 20 cases on the real pages (hub answers and pop-up rule replaced in the page, throwaway partner list): 20/20; with the old MICE-ui.js and All-Jao page 7 fail.
  7. Exe rebuild and smoke test. Built with the spec into .local/exe_build (tracked exe untouched); bundle check: MiceHub.exe 45.5 MB built 00:57, its PYZ `partner_launch` has `_ended` and `forget`, `stop_chooser` calls `forget`. NOT run as a second hub: hardware testing is user-paused (handoff/tasks/lab-hardware-1023.md) and a side-port hub still runs scan_modules and route_probe_loop, which reach real boards. The Stop code it bundles is the module check_stop_chooser proves.
