# Admin duplicate-face report, Sheet alert, and FaceReg multi-embedding

Owner:
ETA: unknown
Left: AI Watch review on #759, then #758 and #759 merges
ETA-why: #758 and #759 remain drafts awaiting AI Watch review and merge; FaceReg #18 and #19 are merged
Queue-reason: wake
Priority: urgent
Conversation: auto-20261229161051
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-29 16:38 +0700
Branch: claude/face-duplicate-report-multi-embed
Last commit: 485ca6a7
Plan: FACE-DUPLICATE
Kind: project
Tier: architect
Queue: auto
After: face-google-enroll
## Goal
Detect very similar faces during enrollment without exposing other guests' photos on the public page, alert Admin/Staff on a dedicated FaceReg Report / Duplicate Review page plus Google Sheet alert log, and support multi-embedding per participant in Face_Regonize for higher recognition accuracy.

## Requirements and decisions
- User chat, 2026-12-28 12:22 & 14:01: NEVER show another guest's face photo or allow self-service account merge on the public enrollment page (PDPA/biometric privacy & account-takeover prevention).
- User chat, 2026-12-28 12:22: When FaceReg detects a very similar existing face on enrollment, alert Admin in a Report / Duplicate Review page in FaceReg (after admin login, showing both faces side-by-side so Admin/Staff can merge or keep separate) AND send an alert row to the private Google Sheet.
- User chat, 2026-12-28 12:22: Support multi-embedding per participant in Face_Regonize (store multiple reference face photos/embeddings per person and match against all of them when Admin merges a duplicate or adds photos; separate people remain separate entries).
- User chat, 2026-12-28 14:01: Assign to Codex via managed AI Watch queue (no security-question field on guest form; staff verify the guest in person).

