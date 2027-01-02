# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Late: missed 2026-12-30 03:30: only a generated file conflicts; review round about 30-60 min (was left: AI Watch re-review of draft PR 764, then ready and merge) / missed 2026-12-31 20:00: Eight merge conflicts and the independent review queue determine delivery time (was left: merge main (CHANGELOG conflict), QC, push, AI Watch re-review, merge)
ETA: 2027-01-02 09:00
Left: AI Watch independent review of draft #764, then ready, CI, squash merge, verify on origin/main
ETA-why: review runs after this worker exits; GitHub full QC takes about 20-30 min
Queue-reason: repair_pr
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270102073040
Lease-until: 2027-01-02 08:15 +0700
Status: doing
Waiting-for:
After:
Updated: 2027-01-02 07:30 +0700
Branch: claude/main-app-loading-recovery
Last commit: a1697530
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

## Doing now
2027-01-02 codex, hard: reproduce Stop interleavings and stale browser responses in the existing checks, fix the seven review findings together, then verify the exact draft head. Preserve the motion, use measured parts only, and reuse the wait and recovery controls. No separate PR is needed because the Hub and browser share the same launch contract. ETA unknown until the changed gate and review queue are known.

1. 2026-12-30 01:05 claude: Codex code review (round 4, CHANGES, 7 points) answered in c69d67d9: 6 fixed with proofs, the exe built but not run (reason in ## Review findings). Changed QC 3338/3339 (web_look then retaken and answered, check_web_look and check_board_frame pass alone).
2. 2026-12-30 02:15 claude: CI on 507ddc71 failed check_plan_first (Plan decision line lost while shortening) and check_browser_budget (90 s window < 94 s of waits); fixed in 476d7b42. Changed QC 3339/3339 (check_board_frame flaky in crowd, green alone). PR #764 all 12 checks green at 476d7b42, still draft + auto-merge. Next: AI Watch has the draft reviewed again, then ready, merge, check on origin/main.
3. 2026-12-31 19:20 claude: PR #764 conflicted with main (#763) only in docs/CHANGELOG.md. Merged origin/main (ad272753), rebuilt changelog and docs/systems/qc.md (count 641->642). Changed QC 3340/3341: check_board_frame rgb.html head failed in crowd, 19/19 alone (same flaky pattern as item 2). Next: push, CI, AI Watch re-review.

4. 2027-01-02 codex: the first merge was refused on six working files. Normalized hashes matched HEAD, so refreshed only their index entries without staging content. Preserved the pre-existing QC plan snapshot in stash 892ec3ab; prompt log stays unstaged. Reconciled d06802073 in c9713f9ad: both sides had disjoint translation keys, preserved in all six conflicted files; changelog, systems docs and web rebuilt. The launch code and layouts match the prior PR head.
5. 05:04 +0700, changed QC on c9713f9ad: 3494 pass, 0 fail in 618.7 s (`qc/last_run.log`). Includes app launch browser tests 20/20, Stop 27/27, web look 65/65, and UI language/Help coverage 8/8. Python emitted escape-sequence warnings and openpyxl applied its default workbook style. Existing 390/1280 px browser evidence remains in the changelog. No additional real-camera or packaged Hub run during the hardware pause.
6. The rule checker trial using gemini-helium-low could not run its read-only Git command in headless mode. GPT-6 Luna checked the same diff and handoff from a prepared file and returned CLEAN (0 findings), recorded in 31f804c53. AI Watch's independent hard review is separate. `plan.py handoff` found no row for this id; the managed board and this task keep the next action.
7. 05:37 +0700, review repair: initial focused QC 112/112 in 85.3 s. After the restart-fence and CI test isolation, five focused checks passed 195/195 in 40.0 s (`check_stop_chooser`, `check_wait_open`, `check_browser_budget`, `check_partners`, `check_local_program`). PyInstaller rebuilt the local MiceHub.exe in about 162 s; packaged runtime stays paused. The Node usability fixture separately lacked `location.search` and is now being rechecked. Initial screenshot proof found missing language payloads and fixture resource errors; rerunning with the exact URLs recorded and the Help languages loaded.
8. The previous head's GitHub full QC (run 53207856209, Linux job 164769627124) reported two local Host failures parsing `config/partners.json` while `check_partners` wrote its deliberate malformed JSON to the shared file. That one test now points `MICE_PARTNERS` at a temporary file. The focused run above includes both suites. The hard advisor reviewed Stop and ID retention; its resume-race concern is covered by capturing the Stop generation before startup probes. Explicit legacy starts remain supported after Stop ends.
9. At eff5ae146, GPT-6 Luna returned CLEAN for the rule trial. First visual review (Gemini, 12 screenshots) found that visitor Retry had weak contrast on desktop and the progress ratio was missing in visible text. Both were addressed in shared Wait. The screenshot harness uses fake camera and start responses, including a placeholder for the demo-only APOE request. The remaining visual notes were about the accelerated demo clock, existing navigation, and unchanged Help content. The direct Node usability check passed after adding the fixture path and query. `plan.py handoff` again found no row for the managed task.
10. `tools/sabotage.py --check check_stop_chooser` caught both regressions: running the sweeps without blocking starts and expiring IDs within the supported polling window. The tool verified the restored code passed.
11. `tools/sabotage.py --check check_wait_open` caught indeterminate progress, a stale POST, and the direct game fallback. Restoring the script's saved bytes also removed an in-flight topbar cancellation edit, causing a `header_back` failure. Reapplied the edit after the tool exited and started a clean focused run. `git fetch` found the remote task unchanged at 6d96fd4a and a clean trial merge with main at 3d598051d.

12. 05:54 +0700: final focused QC passed 182/182 in 35.8 s (check_wait_open, check_stop_chooser, check_usability_states, check_partners, check_local_program), including header Back cancellation, the All-Jao slow deadline and night visitor colors. The final PyInstaller build passed in 127.9 s after two checksum update retries; packaged runtime remains paused. Gemini marked all 12 new screenshots GOOD with no findings (390/1280 px, four Help languages, fake camera and Hub). The supplemental rule checker raised the pending exact-head proof and its own Git access limits, with no source finding. The refreshed web proof and the pre-push checks resolve those evidence gaps.

13. The first changed QC caught the All-Jao Help package mismatch. Change the fallback fragments in apps/all-jao/help/en.html, apps/all-jao/help/ja.html, apps/all-jao/help/th.html and apps/all-jao/help/zh.html for the loader instructions, then copy the identical bytes into docs/friend/all_jao_help_package/help/en.html, docs/friend/all_jao_help_package/help/ja.html, docs/friend/all_jao_help_package/help/th.html and docs/friend/all_jao_help_package/help/zh.html. Both entire trees now match byte for byte. Verify with check_app_help and changed QC. The previous run lacked those file paths in this plan.

14. The first changed run also found a byte restoration failure in check_dev_tools while its sabotage mutated tools/ai_panel.py. The only diff was that exact mutation. Removed it byte-for-byte and verified git diff was empty. The tracked source, assertion and test expectations stayed unchanged. Claude Opus checked the sabotage and restoration paths and recommended a clean run of check_dev_tools by itself, then changed QC. It found no source defect in the paths inspected. The earlier Tried lines came from intentional sabotage, including the run that restored over the in-flight header edit.

15. 2027-01-02 06:10 claude: PR #764 conflicted again with main (#819) only in docs/experiments/rule_check_trial.md (both sides added rows; kept all). Merge b0032d968; changelog and systems rebuilt with no diff. check_dev_tools alone: 106/106 in 90.1 s, tools/ai_panel.py has no content diff. Changed QC on b0032d968: 3860 pass, 1 fail in 602.6 s, check_board_frame "rgb.html wears the shared head" (RGB dev home=none). Alone on this branch it failed 4 of 10 runs; origin/main passed 6 of 6 (temp worktree ../wt_tmp_main_bf). A MICE-lang.js swap looked like the cause (1 pass) but the unchanged branch then passed 2 in a row, so that was chance. Proven by code: the check waits for the button and cmd (last inline script of rgb.html), then reads the head, which TopBar mounts on DOMContentLoaded one task later; with a 1.5 s pause it always passed. Fix: qc/checks/check_board_frame.py also waits for header.topbar[data-mounted]; 6 of 6 pass. Why this branch hits the window more often is not proven (guess: load timing of the larger MICE-ui.js). No product change: the head mounts at DOMContentLoaded as before.

16. 07:35 claude: changed QC on f5a7c4089: 3859 pass, 2 fail in 626.6 s. check_board_frame passed in the crowd. Both fails are check_dev_tools: tools/sabotage.py:103 `f.write_bytes(was)` raised while restoring tools/ai_panel.py (CPU 77%, GPU 100% at the time), leaving the self-test mutation `PANEL = [] or [`. Same as item 14. Cause unknown: the QC log cuts the exception text (guess: a Windows file lock during the restore; the full exception would prove it). Removed the mutation byte-for-byte, git diff empty; check_dev_tools alone 106/106 in 135.9 s. This branch does not touch sabotage.py, ai_panel.py or check_dev_tools. Rule-check trial: claude haiku found 3, real 0 (the 150 s tab and Voice/Faces loaders are listed follow-ups; the run counts are written here).

17. claude: pushed d0282f89 and d19023a3 (PR #764 draft, auto-merge, mergeable). quick-qc on d19023a3 failed: docs/systems/motion-smooth.md out of date after main #821/#822. Merged origin/main (e1b735f31, clean; docs/systems/app-voice.md had only a stat change, same blob a1d43d04, restored from the index so the merge could run). Rebuilt systems: motion-smooth lists check_stop_chooser (a1697530e). check_systems 20/20. Changed QC on a1697530e: 3862 pass, 0 fail in 582.3 s.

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
Baseline: 22341888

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
| `docs/PLAN.html` | generated local QC status | modified | excluded from commit | uncommitted |
| `docs/changelog/entries/2026-12-29-main-app-loading-recovery.md` | update the single entry for recovery repair, scope and browser proof | added | changed QC in progress | f5a7c408 |
| `docs/changelog/looks/main-app-loading-recovery.json` | refresh proof for loader and All-Jao Help | added | 12 screenshots, Gemini GOOD with no findings | e945562a |
| `docs/experiments/rule_check_trial.md` | record the checker trial | modified | GPT-6 Luna CLEAN, 0 findings at eff5ae146 | d0282f89 |
| `docs/friend/all_jao_help_package/help/en.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/friend/all_jao_help_package/help/ja.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/friend/all_jao_help_package/help/th.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/friend/all_jao_help_package/help/zh.html` | match the updated All-Jao fallback Help | modified | Help trees match byte for byte | f4ef0d4e |
| `docs/plan_state.js` | generated local QC status | modified | excluded from commit | uncommitted |
| `docs/systems.json` | shared-web lists check_wait_open | modified | systems build; changed QC | c69d67d9 |
| `docs/systems/hub-apps.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `docs/systems/hub.md` | built by tools/systems.py build | modified | check_systems in changed QC | c69d67d9 |
| `docs/systems/motion-smooth.md` | - | modified | not run | a1697530 |
| `docs/systems/qc.md` | rebuilt with both branches' checks | modified | systems build and changed QC pass | b559ea8c |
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
By codex, 2027-01-02 05:13 +0700. Fix each one, or write here why it is wrong.

main_python/stop_chooser.py:102, Stop invalidates launch attempts after both process sweeps, so a process adopted after the sweeps take their snapshots can survive. Block starts for the selected apps before either sweep and keep them blocked through cleanup.

shared/web/MICE-ui.js:877, A superseded poll can send a fresh start request after its replacement finishes, potentially restarting an app after Stop. End superseded polls and assert that releasing a stale response sends no further POST.

shared/web/MICE-ui.js:949, Back to Hub leaves the launch active while navigation is pending, so a late response can still open a tab. Invalidate the attempt when Back is clicked and on page exit.

apps/all-jao/index.html:130, The visitor loader has no slow state, so Try again and Back appear only after failure. Apply the same timed recovery and stale-result checks as the staff flow.

apps/all-jao/index.html:84, A five-second proxy timeout silently opens the direct game URL, bypassing the Hub’s prize hook even if the proxy would have answered. Keep the Hub route on a timeout and offer retry.

shared/web/MICE-ui.js:885, The loader stays indeterminate even when the Hub reports which launch parts are ready. Display that measured count when the response supplies it.

main_python/partner_launch.py:300, Every launch ID is retained for the Hub’s lifetime, including successful attempts and IDs moved to `_halted`. Bound retention and expire IDs after their supported polling window.

VERDICT: CHANGES

2027-01-02 codex dispositions (five focused checks, 195/195):
1. Fixed. The launch block covers both sweeps and cleanup, including new requests during Stop, invalidated existing IDs and resume racing a Stop. Tests include nested sweeps and a surviving process record.
2. Fixed. No follow-up start from a superseded poll. The browser test releases an older response after its replacement and counts two POSTs total.
3. Fixed. Back and pagehide invalidate the active operation. Tests release the response after Back and pagehide and observe no `/enter` or open.
4. Fixed. Visitors and staff now share the timed loader and stale-result checks. The browser test exercises visitor slow state and retry.
5. Fixed. A five-second Hub route probe timeout shows recovery controls and never opens the direct address. The browser test aborts the real proxy fetch and observes no new tab or frame.
6. Fixed. Use the ready and starting parts for the progress count and bar. The browser test changes the reported counts and checks the displayed progress.
7. Fixed. Retain IDs for 180 seconds with a 1,024-entry limit, rejecting new IDs at capacity until one expires. Tests show IDs survive the 120-second polling window, polling does not extend retention, and expired IDs are pruned.

## Status check
- 2027-01-02 06:42 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
- 2027-01-02 05:41 +0700 (codex): status query failed: [WinError 2] The system cannot find the file specified

## Tried
- Tried 2027-01-02 05:45:45 codex (hard): a code change - failed: still red: check_stop_chooser
- Tried 2027-01-02 05:48:57 codex (architect): a code change - failed: still red: check_wait_open
- Tried 2027-01-02 05:49:58 codex (architect): a code change - failed: still red: check_wait_open
- Tried 2027-01-02 05:50:45 codex (architect): a code change - failed: still red: check_wait_open
- Stronger 2027-01-02 06:00:02 claude (architect): claude answered as advisor, model opus
