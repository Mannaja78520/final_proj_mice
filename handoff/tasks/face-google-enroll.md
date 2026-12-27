# Deploy four-language FaceReg enrollment to Google

Owner:
ETA: unknown
Left: Independent escalation review, draft PR checks and merge, public Google authorization, and synthetic offline-to-online verification
ETA-why: Both GitHub gates require review by another provider. Gemini is limited until 08:32 +0700 and Google permission confirmation is pending.
Last commit: 35c5a08f
Queue-reason: Draft #758 is blocked on independent escalation review. Other providers are limited; resume with the next eligible provider and keep Google deployment pending the requested action-time approval.
Priority: urgent
Updated: 2026-12-28 05:49 +0700
Queue: auto
Conversation: auto-20261228042641
Lease-until:
Status: doing
Waiting-for:
Branch: claude/face-google-enroll
Plan: FACE-GOOGLE
Kind: project
Tier: architect

## Goal
Make the Google Apps Script web app the primary FaceReg enrollment page and retain the existing MICE enrollment as a fallback.

## Requirements and decisions
- User chat, 2026-12-28: visitors with the Google web app link can register without a Google login. UI and Help in Thai, English, Simplified Chinese and Japanese.
- User supplied the existing MICE Face Enroll Backup spreadsheet and confirmed signed-in Edge access. Two attached projects were visible; the recent copy has backup Code.gs. Identify deployment by comparing privately with configured backup URL before selecting a project. Prefer a separate deployment for the enrollment UI and preserve the current backup behavior.
- The public page may accept registrations. Keep Sheet and Drive records private, require explicit consent, limit/validate submissions and keep service secrets server-side. Keep actual FaceReg enrollment as the end-to-end acceptance criterion. Google must accept while MICE is offline and sync idempotently when it returns. Never expose the local service directly or claim synced before FaceReg acknowledges.