## Plan & file ownership
FaceReg first (`../wt_face_report_reconize`, `codex/face-duplicate-report-multi-embed`, base `2051d12`): reuse reversible merge and matching, add reference photos and enrollment comparison, and enforce admin review. MICE second (stacked on #758): relay alerts using server-side sync authorization with retry by alert ID. Two draft `auto-merge` PRs, with isolated public, admin, retry and old-data verification.

## Doing now
- 2026-12-29 follow-up review repair (architect): added an outbox-only credential in FaceReg `../wt_face_duplicate_sheet_relay` from merged #18 (`5cf1f3df`); owned `backend/app/api/duplicates.py`, `backend/app/config.py`, `.env.example` and `backend/tests/test_person_links.py` (merged as #19 `c847debd`). MICE owns relay settings/transport (`apps/faces/enroll_cloud.py`, `enroll.py`), alert writer lease (`enroll_google_script.gs`), retry and concurrency proof (`qc/checks/check_face_enroll.py`), README and four Help translations plus packaged copies, changelog and Help proof.
- Accept only opaque alert delivery via dedicated bearer, successful drain with QR signup off, claim and finish during stalled Sheet append, overlapping-alert dedupe and retry recovery, and an empty outbox before rollback. Focused checks, sabotage, rendered Help, FaceReg #19 independent review/merge (`c847debd`), and MICE #759 exact-head GitHub QC (`485ca6a7`) are complete. AI Watch owns #758 and #759 independent review and readiness. Production rollout remains paused.

## Facts found
- 2026-12-29 repair: FaceReg `fcccdf6` [#19](https://github.com/ChocolateOwO/Face_Regonize/pull/19) passed 10/10 in 24.481 s (`wait_for_xucpn3fc.log`), approved by Gemini advisor (`wait_for_4tjkrs5z.log`), then re-audited in fresh Gemini session at 16:26 ICT (10/10 `test_person_links.py` in 35.917 s, [#19 comment](https://github.com/ChocolateOwO/Face_Regonize/pull/19#issuecomment-8180904426) `VERDICT: APPROVE`, marked ready and squash-merged via auto-merge `52490912819` as `c847debd` at 09:26:20Z). MICE face check 155/155 in 8.7 s (`wait_for_01fhmmvg.log`): tested real relay HTTP with QR disabled, denied token and failed ack, lost Sheet reply, claimed/acknowledged signup during `setValues`, competing alert busy, expiry after uncertain flush, and dedupe. Sabotage caught 2/2 regressions and restored check passed (`wait_for_zgo9le8l.log`). Rendered both app routes and four localized Help sections at 390/1280 px, 0 console errors or overflow (`wait_for_xhs8tqau.log`); answered all eight Gemini visual observations (`wait_for_d_04rapp.log`). First changed QC 2,139/2,140 in 248.5 s (`wait_for_p65ba24h.log`, unopened `webapp-design` in isolated checkout); after opening skill, scoped gate passed 17/17 (`wait_for_ohl5vj5b.log`) and changed QC passed 2,140/2,140 in 182.7 s (`wait_for_86qbdqon.log`). GitHub `quick-qc` `52488732136` and `full-qc` `52488732099` passed on #759 `485ca6a7`. Not run: live Google/FaceReg, real camera, rollout.
- 2026-12-29: fetched `d72524fd` after `NEWER_HEAD` from `115b9b49`, then `CONTINUE`. Excluded existing generated web changes. Used debugging, contract-check, verification and token-thrift skills. Gemini hard advisor (`.local/ai-scratch/wait_for_bizukgbf.log`) confirmed keeping the script lock for cross-caller dedupe. Moved storage validation outside the lock and alert HTTP outside signup. Focused Face enrollment passed before/after sabotage (1/1 caught in 143 s, `wait_for_ex4bqwu5.log`). Changed QC `a75ca035` passed 2,124/2,124 in 275.6 s (`wait_for_11mntwas.log`), including alert retry and Wi-Fi/Google publication refusal on #758 `3582c36f`. The discovery sweep printed an interpreter-shutdown exception despite exit 0.
- Previous #759 CI failed on missing `Not run:` and unknown header `PR` at `115b9b49`. Fixed both. At `aa34eb07` quick QC passed and Full QC shard 8 failed only `check_handoff_first` (task >150 lines, run `52448284936`). Condensed the task to 146 lines and passed the scoped gate 183/183 in 6.3 s (`wait_for_ifqghco5.log`).
- 2026-12-29 11:50 ICT: Quick QC `52450999025` and Full QC `52450999023` passed at `39f72a08` while stacked. GitHub warned about Node 20 actions. Recorded the existing #758 dependency for AI Watch and released Codex's architect lease to free reviewer capacity while monitoring #758.
- 2026-12-28: opened #759 (`9e9f3875`) and FaceReg #18 (`06aead6`) as `auto-merge` drafts. Gemini review found 0 blockers in both diffs at that stage, reran `test_person_links.py` 10/10 in 22.593 s, approved #18 and merged `5cf1f3df` at 12:34:52Z. #758 (`71021ac2`) defined stable receipts and authenticated polling. FaceReg #14 (`1062537`) retains source records, consent/history and vectors through `person_links.py`/`index.py`. Switched duplicate report and photos to admin access. Isolated worktree left FaceReg main's user files intact. Used synthetic data.
- Earlier Gemini headless `read_file` failed (`wait_for_iwbaaz9x.log`). Scoped Codex advisor (`wait_for_ci7r24ex.log`) confirmed serialization of enrollment comparison/write, retaining source reference ownership and opaque event IDs for retry. Initial focused MICE QC 127 passed, 2 failed on `waitLock`; reused `tryLock` and passed 2,115 in 193.5 s (`wait_for_7w__stbk.log`, `wait_for_cxrapnzt.log`, `wait_for_00kibu6j.log`). All named logs are under `.local/ai-scratch/`.
- FaceReg isolated backend 1,161 passed in 637.826 s before final node/concurrency changes. Final targeted 10/10 in 24.450 s proved exact acknowledgement, retained references after link/rebuild/rename/undo, concurrent enrollment and upload/delete, and changed node snapshot at the same version. Frontend 107/120 initially, then 115/120 after fixing eight context harness errors, with five matching baseline failures in `photo-batch-download.test.mjs` (`wait_for_vvucmpg4.log`, `wait_for_3ctj1i5k.log`). Build passed in 1.14 s with Vite chunk warning. Fake-media browser checks showed both photos, merge/undo/keep separate and upload, viewer denial with zero photos/no Reports link, and aligned controls without overflow at 390 px (`face-review-{desktop,mobile}.png`).
## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c74604e7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/README.md` | Configure the dedicated relay credential and drain its outbox before rollback | modified | Changed QC 2,140/2,140 | 0d9d537d |
| `apps/faces/enroll.html` | - | modified | not run | f33ce292 |
| `apps/faces/enroll.py` | Allow the FaceReg relay to supply its own bearer without using signup login | modified | Face enrollment check 155/155 | 0d9d537d |
| `apps/faces/enroll_backup_script.gs` | - | modified | not run | f33ce292 |
| `apps/faces/enroll_cloud.py` | Relay private alerts independently of signup enablement and report failures | added | Face enrollment check 155/155 | 0d9d537d |
| `apps/faces/enroll_google_script.gs` | Serialize alert writes with an expiring writer lease | added | Face enrollment check 155/155 | 0d9d537d |
| `apps/faces/enroll_jpeg_decoder.gs` | - | added | not run | 76663392 |
| `apps/faces/help/en.html` | Confirm outbox drain before disabling sync | modified | Hub Help at 390/1280 px, no errors or overflow | e893ef9d |
| `apps/faces/help/ja.html` | Confirm outbox drain before disabling sync | modified | Hub Help at 390/1280 px, no errors or overflow | e893ef9d |
| `apps/faces/help/th.html` | Confirm outbox drain before disabling sync | modified | Hub Help at 390/1280 px, no errors or overflow | e893ef9d |
| `apps/faces/help/zh.html` | Confirm outbox drain before disabling sync | modified | Hub Help at 390/1280 px, no errors or overflow | e893ef9d |
| `apps/faces/index.html` | - | modified | not run | e876bc49 |
| `apps/faces/lang/en.json` | - | modified | not run | e876bc49 |
| `apps/faces/lang/ja.json` | - | modified | not run | e876bc49 |
| `apps/faces/lang/th.json` | - | modified | not run | e876bc49 |
| `apps/faces/lang/zh.json` | - | modified | not run | e876bc49 |
| `apps/faces/service.py` | Start both bounded polling loops through CloudEnrollment | modified | Changed QC 2,124/2,124 | 0af66d1c |
| `config/faces.json` | - | modified | not run | f33ce292 |
| `docs/CHANGELOG.md` | Generate the duplicate review release note | modified | Generated by changelog.py | 0d9d537d |
| `docs/HUB_API.md` | - | modified | not run | 71021ac2 |
| `docs/PLAN.html` | Record the current changed QC result | modified | Generated by changed QC | 39f72a08 |
| `docs/changelog/entries/2026-12-28-face-duplicate-review.md` | Record admin review and Sheet alerts | added | Changed QC 2115/2115 | 9e9f3875 |
| `docs/changelog/entries/2026-12-28-face-enroll-publication-consent.md` | - | added | not run | 5430a418 |
| `docs/changelog/entries/2026-12-28-face-google-enroll.md` | - | added | not run | f33ce292 |
| `docs/changelog/entries/2026-12-29-face-duplicate-alert-delivery.md` | Record the relay, lock and rollback repair | added | Changelog rebuilt and visual evidence linked | e893ef9d |
| `docs/changelog/looks/face-duplicate-report-multi-embed.json` | Capture four localized rollback procedures and document visual review | added | 12 captures; no errors or overflow; eight observations answered | e893ef9d |
| `docs/changelog/looks/face-google-enroll.json` | - | added | not run | f33ce292 |
| `docs/friend/reconize_help_package/help/en.html` | Mirror the rollback procedure | modified | Byte-for-byte source match | e893ef9d |
| `docs/friend/reconize_help_package/help/ja.html` | Mirror the rollback procedure | modified | Byte-for-byte source match | e893ef9d |
| `docs/friend/reconize_help_package/help/th.html` | Mirror the rollback procedure | modified | Byte-for-byte source match | e893ef9d |
| `docs/friend/reconize_help_package/help/zh.html` | Mirror the rollback procedure | modified | Byte-for-byte source match | e893ef9d |
| `docs/plan_state.js` | Publish the current changed QC result | modified | Generated by changed QC | 39f72a08 |
| `docs/system_integral.html` | Register FACE-DUPLICATE and record both draft PRs and their dependencies | modified | Handoff row inspected | c880220f |
| `docs/system_integral_state.js` | Regenerate system plan state for the review handoff | modified | Generated by plan.py | c880220f |
| `docs/systems/app-faces.md` | - | modified | not run | 76663392 |
| `docs/systems/qc.md` | - | modified | not run | e876bc49 |
| `handoff/tasks/face-google-enroll.md` | - | added | not run | 3582c36f |
| `main_python/api_index.json` | - | modified | not run | 71021ac2 |
| `main_python/hub_api_faces.py` | - | modified | not run | f33ce292 |
| `qc/checks/check_face_enroll.py` | Exercise credential scope, retries and signup during a stalled Sheet write | modified | Face enrollment check 155/155; sabotage 2/2 caught | 0d9d537d |

## FaceReg file status
Baseline: Face_Regonize `2051d12`. Merged PRs [#18](https://github.com/ChocolateOwO/Face_Regonize/pull/18) (`5cf1f3df`), [#19](https://github.com/ChocolateOwO/Face_Regonize/pull/19) (`c847debd`).

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `FaceReg/.env.example` | Describe the dedicated outbox bearer | committed | Diff checked | fcccdf6 |
| `FaceReg/.gitignore` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/api/duplicates.py` | Scope relay auth to outbox list and acknowledgement | committed | Isolated backend 10/10 | fcccdf6 |
| `FaceReg/backend/app/config.py` | Load private FaceReg relay bearer | committed | Isolated backend 10/10 | fcccdf6 |
| `FaceReg/backend/app/api/files.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/api/people.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/face_recognition/index.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/main.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/models/models.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/services/event_identity_gallery.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/services/index_sync.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/services/local_video_experiment.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/services/person_links.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/services/storage_service.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/node_agent.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/tests/test_person_links.py` | Verify relay scope, admin access, and fail-closed config | committed | Isolated backend 10/10 | fcccdf6 |
| `FaceReg/frontend/src/App.tsx` | Admin review and reference-photo controls | committed | Production build and synthetic browser | 7abf547 |
| `FaceReg/frontend/src/components/DuplicateReview.tsx` | Admin review and reference-photo controls | committed | Production build and synthetic browser | 7abf547 |
| `FaceReg/frontend/src/components/Layout.tsx` | Admin review and reference-photo controls | committed | Production build and synthetic browser | 7abf547 |
| `FaceReg/frontend/src/pages/People.tsx` | Admin review and reference-photo controls | committed | Production build and synthetic browser | 7abf547 |
| `FaceReg/frontend/src/pages/PersonDetail.tsx` | Admin review and reference-photo controls | committed | Production build and synthetic browser | 7abf547 |
| `FaceReg/frontend/src/pages/Reports.tsx` | Admin review and reference-photo controls | committed | Production build and synthetic browser | 7abf547 |
| `FaceReg/frontend/tests/language-mobile.test.mjs` | Update React test harness for admin access | committed | 115/120, five baseline failures | 06aead6 |
| `FaceReg/frontend/tests/local-video-navigation.test.mjs` | Update React test harness for admin access | committed | 115/120, five baseline failures | 06aead6 |
| `FaceReg/help/en.html` | Describe admin review and reference photos | committed | Production build | 7abf547 |
| `FaceReg/help/ja.html` | Describe admin review and reference photos | committed | Production build | 7abf547 |
| `FaceReg/help/th.html` | Describe admin review and reference photos | committed | Production build | 7abf547 |
| `FaceReg/help/zh.html` | Describe admin review and reference photos | committed | Production build | 7abf547 |
## Next
- Keep draft [MICE #759](https://github.com/Mannaja78520/final_proj_mice/pull/759) labeled `auto-merge` for AI Watch independent review and readiness. Both FaceReg PRs are independently reviewed by Gemini and merged on `ChocolateOwO/Face_Regonize` `main` ([#18](https://github.com/ChocolateOwO/Face_Regonize/pull/18) `5cf1f3df`, [#19](https://github.com/ChocolateOwO/Face_Regonize/pull/19) `c847debd`). After [#758](https://github.com/Mannaja78520/final_proj_mice/pull/758) merges to `main`, verify duplicate-only diff, exact-head CI, independent approval and #759 squash-merge. Production rollout remains paused, including private relay config, Apps Script and packaged partner Help activation.
## Acceptance
- Public enrollment page never exposes another person's photo or alias on duplicate face.
- Very similar face enrollment creates an Admin Report / Duplicate Review item in FaceReg (with both photos visible only after admin login) and logs an alert in the private Google Sheet.
- Admin can merge two entries into one participant with multiple embeddings (and choose which alias to keep) or mark them as distinct people; recognition matches against all stored embeddings for that participant.
## Tried
- Tried 2026-12-28 14:09:33 codex (hard): Gemini read-only plan challenge with scoped files - failed: Headless agy denied its read_file tool before producing a review. Retry with a self-contained brief through Codex.
- Tried 2026-12-28 14:31:46 codex (architect): First focused fake Google Sheet retry QC - failed: 127 passed, 2 failed: new handler used waitLock which the existing adapter does not provide. Reused the established tryLock busy protocol and reran changed QC.
- Stronger 2026-12-28 14:33:58 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-29 11:17:17 codex (hard): a round of work by the program - failed: over its token limit and nothing changed: 3.4M of 3.0M units (start value), nothing ticked off
- Stronger 2026-12-29: Gemini advised at 11:23:42 and on this repair (`wait_for__sbf3dwy.log`); select a short script-lock transaction around a shared writer lease and a route-local dedicated relay token. First repair advisor attempt hit denied `read_file` (`wait_for_lliu4qn7.log`); raw brief succeeded.
- Stronger 2026-12-29 16:38:11 gemini (architect): gemini works on it now, model gemini-4-carbon-high, effort high

## Review findings
By codex, 2026-12-29 12:00 +0700. Fix each one, or write here why it is wrong.

apps/faces/enroll_cloud.py:101 The documented `robot-hub` login gets a 403 from the admin-only FaceReg outbox, leaving Sheet alerts pending without an error. Use a credential scoped to alert delivery and test the watcher with that role. **Fixed:** `0d9d537d` and FaceReg `fcccdf6`: isolated HTTP verified relay delivery and denial of the existing enrollment credential; FaceReg covered allowlisted routes and denied admin/report/photo surfaces.

apps/faces/enroll_cloud.py:127 Disabling QR enrollment stops the alert relay and leaves pending alerts undelivered. Keep the relay running while Sheet sync is enabled and test draining with QR enrollment disabled. **Fixed:** `0d9d537d`: the independent relay tick delivered an alert with QR enrollment false; restoring the old gate failed the test.

apps/faces/enroll_google_script.gs:665 A slow alert write still holds the script lock that signup claims and finishes need. Give alert writes a separate lock and test claim and finish while a Sheet write is stalled. **Fixed:** `0d9d537d`: signup claim and finish passed inside stalled `setValues` while a second alert returned busy; lease expiry allowed replay without a second row. Restoring the shared lock failed the test.

apps/faces/help/en.html:210 The rollback instructions disable sync before checking for pending alerts. Add the FaceReg outbox drain step to all four Help translations and their packaged copies. **Fixed:** four localized step sequences require HTTP 200 `[]`, then a clear queue and Drive file before disabling sync; packaged files match the source bytes.

VERDICT: CHANGES
