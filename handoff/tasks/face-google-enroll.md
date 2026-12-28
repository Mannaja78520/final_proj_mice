# Deploy four-language FaceReg enrollment to Google

Owner:
ETA:
Left: AI Watch review, GitHub QC and merge, then authorized live rollout
ETA-why: Local acceptance passed; independent review and deployment authorization are pending
Last commit: 33457570
Queue-reason: review_fix
Priority: urgent
Updated: 2026-12-28 09:34 +0700
Queue: auto
Conversation: auto-20261228090214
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
- Review repair, Codex 2026-12-28 09:19 +0700: use Drive API v3, one owner, and a ten-minute staging reservation. Retain the existing ScriptLock across the bounded photo write; a preallocated Drive ID and the committed receipt make retries recoverable. Gemini advisor evidence: `.local/ai-scratch/wait_for_evm83_rx.log`.
- User supplied the existing MICE Face Enroll Backup spreadsheet and confirmed signed-in Edge access. Two attached projects were visible; the recent copy has backup Code.gs. Identify deployment by comparing privately with configured backup URL before selecting a project. Prefer a separate deployment for the enrollment UI and preserve the current backup behavior.
- The public page may accept registrations. Keep Sheet and Drive records private, require explicit consent, limit/validate submissions and keep service secrets server-side. Keep actual FaceReg enrollment as the end-to-end acceptance criterion. Google must accept while MICE is offline and sync idempotently when it returns. Never expose the local service directly or claim synced before FaceReg acknowledges.