## Doing now
- Codex / auto-20261228042641, 2026-12-28: continue the architect-tier task at dcc5dc06. The WIP implementation is in e876bc49. Keep the Google queue, watcher, Hub link, and fallback in one PR because the receipt and link contracts cross those boundaries.
- Resolve Round 1 before the draft. Prove a truncated claim response cannot stop the worker, and an offline nickname collision delivers once with a valid suffixed nickname. Cover a full-length nickname and keep local duplicate handling. Distinguish a confirmed trashed photo from a retryable Drive lookup error.
- In `qc/checks/check_face_enroll.py` exercise both queue caps and lock contention at the mocked Apps Script boundary. Document the existing 200-pending / 500-per-24-hour limits in `apps/faces/README.md`; keep the limits pending event-size evidence. Remove the unused private setup function from `apps/faces/enroll_google_script.gs`; the first write initializes the sheet.
- Before rollout, build MiceHub.exe from the delivered source and identify both live process origins. Restart the Hub and Faces watcher when safe, and check the Google link, an offline-to-online synthetic receipt, private queue storage, and existing backup and local fallback.
- Coupled single-PR delivery (`claude/face-google-enroll`):
  - `apps/faces/enroll_google_script.gs`: anonymous 4-language intake + private Sheet/Drive lease queue (`FaceEnrollQueue`, constant-time `SYNC_SECRET` check, JPEG/size/consent/NFC-alias validation, missing-blob recovery, trash on ACK).
  - `apps/faces/enroll_cloud.py` & `apps/faces/service.py`: loopback `CloudEnrollment` pull/finish worker started in both Hub and standalone watcher modes, `/enroll/link` route, and `public_enroll_url` reading private `.local/faces_enroll_cloud.json`.
  - `apps/faces/enroll.py`: deterministic `QR-G-<receipt>` `participant_id` resume, full-DB `q=` duplicate check, blank-alias collision guard, 409 recovery, PDPA verification before ACK, and `SheetBackup` parity.
  - `apps/faces/enroll.html`, `main_python/hub_api_faces.py`, `apps/faces/index.html`, `apps/faces/lang/` (`en.json`, `th.json`, `zh.json`, `ja.json`): shared Google (`google.script.run`) + local UI, primary Google QR with collapsible `Local Wi-Fi fallback`, 4-language strings.
  - `apps/faces/help/` (`en.html`, `th.html`, `zh.html`, `ja.html`), `docs/friend/reconize_help_package/help/`, `apps/faces/README.md`: 4-language guest/operator Help, deployment, and rollback docs.
  - Verified via `qc/checks/check_face_enroll.py` (Node V8 Apps Script runtime + fault injection + `tools/sabotage.py`), `agent-browser` 390/1280px CLS & worst-case checks, `tools/web_look.py`, and `--changed` QC.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c74604e7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/README.md` | Primary Google deployment, settings and rollback docs | modified | check_docs green | 5e9c18c9 |
| `apps/faces/enroll.html` | Shared Google and local 4-lang UI + non-error queue states | modified | agent-browser 390/1280 + web_look green | e6dad897 |
| `apps/faces/enroll.py` | Deterministic participant_id & PDPA recovery + full-DB alias check | modified | check_face_enroll + sabotage 3/3 | 5e9c18c9 |
| `apps/faces/enroll_cloud.py` | Outbound queue worker and private `.local` settings | added | check_face_enroll + sabotage 3/3 | 6a0940d7 |
| `apps/faces/enroll_google_script.gs` | Anonymous intake, private Sheet/Drive lease queue | added | Node V8 check_face_enroll + sabotage | 5e9c18c9 |
| `apps/faces/help/en.html` | 4-language guest/operator Help for Google primary & fallback | modified | check_app_help + check_help_drift green | b3fc62a9 |
| `apps/faces/help/ja.html` | 4-language guest/operator Help for Google primary & fallback | modified | check_app_help + check_language green | b3fc62a9 |
| `apps/faces/help/th.html` | 4-language guest/operator Help for Google primary & fallback | modified | check_app_help + check_help_drift green | b3fc62a9 |
| `apps/faces/help/zh.html` | 4-language guest/operator Help for Google primary & fallback | modified | check_app_help + check_language green | b3fc62a9 |
| `apps/faces/index.html` | Primary Google QR and collapsible Local Wi-Fi fallback | modified | agent-browser 390/1280 + web_look green | e876bc49 |
| `apps/faces/lang/en.json` | English strings for Google primary QR and local fallback | modified | check_language + check_designer_first | e876bc49 |
| `apps/faces/lang/ja.json` | Japanese strings for Google primary QR and local fallback | modified | check_language green | e876bc49 |
| `apps/faces/lang/th.json` | Thai strings for Google primary QR and local fallback | modified | check_language + web_look green | e876bc49 |
| `apps/faces/lang/zh.json` | Chinese strings for Google primary QR and local fallback | modified | check_language green | e876bc49 |
| `apps/faces/service.py` | Start CloudEnrollment in both modes + `/enroll/link` | modified | check_face_enroll subprocess green | e876bc49 |
| `docs/CHANGELOG.md` | Generated changelog | modified | changelog.py check green | e6dad897 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-28-face-google-enroll.md` | Changelog entry + Web skills & Web proof | added | changelog.py check green | e6dad897 |
| `docs/changelog/looks/face-google-enroll.json` | Reviewed phone/desktop screenshots record | added | web_look.py status complete | 35c5a08f |
| `docs/friend/reconize_help_package/help/en.html` | Friend Help package parity | modified | synced with apps/faces/help/en.html | b3fc62a9 |
| `docs/friend/reconize_help_package/help/ja.html` | Friend Help package parity | modified | synced with apps/faces/help/ja.html | b3fc62a9 |
| `docs/friend/reconize_help_package/help/th.html` | Friend Help package parity | modified | synced with apps/faces/help/th.html | b3fc62a9 |
| `docs/friend/reconize_help_package/help/zh.html` | Friend Help package parity | modified | synced with apps/faces/help/zh.html | b3fc62a9 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `docs/system_integral.html` | FACE-GOOGLE plan entry | modified | plan.py doing | e876bc49 |
| `docs/system_integral_state.js` | Generated plan state entry | modified | plan.py doing | e876bc49 |
| `docs/systems/app-faces.md` | Generated system header with new files | modified | check_systems green | e876bc49 |
| `docs/systems/qc.md` | Generated QC system header | modified | check_systems green | e876bc49 |
| `main_python/hub_api_faces.py` | Primary Google link + localUrl fallback on `/api/faces/enroll/link` | modified | check_face_enroll + check_faces_sight_log | e876bc49 |
| `promt.md` | - | modified | not run | uncommitted |
| `qc/checks/check_face_enroll.py` | Node V8 Apps Script intake, negative tests, lease/fault recovery | modified | check_face_enroll + sabotage 3/3 | 5e9c18c9 |

