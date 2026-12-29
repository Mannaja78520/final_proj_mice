# Admin duplicate-face report, Sheet alert, and FaceReg multi-embedding

Owner: codex
ETA: unknown
Left: Fix and verify alert isolation and rollback, integrate #758, then obtain exact-head CI and AI Watch review
ETA-why: Review found alert contention and an incomplete rollback. #758 is a separate draft with a merge conflict
Queue-reason: escalate
Priority: urgent
Conversation: auto-20261229111717
Lease-until: 2026-12-29 12:14 +0700
Status: doing
Waiting-for:
Updated: 2026-12-29 11:29 +0700
Branch: claude/face-duplicate-report-multi-embed
Last commit: aa34eb07
Plan: FACE-DUPLICATE
Kind: project
Tier: architect
Queue: auto

## Goal
Detect very similar faces during enrollment without exposing other guests' photos on the public page, alert Admin/Staff on a dedicated FaceReg Report / Duplicate Review page plus Google Sheet alert log, and support multi-embedding per participant in Face_Regonize for higher recognition accuracy.

## Requirements and decisions
- User chat, 2026-12-28 12:22 & 14:01: NEVER show another guest's face photo or allow self-service account merge on the public enrollment page (PDPA/biometric privacy & account-takeover prevention).
- User chat, 2026-12-28 12:22: When FaceReg detects a very similar existing face on enrollment, alert Admin in a Report / Duplicate Review page in FaceReg (after admin login, showing both faces side-by-side so Admin/Staff can merge or keep separate) AND send an alert row to the private Google Sheet.
- User chat, 2026-12-28 12:22: Support multi-embedding per participant in Face_Regonize (store multiple reference face photos/embeddings per person and match against all of them when Admin merges a duplicate or adds photos; separate people remain separate entries).
- User chat, 2026-12-28 14:01: Assign to Codex via managed AI Watch queue (no security-question field on guest form; staff verify the guest in person).