## Doing now
- 2026-12-28 09:08 +0700, codex / auto-20261228090214: fetched both branches and got CONTINUE at ee92edd6. PR #758 is draft with auto-merge. Prior results and all six review findings preserved in ee92edd6.
- Architect task, narrow review repair. Require owner-only Drive access, reject malformed photos before staging, reserve receipt and immutable payload before a Drive write, and prove that interruption, replacement attempts, transient failures and permanent removal drain correctly. Use the existing queue and Hub fallback. Use one localized photo-state renderer and keep all four Help copies in sync.
- Local acceptance: Node V8 fault cases, mutation proof, four-language browser checks and changed QC. AI Watch owns independent re-review after this managed writer exits. Google deployment/authorization stay paused.
- Product and visual checkpoint `33457570`. Applied planning, code-debug and web-ui profiles. No motion edits. Existing unrelated content changes in docs/PLAN.html, docs/plan_state.js and promt.md are outside this claim.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c74604e7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/README.md` | Owner-only Drive v3 setup, QR fallback and drain procedure | modified | Drive setup documented; changed QC passed | 33457570 |
| `apps/faces/enroll.html` | Preserve localized ready or unreadable photo status | modified | Passed four languages at 390/1280 px | 33457570 |
| `apps/faces/enroll.py` | Deterministic participant_id & PDPA recovery + full-DB alias check | modified | check_face_enroll + sabotage 3/3 | 5e9c18c9 |
| `apps/faces/enroll_cloud.py` | Outbound queue worker and private `.local` settings | added | check_face_enroll + sabotage 3/3 | 6a0940d7 |
| `apps/faces/enroll_google_script.gs` | Owner-only access, JPEG validation, durable Drive reservation and recovery | added | V8 QC 101/101; five regressions caught; restored green | 33457570 |
| `apps/faces/help/en.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `apps/faces/help/ja.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `apps/faces/help/th.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `apps/faces/help/zh.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `apps/faces/index.html` | Primary Google QR and collapsible Local Wi-Fi fallback | modified | agent-browser 390/1280 + web_look green | e876bc49 |
| `apps/faces/lang/en.json` | English strings for Google primary QR and local fallback | modified | check_language + check_designer_first | e876bc49 |
| `apps/faces/lang/ja.json` | Japanese strings for Google primary QR and local fallback | modified | check_language green | e876bc49 |
| `apps/faces/lang/th.json` | Thai strings for Google primary QR and local fallback | modified | check_language + web_look green | e876bc49 |
| `apps/faces/lang/zh.json` | Chinese strings for Google primary QR and local fallback | modified | check_language green | e876bc49 |
| `apps/faces/service.py` | Start CloudEnrollment in both modes + `/enroll/link` | modified | check_face_enroll subprocess green | e876bc49 |
| `docs/BRIDGE.md` | Local ownership log, excluded from PR | modified | coordination only | uncommitted |
| `docs/CHANGELOG.md` | Generated changelog | modified | changelog.py check passed | 33457570 |
| `docs/PLAN.html` | Pre-existing local edit, excluded from checkpoint | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-28-face-google-enroll.md` | Changelog including review fixes and Web proof | added | changelog.py check passed | 33457570 |
| `docs/changelog/looks/face-google-enroll.json` | Phone and desktop browser captures | added | 12 views, Gemini GOOD, web_look complete | 33457570 |
| `docs/friend/reconize_help_package/help/en.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `docs/friend/reconize_help_package/help/ja.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `docs/friend/reconize_help_package/help/th.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `docs/friend/reconize_help_package/help/zh.html` | Identify Hub QR for phones and host-only standalone fallback | modified | Browser at 390/1280 px; app and package parity | 33457570 |
| `docs/plan_state.js` | Pre-existing local edit, excluded from checkpoint | modified | not run | uncommitted |
| `docs/system_integral.html` | Plan handoff for independent review, CI and deployment pause | modified | plan.py handoff and changed QC passed | 33457570 |
| `docs/system_integral_state.js` | Generated plan state for the same review handoff | modified | plan.py handoff and changed QC passed | 33457570 |
| `docs/systems/app-faces.md` | Generated system header with new files | modified | check_systems green | e876bc49 |
| `docs/systems/qc.md` | Generated QC system header | modified | check_systems green | e876bc49 |
| `main_python/hub_api_faces.py` | Primary Google link + localUrl fallback on `/api/faces/enroll/link` | modified | check_face_enroll + check_faces_sight_log | e876bc49 |
| `promt.md` | Pre-existing local edit, excluded from checkpoint | modified | not run | uncommitted |
| `qc/checks/check_face_enroll.py` | Real JPEG and Drive/Sheet fault checks | modified | V8 QC 101/101 in 11.0 s | 33457570 |

## Facts found
- GitHub full QC at `ee92edd6` failed only the task length gate in Linux shard 8 (3,073 passed, one failed). Consolidated the history from that commit here to fit under 150 lines; its original evidence remains in Git.
- `tools/escalate.py:166` reads committed attempts, so modifying the working copy or removing the task cannot resolve the gate. The restored output (`.local/ai-scratch/wait_for_nqmd6tb4.log`) caught all five mutations and ended green. `tools/ai_advisor.py` can record a genuine other-provider answer after it sees the open attempts.
- apps/faces/enroll.html has all four languages and uses file capture, compatible with the Apps Script HTML iframe. Apps Script web apps cannot use a bound script's active Sheet functions at runtime. Open private storage by configured ID.
- Friend FaceReg backend app/api/people.py:67,155 and models/models.py:29 accept, search and uniquely enforce participant_id. app/api/pdpa.py:35,107 allows recording and exact per-person consent verification. No friend source change required.
- apps/faces/service.py:1133 and :1419 cover both Hub-started and standalone watcher. main_python/hub_api_faces.py:219 owns the QR link. Existing backup template is POST-only, and the private configured backup URL exists. The backup deployment was inspected only.
- Gemini advisor, configured high advisor route, completed 2026-12-28 01:27 +0700 in 67.6s. Private evidence: .local/ai-scratch/wait_for_96q7ei60.log. Adopted expiring claims, strict secret and consent checks, bounded intake, public-safe errors, and retry classification. Keep affirmative consent evidence in the queue if the FaceReg mirror call fails, and retry it without acking or deleting the person. A private rotating code adds no barrier once included in the shared public link. The queue uses cryptographically random receipts and hard admission limits.

## Next
- Keep draft PR #758 labeled `auto-merge`. Check GitHub quick and full QC on the new checkpoint after the six review fixes. AI Watch independently reviews and marks the draft ready when this managed writer exits. Verify the resulting merge and keep rollout approval separate.
- Google deployment confirmation was requested at the visible Web app dialog. Keep intake paused until the user grants action-time permission and configuration is ready. Execute as the owner with Anyone access for the web app; private Sheet and Drive settings have already been verified. The existing backup deployment was inspected only. Verify the new Drive API v3 service and current owner-only ACLs before opening intake. Then prove sign-out and all four languages, safe rejections, one synthetic offline signup transferred once into an isolated real FaceReg instance with exact receipt and consent, private storage cleanup, and the separate backup and Wi-Fi fallback. Rebuild and verify the merged Hub on the intended PC. No physical camera needed.

## Done
- Full pre-review evidence, failed approaches, screenshots, plan-review dispositions and rollout history are preserved in ee92edd6. Key evidence: local changed QC 2,004/2,004 in 176.6 s; CI full QC green at 93717b67 in 3m21s; corrected PR body gate at 006f77ea; genuine Gemini escalation recorded below. Initial PyInstaller proof 111 s in wait_for_o59sw4ub.log. Rebuild from merged source before intended PC verification.
- No-camera visual proof showed 12 views with no console errors or horizontal overflow. 390 px Chinese Help CLS 0.192 matched baseline across three comparisons. Previous staged V8 mutation proof detected five breaks, restored all changes, and passed 71/71; wait_for_nqmd6tb4.log and wait_for_cjxl817o.log.
- Separate private Apps Script project, Sheet and staging folder exist with prior source/properties saved. The original backup deployment was inspected only. Public deployment, real offline FaceReg proof and merged Hub installation were pending at review.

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
- Stronger 2026-12-28 08:36:20 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-28 09:20:25 codex (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 09:25:21 codex (architect): Run all five mutations in the active Windows checkout - failed: OSError 22 on the third patch after the privacy and JPEG regressions were caught
- Tried 2026-12-28 09:25:23 codex (architect): Run the same mutations in a fresh detached checkout - failed: 190-second witness deadline expired after the first three regressions were caught
- Stronger 2026-12-28 09:27:04 gemini (hard): gemini answered as advisor, model gemini-4-neon-high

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

## Review findings
By codex, 2026-12-28 09:02 +0700. Fix each one, or write here why it is wrong.

apps/faces/enroll_google_script.gs:44, Drive’s `PRIVATE` setting still permits explicitly shared access, so a shared Sheet or staging folder can pass the privacy check. Verify that the storage and staged photos have no unauthorized collaborators. Fixed: require My Drive ownership, `shared === false`, and a sole owner permission on the Sheet, folder and staged photos, and check the staging parent. Regression checks cover explicitly shared Sheet/folder and sharing before or after queueing.

apps/faces/enroll_google_script.gs:90, A malformed JPEG with valid start and end markers is accepted and stored while FaceReg is offline. Validate image structure before queueing and test with both a real JPEG and a corrupt image. Fixed: validate the frame, table and scan markers, segment bounds and scan termination before staging. Node accepts a 64×64 JPEG and rejects marker-only data and a JPEG with a corrupt segment length.

apps/faces/enroll_google_script.gs:119, A failed Sheet write after Drive creation can leave an untracked selfie, and a retry with a replacement photo can reuse the old one. Persist the receipt and payload identity before staging the photo, and reconcile interrupted writes. Fixed: reserve a generated Drive ID, request and photo digest in `staging` and flush before upload. Retry exact payloads and reconcile expired rows. Fault checks cover failed flush, commit with lost reply, failed promotion, changed retry, exact retry, and drain while paused.

apps/faces/enroll_google_script.gs:186, A permanently deleted photo leaves its receipt queued forever and prevents rollback from draining. Keep transient failures retryable and move confirmed missing photos to the re-upload state. Fixed: a missing or trashed owner-created ID lets the worker set `photo` or clear a terminal reference; other Drive errors leave the reference retryable. Fault checks cover transient 503 and deletion during staging, queueing or terminal cleanup.

apps/faces/help/en.html:205, The four-language Help offers standalone `/enroll` as a Wi-Fi fallback, but the standalone watcher only listens on loopback. Direct phones to the Hub fallback and describe standalone enrollment as available on the host PC. Fixed: all four app and packaged Help copies point phone guests to the Hub QR and identify standalone `/enroll` as host-only.

apps/faces/enroll.html:347, Switching languages leaves the photo-ready message in the previous language or clears a photo-read error. Store the photo state and render its message in the selected language. Fixed: a single renderer derives the localized ready or error hint from photo state, and a selection counter discards stale reads.

VERDICT: CHANGES

- Scoped V8 QC passed 101/101 in 11.0 s. Evidence: `.local/ai-scratch/wait_for_w_nfobmn.log`.
- Browser proof and Gemini visual review passed at 390 and 1280 px for all four languages, including valid/invalid photo selection, Help fallback and twelve views with no console errors or horizontal overflow. Chinese phone Help CLS 0.192 matched the prior baseline. Evidence: `.local/ai-scratch/wait_for_bex79z8h.log`.
- Mutation runs caught ACL and JPEG regressions before `OSError 22`, and caught those plus the preupload flush regression before the detached run hit 190 s. Evidence: `.local/ai-scratch/wait_for_udgzvraj.log` and `wait_for_1833qnbr.log`. Gemini agreed to restore exact bytes, test only the remaining two with a longer wait, and run active QC afterwards; `wait_for_pupj56xn.log`.
- Final detached mutation run caught replacement uploads and undrained 404 receipts, then restored to green. Combined evidence caught five of five regressions. Final two and restore: `.local/ai-scratch/wait_for_g5xaktvx.log`.
- Changed QC passed 2,034/2,034 in 180.7 s with exit 0. The existing Hub discovery worker emitted an interpreter-shutdown traceback during cleanup. Evidence: `.local/ai-scratch/wait_for_9ex25xmi.log`.