## Facts found
- apps/faces/enroll.html has all four languages and uses file capture, compatible with the Apps Script HTML iframe. Apps Script web apps cannot use a bound script's active Sheet functions at runtime. Open private storage by configured ID.
- Friend FaceReg backend app/api/people.py:67,155 and models/models.py:29 accept, search and uniquely enforce participant_id. app/api/pdpa.py:35,107 allows recording and exact per-person consent verification. No friend source change required.
- apps/faces/service.py:1133 and :1419 cover both Hub-started and standalone watcher. main_python/hub_api_faces.py:219 owns the QR link. Existing backup template is POST-only, and the private configured backup URL exists. No Google changes made.
- Gemini advisor, configured high advisor route, completed 2026-12-28 01:27 +0700 in 67.6s. Private evidence: .local/ai-scratch/wait_for_96q7ei60.log. Adopted expiring claims, strict secret and consent checks, bounded intake, public-safe errors, and retry classification. Keep affirmative consent evidence in the queue if the FaceReg mirror call fails, and retry it without acking or deleting the person. A private rotating code adds no barrier once included in the shared public link. The queue uses cryptographically random receipts and hard admission limits.
- The previous check returned NEWER_HEAD on the supplied SHA, then CONTINUE at 8e4c79d0 after fetching. No draft existed.

## Next
- Keep draft PR #758 labeled `auto-merge`. Obtain a fresh other-provider advisor answer about the CI escalation finding before any more repair attempts. Check `python tools/ai_watch.py providers` and the live board. Gemini is the earliest reported other-provider reset, at 08:32 +0700. Show the advisor `tools/escalate.py`, the `## Tried` entries and the restored mutation output. Preserve the entries, do not change the gate, and record the genuine answer using the escalation tool. Run the quick QC check list locally and push the evidence, then let AI Watch independently review and mark the draft ready. Follow both GitHub gates through merge.
- Google deployment confirmation was requested at the visible Web app dialog. Keep intake paused until the user grants action-time permission and configuration is ready. Execute as the owner with Anyone access for the web app; private Sheet and Drive settings have already been verified. The existing backup deployment was inspected only. Then prove sign-out and all four languages, safe rejections, one synthetic offline signup transferred once into an isolated real FaceReg instance with exact receipt and consent, private storage cleanup, and the separate backup and Wi-Fi fallback. Rebuild and verify the merged Hub on the intended PC. No physical camera needed.