## Plan & file ownership
1. FaceReg first, in `../wt_face_report_reconize` on `codex/face-duplicate-report-multi-embed`, based on `2051d12`. Reuse the reversible merge and existing recognition vectors. Add storage and matching for explicitly added reference photos, compare on enrollment, and move the shared review UI to Reports with admin authorization.
2. MICE second, based on the Google enrollment contract in draft [#758](https://github.com/Mannaja78520/final_proj_mice/pull/758). Relay pending FaceReg events to a private sheet using the existing server-side sync authorization. Retry by alert ID without altering guest enrollment responses or confirmation.
3. Two draft PRs with `auto-merge` for distinct repositories. Verify the public, admin, enrollment retry and old-data paths using isolated data. Keep this task accountable for both PRs and integration evidence.

## Doing now
- 2026-12-29, Codex: address #759 review findings. Isolate alert polling from claim/finish in `apps/faces/enroll_cloud.py` + `apps/faces/service.py`, shrink the alert lock in `apps/faces/enroll_google_script.gs`, and prove behavior in `qc/checks/check_face_enroll.py`. Update the drain procedure in `apps/faces/README.md`.
- Before delivery, integrate #758's consent fix and verify alert and declined-publication assertions together. #758 is owned by Gemini and currently conflicts with main. Once it merges, preserve branch history and compare #759's retargeted diff against the merged base. AI Watch owns review and draft readiness.
- Acceptance check before work: preserve guest privacy and staff review, eliminate relay latency on signup, require an empty private outbox before rollback, and keep the patch limited to the relay, its tests and its operator instructions. Production rollout remains paused.

## Facts found
- 2026-12-29 11:19 ICT: `check` reported `NEWER_HEAD` from `115b9b49`; fetched `d72524fd`, then `CONTINUE`. Pre-existing generated web changes excluded. Debugging, contract-check, verification and token-thrift skills loaded. Signup `step()` currently calls alert HTTP before `claim`; the Apps Script alert handler also holds the signup script lock.
- Gemini hard advisor (`.local/ai-scratch/wait_for_bizukgbf.log`) confirmed the need to preserve cross-caller dedupe. Apps Script documents `getUserLock()` per current user, so retain the script lock for tab writes and flush, validate private storage outside it, and defer alert delivery if the lock is busy.
- 2026-12-29 11:28 ICT: focused Face enrollment QC green before and after restoring the fix. Sabotage put alert delivery back before claim, and only the stalled-alert assertion failed (1/1 caught, 143 s elapsed, `.local/ai-scratch/wait_for_ex4bqwu5.log`).
- 2026-12-28 19:34 ICT (Gemini independent review of Codex changes): MICE #759 (`115b9b49`) failed `quick-qc` only for missing `Not run:` in PR body and `Full QC` `linux (2)` only for `check_handoff_fields` (`unknown header field 'PR'`); all other 8 shards passed. Audit of MICE #759 (`enroll_cloud.py`, `enroll_google_script.gs`, `check_face_enroll.py`) and FaceReg #18 (`06aead6`, 26 files) found 0 blocking defects; re-ran `test_person_links.py` (10/10 passed in 22.593 s). Posted `VERDICT: APPROVE` on FaceReg #18, marked ready, and merged via auto-merge (`5cf1f3df`, 2026-12-28T12:34:52Z).
- 2026-12-28 14:45 ICT: [MICE #759](https://github.com/Mannaja78520/final_proj_mice/pull/759), implementation checkpoint 9e9f3875, and [FaceReg #18](https://github.com/ChocolateOwO/Face_Regonize/pull/18), head 06aead6, are open drafts with auto-merge. GitHub queued MICE quick-QC and Full QC on 9e9f3875. The prerequisite MICE #758 is still draft at 71021ac2.
- FaceReg PR #14 is already on main as `1062537`. `person_links.py` keeps original records and consent/history. `index.py` matches each original vector then resolves the linked participant to the chosen primary. Extend that behavior for explicit photo additions.
- FaceReg `api/duplicates.py` uses `get_current_user`, which permits non-admin humans on GET. Use the existing admin guard for the report. Photos must be fetched through signed-in routes.
- MICE #758 (draft, green, `71021ac2`) uses a stable receipt for offline enrollment and a secret-authenticated Apps Script poll. Treat Sheet delivery independently of signup acknowledgement.
- FaceReg main working copy is behind and has untracked user files. Left it in place and created an isolated branch from fetched main. No real participant data or credentials opened.
- Gemini headless advisor declined `read_file`; local record `.local/ai-scratch/wait_for_iwbaaz9x.log`. Retried with a self-contained, scoped Codex advisor brief.
- Codex advisor confirmed three integration risks in the plan challenge (`.local/ai-scratch/wait_for_ci7r24ex.log`): simultaneous enrollment, retained references after linking and undo, and a lost Sheet response after writing. Serialize comparison with the enrollment write, retain ownership of the source reference, and use an opaque event ID as the Sheet idempotency key.

- MICE changed QC passed 2,115 checks in 193.5 s after the Sheet handler switched to the existing tryLock busy protocol. The first focused run passed 127 checks and failed two retry assertions because the test adapter implements tryLock; the Gemini recovery review confirmed the revised protocol (`.local/ai-scratch/wait_for_7w__stbk.log`, `wait_for_cxrapnzt.log`, and `wait_for_00kibu6j.log`).
- The FaceReg backend full isolated suite passed 1,161 tests in 637.826 s before the final node and concurrency checks. The final targeted suite passed all 10 tests in 24.450 s. It covers exact private outbox acknowledgement, retained references after link/rebuild/rename/undo, simultaneous enrollments, an overlapping reference upload and deletion, and a changed node snapshot at the same remote version.
- FaceReg production build passed in 1.14 s, with Vite's large chunk warning. Browser checks used synthetic records and fake media devices. Both photos loaded, merge/undo/keep separate and upload worked, the viewer was denied with zero photos and no Reports link, and at 390 px the page had zero horizontal overflow and the merge buttons aligned. Screenshots `.local/ai-scratch/face-review-{desktop,mobile}.png`.
- The initial frontend suite ran 107/120. Matching named cases against the base showed eight test harness errors caused by the new React context. Fixed the harnesses and verified 115/120, with the five identical baseline failures in `photo-batch-download.test.mjs` (`.local/ai-scratch/wait_for_vvucmpg4.log` and `wait_for_3ctj1i5k.log`).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c74604e7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/README.md` | Document private duplicate alerts and require an empty outbox before rollback | modified | not run | uncommitted |
| `apps/faces/enroll.html` | - | modified | not run | f33ce292 |
| `apps/faces/enroll.py` | - | modified | not run | f33ce292 |
| `apps/faces/enroll_backup_script.gs` | - | modified | not run | f33ce292 |
| `apps/faces/enroll_cloud.py` | Relay and acknowledge private FaceReg alerts outside the signup worker | added | not run | uncommitted |
| `apps/faces/enroll_google_script.gs` | Write idempotent private alerts and defer when the script lock is busy | added | not run | uncommitted |
| `apps/faces/enroll_jpeg_decoder.gs` | - | added | not run | 76663392 |
| `apps/faces/help/en.html` | - | modified | not run | f33ce292 |
| `apps/faces/help/ja.html` | - | modified | not run | f33ce292 |
| `apps/faces/help/th.html` | - | modified | not run | f33ce292 |
| `apps/faces/help/zh.html` | - | modified | not run | f33ce292 |
| `apps/faces/index.html` | - | modified | not run | e876bc49 |
| `apps/faces/lang/en.json` | - | modified | not run | e876bc49 |
| `apps/faces/lang/ja.json` | - | modified | not run | e876bc49 |
| `apps/faces/lang/th.json` | - | modified | not run | e876bc49 |
| `apps/faces/lang/zh.json` | - | modified | not run | e876bc49 |
| `apps/faces/service.py` | Start both bounded polling loops through CloudEnrollment | modified | not run | uncommitted |
| `config/faces.json` | - | modified | not run | f33ce292 |
| `docs/CHANGELOG.md` | Generate the duplicate review release note | modified | Generated by changelog.py | 9e9f3875 |
| `docs/HUB_API.md` | - | modified | not run | 71021ac2 |
| `docs/PLAN.html` | Record the current changed QC result | modified | Generated by changed QC | 9e9f3875 |
| `docs/changelog/entries/2026-12-28-face-duplicate-review.md` | Record admin review and Sheet alerts | added | Changed QC 2115/2115 | 9e9f3875 |
| `docs/changelog/entries/2026-12-28-face-google-enroll.md` | - | added | not run | f33ce292 |
| `docs/changelog/looks/face-google-enroll.json` | - | added | not run | f33ce292 |
| `docs/friend/reconize_help_package/help/en.html` | - | modified | not run | f33ce292 |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | f33ce292 |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | f33ce292 |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | f33ce292 |
| `docs/plan_state.js` | Publish the current changed QC result | modified | Generated by changed QC | 9e9f3875 |
| `docs/system_integral.html` | Register FACE-DUPLICATE and record both draft PRs and their dependencies | modified | Handoff row inspected | f6d71a3c |
| `docs/system_integral_state.js` | Regenerate system plan state for the review handoff | modified | Generated by plan.py | f6d71a3c |
| `docs/systems/app-faces.md` | - | modified | not run | 76663392 |
| `docs/systems/qc.md` | - | modified | not run | e876bc49 |
| `handoff/tasks/face-google-enroll.md` | - | added | not run | 71021ac2 |
| `main_python/api_index.json` | - | modified | not run | 71021ac2 |
| `main_python/hub_api_faces.py` | - | modified | not run | f33ce292 |
| `qc/checks/check_face_enroll.py` | Exercise lost-response retry, lock contention and signup during a stalled alert | modified | not run | uncommitted |

## FaceReg file status

Baseline: Face_Regonize `2051d12`. Source PR [#18](https://github.com/ChocolateOwO/Face_Regonize/pull/18).

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `FaceReg/.gitignore` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
| `FaceReg/backend/app/api/duplicates.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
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
| `FaceReg/backend/tests/test_person_links.py` | Private duplicate outbox or multi-reference recognition | committed | Isolated backend; final targeted 10/10 | 7abf547 |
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
- [FaceReg #18](https://github.com/ChocolateOwO/Face_Regonize/pull/18) is independently reviewed by Gemini and merged to `ChocolateOwO/Face_Regonize` `main` (`5cf1f3df`).
- Once [MICE #759](https://github.com/Mannaja78520/final_proj_mice/pull/759) `quick-qc` and `full-qc` pass on the repaired head, AI Watch runs independent review on MICE #759 and marks it ready. After prerequisite [MICE #758](https://github.com/Mannaja78520/final_proj_mice/pull/758) merges to `main`, confirm MICE #759 targets `main`, verify green checks and squash-merge, then mark this task delivered.
- Integration evidence uses synthetic data and a fake Apps Script service. Production Sheet, real camera, and live Google rollout remain paused pending separate authorization.

## Acceptance
- Public enrollment page never exposes another person's photo or alias on duplicate face.
- Very similar face enrollment creates an Admin Report / Duplicate Review item in FaceReg (with both photos visible only after admin login) and logs an alert in the private Google Sheet.
- Admin can merge two entries into one participant with multiple embeddings (and choose which alias to keep) or mark them as distinct people; recognition matches against all stored embeddings for that participant.

## Tried
- Tried 2026-12-28 14:09:33 codex (hard): Gemini read-only plan challenge with scoped files - failed: Headless agy denied its read_file tool before producing a review. Retry with a self-contained brief through Codex.
- Tried 2026-12-28 14:31:46 codex (architect): First focused fake Google Sheet retry QC - failed: 127 passed, 2 failed: new handler used waitLock which the existing adapter does not provide. Reused the established tryLock busy protocol and reran changed QC.
- Stronger 2026-12-28 14:33:58 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-29 11:17:17 codex (hard): a round of work by the program - failed: over its token limit and nothing changed: 3.4M of 3.0M units (start value), nothing ticked off
- Stronger 2026-12-29 11:23:42 gemini (hard): gemini answered as advisor, model gemini-4-neon-high

## Review findings
By codex, 2026-12-29 11:15 +0700. Fix each one, or write here why it is wrong.

apps/faces/enroll_cloud.py:130 A slow duplicate-alert request delays the next signup claim even when the signup queue is healthy. Run alert delivery independently and test that a stalled alert cannot delay claim or finish.

apps/faces/README.md:37 The rollback can disable the relay while duplicate alerts are still pending, including one generated by the final signup. Require the FaceReg alert outbox to drain before disabling sync.

handoff/tasks/face-duplicate-report-multi-embed.md:132 Retargeting after #758’s squash merge leaves add/add conflicts in the two relay files, and the current #759 checkout still records declined publication as consent. Replay the duplicate-only commits on the merged base and rerun the alert and consent checks together.

VERDICT: CHANGES