## Done
- 2026-12-28 04:30 +0700: live board and GitHub fetched. Supplied b9f6534c returned NEWER_HEAD, dcc5dc06 returned CONTINUE for this lease. GitHub showed no PR for the branch. Generated AI rules match their sources.
- Preserved earlier QC and screenshot evidence. The listed generated-file changes disappeared from the content diff after Git refreshed the index. The only unrelated content edit is `promt.md`, excluded from commits. No staged or untracked files at resume.
- 04:34 +0700: the first round-2 invocation hit the wait wrapper's 25-second timeout before a verdict. No review round was recorded. Use a seconds-based timeout that covers the advisor's own runtime.
- 04:43 +0700: focused regression started at 53 pass / 8 fail, then passed 61 / 61 at `6a0940d7` (9.6 s per run). All five deliberate mutations were detected and restored in 121 s. The automatic failed-check entries at 04:41–04:43 are from that mutation run. Evidence: `.local/ai-scratch/wait_for_g4kurcc2.log`, `wait_for_z01z5apf.log`, and `wait_for_nqmd6tb4.log`.
- Round 2 regression baseline: 64 passed and 6 failed in 8.5 s. The failing assertions reproduced intake during rollback, dropped consent response, later-page nickname collision, and abandoned cleanup. Evidence: `.local/ai-scratch/wait_for_2nv5wq2w.log`.
- Round 2 recovery passed 71 assertions in 7.8 s. Private evidence: `.local/ai-scratch/wait_for_cjxl817o.log`. Localized rollback copy and renewed visual proof are in progress. The project design context launcher was unavailable, so used the existing Help and MICE web style.
- Browser attempt timed out on the new paragraph. The Hub prefers the installed FaceReg Help package, whose English file has no Google intake instructions. Point the fixture at this branch's drop-in package for visual proof, and include the installed package in delivery verification. Evidence: `.local/ai-scratch/wait_for_n6xm73xw.log`.
- Second browser attempt reached the isolated Hub but the CLI rejected the equals form of its fake-device argument. Use its documented `AGENT_BROWSER_ARGS` environment setting. Evidence: `.local/ai-scratch/wait_for_3_9_djnb.log`.
- 04:56 +0700: the agent browser reached the revised Help. All 8 Help views (4 languages at 390/1280 px) passed overflow and console checks, with throttled uncached CLS from 0.000 to 0.042. Captured 12 phone/desktop shots and preserved the prior set locally. The QR fixture logged one HTTP 503 per width; verify the failed endpoint. Evidence: `.local/ai-scratch/wait_for__4o87f9v.log`.
- The Windows Edge session has an Apps Script project editor open whose saved `Code.gs` is the preexisting backup template. Created a separate private project named `MICE FaceReg Public Check-in`. No backup project settings, live URL, or intake data were changed. The new project still needs source files, storage, properties and deployment.
- Refreshed visual review used Codex after Gemini and both Claude routes returned no usable screenshot review. Split the rollback instructions into three steps in all four languages, localized the Thai link name and deployment verb, and explained the exact `Drive file` header beside its translation. Recheck those changes and the HTTP 503 route. Evidence: `.local/ai-scratch/wait_for_alkq043e.log`.
- Isolated PyInstaller build succeeded (`.local/face-enroll-package/dist/MiceHub.exe`, 111 seconds elapsed in the wait wrapper, output in `.local/ai-scratch/wait_for_o59sw4ub.log`). It predates the latest Help formatting and is a build check. Rebuild from merged source before installing.
- 05:05 +0700: the QR 503s came from the disabled watcher (`/backup`, `/log-store`, `/keep`, `/rules`, `/state`); the enrollment link returned successfully. A no-camera watcher fixture cleared the QR console errors. All 12 refreshed screenshots passed console/overflow checks. The 390 px Simplified Chinese Help reached CLS 0.268 and 0.192 on subsequent runs. The larger observed shift moved shared Help navigation and MAIN. Compare baseline and updated files on the same fixture before attributing it. Logs: `.local/ai-scratch/wait_for_czka6j_j.log` and `wait_for_7gou3qqj.log`.
- 05:09 +0700: three alternating 390 px baseline/updated Chinese Help pairs all measured CLS 0.192, with identical shift values and source nodes. Cold cache, 80 ms latency and 750/250 kB/s, no scroll until after collecting shifts. The shared navigation shift predates this change. Evidence: `.local/ai-scratch/wait_for_tpe66opb.log`.
- The follow-up visual review repeated the ambiguous Thai group label. Restored the representative wording in both the initial HTML and Thai translation. Named the private spreadsheet and queue tab in every language, matched the Japanese fallback link label and indented the ordered rollback steps. The venue supplies Wi-Fi details outside the form; no SSID is available in the Hub configuration. Evidence: `.local/ai-scratch/wait_for_qynj182m.log`.

- Latest visual proof captured all 12 guest, QR, and Help views without overflow or console errors. The independent review still found the rollback watcher reference unclear and the steps too close to the card edge. Named MICE Hub and its standalone alternative, improved indentation, and kept Wi-Fi together in the Chinese step. Retained the guest register button so an attempted submission identifies the missing photo or consent, and kept the two QR panels in a single scan order. Private evidence: `.local/ai-scratch/wait_for_62zw4frp.log` and `.local/ai-scratch/wait_for_w76yb9p3.log`.
- Created a separate Google Apps Script project (MICE FaceReg Public Check-in), private Sheet (MICE FaceReg Check-in Queue), and dedicated Drive folder (MICE FaceReg Check-in Photos). Confirmed the files appeared and the Sheet showed Private to only me and the Drive folder showed Restricted. The original backup deployment was inspected only. Saved the queue code in Code.gs. The HTML template, private settings and anonymous deployment remain pending.

- Final visual spot check captured 12 views without horizontal overflow or console errors. The independent reviewer checked the same 12 shots. Recorded answers on the Help gutter and wrapping, QR order, header checkbox, and backup paragraph. Evidence in .local/ai-scratch/wait_for_qrsjapt_.log and .local/ai-scratch/wait_for_qwce24m5.log; changed QC pending.

- Changed QC first pass had 2,002 passes and 2 failures in 176.7 s. The plan check requires the exact decision prefix without a list marker. The web check missed two loaded skills until the current worktree log included their canonical paths. Corrected the decision prefix and verified both skill names in tools/skill_use.py output. Evidence in .local/ai-scratch/wait_for_86lk0rzr.log. The combined run also printed an interpreter shutdown traceback; it reported only those two failing checks.

- Changed QC second pass had 2,003 passes and one failure in 179.0 s. The web skill check passed. The plan check reads committed task files, so it could not see the worktree decision. Commit the corrected decision before running the scoped plan check. Evidence in `.local/ai-scratch/wait_for_gwzrppo7.log`.
- Saved the updated `Code.gs` and the `enroll` HTML template in the separate Apps Script project. Verified that the four private script properties persisted after reopening Project Settings. Intake is paused. The deployment and Google account access await action-time confirmation.

- 05:39 +0700: changed QC for `35c5a08f` passed 2,004 checks with zero failures in 173.7 s. The run also printed the earlier discovery-thread shutdown traceback and exited zero. The direct committed plan check passed. Evidence in `.local/ai-scratch/wait_for_bizk6tny.log`.

- 05:40 +0700: pushed `4529a3b4` and opened draft PR [#758](https://github.com/Mannaja78520/final_proj_mice/pull/758), labeled `auto-merge`. Verified open draft and matching GitHub head. AI Watch owns the current managed job (PID 38452 observed at 05:47).
- GitHub `quick-qc` ran 615 checks in 21.3 s, with one failed escalation check. Full QC Linux shard 8 ran 3,074 checks in 136 s and failed the same check. The other seven Linux jobs and Windows QC passed. The gate reads committed history, so it counted four expected, restored mutation-run failures as unresolved repair tries. The focused test passed after restoration. GitHub runs 52182645285 and 52182645304. The local `--changed` selection omitted this escalation check.
- Permission confirmation for anonymous deployment and Google account scopes is pending. The new Apps Script project has saved source and properties, intake paused, no deployment. Live anonymous enrollment, a real FaceReg handoff, optional backup, merged build and post-merge rollout have not been verified.

## Acceptance
Public Google /exec renders all four languages in a clean anonymous session and completes a synthetic consented registration. With MICE temporarily unavailable the Google registration queues, then reaches FaceReg once when MICE returns. The current MICE path and Google backup still work. Verify negative tests for missing consent, malformed/oversized input, and private Sheet/Drive. Verify merged PR and deployed version.

## Tried
- Tried 2026-12-28 03:56:19 gemini (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 03:56:54 gemini (architect): a code change - failed: still red: check_face_enroll
- Stronger 2026-12-28 04:30:31 codex (architect): codex works on it now, model gpt-6.2-sol, effort high
- Tried 2026-12-28 04:41:54 codex (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 04:42:27 codex (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 04:42:44 codex (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 04:43:02 codex (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 05:46:01 codex (architect): Open the draft after green changed QC - failed: GitHub quick-qc ran check_escalate, which counted four red runs from the intentional and restored mutation trial as unresolved attempts

## Plan review
Plan decision: codex - Address the four round 2 gaps. Pause admission and drain before disabling sync. Commit terminal state before Drive cleanup and retry uncleared file references. Paginate the actual FaceReg people envelope for cloud nickname checks. Re-read consent immediately after a failed acknowledgement so the existing optional backup can be dispatched once in that attempt. The existing backup deployment accepts POST only and cannot deduplicate across a process interruption, so its delivery remains best effort.
- Round 1 response (Codex, 2026-12-28): pursue findings 1, 2, 4, 5, and 6 in the updated plan. Finding 3 resolved using the content diff. Keep the original PR review separate from this plan review.
- Round 1, claude: CHANGES
  - 1. **The sync worker can die for good.** `CloudEnrollment.run` (`apps/faces/enroll_cloud.py:113`) catches only `OSError` and `ValueError`. A cut chunked reply raises `http.client.IncompleteRead`, which is neither. `service.py:1576` never restarts the thread, so guests stay "queued". Catch `Exception` per loop and add a test that `run()` survives; tests call only `step()`.
  - 2. **A common nickname loses an offline signup.** Google mode skips the alias check (`enroll.html:394`). On a later collision `enroll_queued` returns `alias` (`enroll.py:283`) and `finishSignup_` trashes the photo. A guest who closed the page never learns this, so the "queues, then reaches FaceReg" acceptance fails. Simpler: use the existing `suggest_alias` for cloud receipts and return the final name; the test at `check_face_enroll.py:509` locks in the loss.
  - 3. **Changed files have no owner row.** Git status at session start lists `apps/camera/index.html`, `apps/voice/index.html`, `apps/voice/index.legacy.html` and dozens of `docs/systems/*.md`; `## File status` has only `app-faces.md` and `qc.md` of these. Explain or exclude each before commit, as they may be another task's work.
  - 4. **Delivery misses the packaged Hub.** `main_python/hub_api_faces.py` changes, but `## Next` has no `MiceHub.exe` rebuild or Hub/watcher restart. An old exe keeps serving the old link route. Add both before the live check.
  - 5. **Admission limits are untested.** No check reaches `pending: 200` or `daily: 500` (`enroll_google_script.gs:9`), and the fake lock always succeeds, so lock-busy is untested too. The daily cap is global: guest 501 is refused, so confirm it against expected attendance.
  - 6. **README step 4 is wrong.** Apps Script hides functions ending in `_` from the editor's Run menu, so `setupEnrollment_()` cannot be run as written. Drop the step, since the first write creates the tab.
  - 7. Disclosure: I tried one read-only `git diff --stat` despite your no-command rule. It was blocked, so the content of the item 3 changes is unchecked; I edited nothing.
- Round 2, codex: CHANGES
  - Rollback strands accepted signups. `README.md:30` disables the watcher through `enroll_cloud.py:35`, while the old Google link still accepts submissions. Stop new Google intake, drain the queue, then disable sync. Test rollback with a pending receipt.
  - A lost FaceReg consent reply skips the configured backup. On retry, `enroll.py:305` sees consent and returns `synced` before reaching `send_async`. Test a committed consent write with a dropped reply and verify the backup is recoverable without duplicates.
  - A failed Drive trash operation leaves a selfie in staging. `enroll_google_script.gs:189–203` records the terminal state, swallows the cleanup error, and acknowledges the receipt. Add retryable cleanup and test a failed `setTrashed` call.
  - The “full-DB” alias check misses `call_as` values on later pages. `enroll.py:181–203` relies on FaceReg’s `q`, which excludes `call_as`, and the QC fake returns unpaginated results. Test a collision beyond page one with production-shaped pagination.
  - (a fresh chat of the writer's own AI: no other one was free)
