# Deploy four-language FaceReg enrollment to Google

Owner: claude
Late: missed 2026-12-28 10:24: Shard 7 failed check_plan_first on enroll_jpeg_decoder.gs; measured local changed QC is 175s and GitHub Full QC is 169s (was left: Commit reviewed browser evidence, rerun changed QC and push the draft) / missed 2026-12-28 12:55: Public Apps Script Version 4 already exists; review capacity and exact installed revision need verification (was left: Add Admin sheet config, real name, PDF rules link, 2-part PDPA, cool unique aliases, remove solo/group, verify browser + QC)
ETA: unknown
Left: AI Watch independent review and merge; confirm private Google storage, run exact-revision signup and backup, then cut over Hub
ETA-why: Draft source is mergeable and GitHub QC passed. AI Watch needs this managed writer to exit before starting code re-review. Live proof and cutover follow approval.
Last commit: 4557bbdb
Queue-reason: review_fix
Priority: urgent
Updated: 2026-12-31 18:59 +0700
Queue: auto
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA327CgA1Tnqkswbmtog65Afq
Lease-until: 2026-12-31 19:44 +0700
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
- User chat, 2026-12-28 12:22: on this branch before live deploy — remove solo/group mode permanently; add optional real name (stored in FaceReg `last_name` + Sheet, public screens keep alias only); Admin config via `FaceEnrollConfig` Sheet tab (field visibility/requiredness, footer note, safe PDF rules link, configurable event/research consent); separate PDPA publication choice (consented/declined without blocking check-in); cool unique random aliases (default EN + selectable local language) with Google duplicate check (`FaceEnrollTaken`). Defer Admin duplicate-face report & multi-embedding to follow-up Face_Regonize task.
- User dispatch, 2026-12-28: keep PR #758 a draft labeled `auto-merge` until AI Watch gets independent approval and marks it ready. The 12:23–13:01 handoff recorded the user's `deploy เลย` after the earlier pause. The separate project already has a later public deployment, so verify it before any replacement or Hub cutover.
- The public page may accept registrations. Keep Sheet and Drive records private, require explicit consent, limit/validate submissions and keep service secrets server-side. Keep actual FaceReg enrollment as the end-to-end acceptance criterion. Google must accept while MICE is offline and sync idempotently when it returns. Never expose the local service directly or claim synced before FaceReg acknowledges. 19:22 codex: write the guest's publication choice to FaceReg's existing photo-mask consent endpoint while retaining biometric opt-in as the enrollment gate. For unfinished receipts repair the old kiosk default on a refusal, preserving admin decisions and newer decisions after a refusal was recorded.

## Doing now
- 2026-12-29 18:02 +0700, codex:auto-20261229175852, architect: repair the six actionable findings below. Owner requires explicit biometric consent, optional configurable separate event consent, publication refusal preserved, and draft review. Limit scope to existing FaceReg APIs, form, backup, and alias worker. Test transient/lost responses, long Unicode snapshots, and anonymous browser recovery before requesting independent review.
- Owned code and checks: `apps/faces/enroll.py`, `apps/faces/service.py`, `apps/faces/enroll_cloud.py`, `apps/faces/enroll.html`, `apps/faces/enroll_google_script.gs`, `apps/faces/enroll_backup_script.gs`, `qc/checks/check_face_enroll.py`. Plan and evidence: `docs/system_integral.html`, `docs/system_integral_state.js`, `handoff/tasks/face-google-enroll.md`, `docs/changelog/looks/face-google-enroll.json`, `docs/CHANGELOG.md`, `docs/changelog/entries/2026-12-29-face-enroll-review-recovery.md`. Update `apps/faces/README.md` and four `apps/faces/help/{en,ja,th,zh}.html` pages with their existing `docs/friend/reconize_help_package/help/` mirrors; unowned worktree edits are excluded.
- Design challenge and reply: the existing next-ID preview does not reserve an ID. Use a private durable Wi-Fi journal with a dedicated stable participant ID, avoid persisting any photo there, and recover confirmed/ambiguous FaceReg writes by exact participant ID. Publish staged alias batches atomically. A blank event label disables the extra event question. Gemini advisor evidence `wait_for_wk1y_xbn.log`. Inspect exact public and backup revisions and isolate the synthetic receipt before any Hub cutover. Check `main_python/web/help/style.css` and generated `main_python/web/help.html` in 390/1280 px for all four Help locales, plus packaged smoke. Refresh `docs/systems/app-faces.md` with systems.py build.
- Prior stage at `42d1ca1c`: isolated candidate exe was 45,542,241 B (100.3 s, `wait_for_aoz6b65o.log`), smoke 6 pages + 6 routes (26.1 s, `wait_for_ra7xh51u.log`), changed QC 2,119/2,119 (272.2 s, `wait_for_57itjtpv.log`). Full earlier findings remain in Git.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7ed78127

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/README.md` | Explain consent, receipt recovery, alias rollout, and backup setup | modified | Help review and isolated setup verified, live pending | db676dd6 |
| `apps/faces/enroll.html` | Separate biometric and event consent, preserve pending receipts, pass RPC arguments | modified | Edge 48 width/language cases, lost reply and reload | db676dd6 |
| `apps/faces/enroll.py` | Persist Wi-Fi publication choice and retry against the stable participant ID | modified | focused restart test | db676dd6 |
| `apps/faces/enroll_backup_script.gs` | Open configured Sheet and Drive IDs, preserve existing columns, append event choice | modified | Node V8 proof, live pending | db676dd6 |
| `apps/faces/enroll_cloud.py` | Publish complete byte-bounded alias batches and service local journal | added | focused 5,300 CJK alias test | db676dd6 |
| `apps/faces/enroll_google_script.gs` | Stage alias snapshots and validate/record event consent separately | added | focused V8 tests | db676dd6 |
| `apps/faces/enroll_jpeg_decoder.gs` | Bundle jpeg-js 0.4.4 for bounded in-process decoding | added | V8 accepts valid JPEG and rejects corrupt scans | 76663392 |
| `apps/faces/help/en.html` | Document Admin Sheet config, real name, 2-part PDPA and cool aliases | modified | Edge 390/1280 px and Help parity | 71e381b1 |
| `apps/faces/help/ja.html` | Document Admin Sheet config, real name, 2-part PDPA and cool aliases | modified | Edge 390/1280 px and Help parity | 71e381b1 |
| `apps/faces/help/th.html` | Document Admin Sheet config, real name, 2-part PDPA and cool aliases | modified | Edge 390/1280 px and Help parity | 71e381b1 |
| `apps/faces/help/zh.html` | Document Admin Sheet config, real name, 2-part PDPA and cool aliases | modified | Edge 390/1280 px and Help parity | 71e381b1 |
| `apps/faces/index.html` | Primary Google QR and collapsible Local Wi-Fi fallback | modified | agent-browser 390/1280 + web_look green | e876bc49 |
| `apps/faces/lang/en.json` | English strings for Google primary QR and local fallback | modified | check_language + check_designer_first | e876bc49 |
| `apps/faces/lang/ja.json` | Japanese strings for Google primary QR and local fallback | modified | check_language green | e876bc49 |
| `apps/faces/lang/th.json` | Thai strings for Google primary QR and local fallback | modified | check_language + web_look green | e876bc49 |
| `apps/faces/lang/zh.json` | Chinese strings for Google primary QR and local fallback | modified | check_language green | e876bc49 |
| `apps/faces/service.py` | Add `/enroll/config`, `/enroll/random`, early-403 POST drain | modified | check_face_enroll 123/123 | f33ce292 |
| `config/faces.json` | Add default `enroll.form` admin settings | modified | check_face_enroll 123/123 | f33ce292 |
| `docs/CHANGELOG.md` | Generated changelog with publication consent repair | modified | changelog.py build | db676dd6 |
| `docs/HUB_API.md` | Regenerated Hub API index with `/api/faces/enroll/config` and `/random` | modified | check_api_index | 71021ac2 |
| `docs/changelog/entries/2026-12-28-face-enroll-publication-consent.md` | Record publication consent repair | added | changelog.py build | 5430a418 |
| `docs/changelog/entries/2026-12-28-face-google-enroll.md` | Record Admin config, real name, 2-part PDPA, cool aliases and browser proof | added | changelog.py + check_web_skills passed | f33ce292 |
| `docs/changelog/entries/2026-12-29-face-enroll-review-recovery.md` | Record consent, receipt, alias and backup review fixes | added | changelog.py build | db676dd6 |
| `docs/changelog/looks/face-google-enroll.json` | Refreshed 12 phone/desktop captures and answered round-2 visual review | added | Gemini GOOD, all 12 views | 5228e1c9 |
| `docs/friend/reconize_help_package/help/en.html` | Mirror 4-language Help updates | modified | Help parity | 71e381b1 |
| `docs/friend/reconize_help_package/help/ja.html` | Mirror 4-language Help updates | modified | Help parity | 71e381b1 |
| `docs/friend/reconize_help_package/help/th.html` | Mirror 4-language Help updates | modified | Help parity | 71e381b1 |
| `docs/friend/reconize_help_package/help/zh.html` | Mirror 4-language Help updates | modified | Help parity | 71e381b1 |
| `docs/system_integral.html` | Plan handoff for draft re-review, CI and deployment pause | modified | plan.py handoff passed | 5228e1c9 |
| `docs/system_integral_state.js` | Generated plan state for the review handoff | modified | plan.py handoff passed | 5228e1c9 |
| `docs/systems/app-faces.md` | Register the decoder and list PublicationJournal in the generated Faces header | modified | systems.py build and verify | 6234c233 |
| `docs/systems/qc.md` | Generated QC system header | modified | check_systems green | e876bc49 |
| `main_python/api_index.json` | Regenerated Hub API index with `/api/faces/enroll/config` and `/random` | modified | check_api_index | 71021ac2 |
| `main_python/hub_api_faces.py` | Add `/api/faces/enroll/config` and `/api/faces/enroll/random` | modified | check_face_enroll + check_faces_sight_log | f33ce292 |
| `main_python/web/help/style.css` | Position the rollback list inside the Help card | modified | 8 localized Help captures, Gemini GOOD | 71e381b1 |
| `main_python/web/help.html` | Rebuild Help and include scoped rollback styling | modified | build_web passed and packaged page serves | 71e381b1 |
| `qc/checks/check_face_enroll.py` | Cover Wi-Fi restart, consent fields, 5,300 CJK aliases and configured backup | modified | 156/156 focused QC | db676dd6 |

## Facts found
- GitHub full QC at `ee92edd6` failed only the task length gate in Linux shard 8 (3,073 passed, one failed). Consolidated the history from that commit here to fit under 150 lines; its original evidence remains in Git.
- `tools/escalate.py:166` reads committed attempts, so modifying the working copy or removing the task cannot resolve the gate. The restored output (`.local/ai-scratch/wait_for_nqmd6tb4.log`) caught all five mutations and ended green. `tools/ai_advisor.py` can record a genuine other-provider answer after it sees the open attempts.
- apps/faces/enroll.html has all four languages and uses file capture, compatible with the Apps Script HTML iframe. Apps Script web apps cannot use a bound script's active Sheet functions at runtime. Open private storage by configured ID. Friend FaceReg backend app/api/people.py:67,155 and models/models.py:29 accept, search and uniquely enforce participant_id. app/api/pdpa.py:35,107 allows recording and exact per-person consent verification. No friend source change required. apps/faces/service.py:1133 and :1419 cover both Hub-started and standalone watcher. main_python/hub_api_faces.py:219 owns the QR link. Existing backup template is POST-only, and the private configured backup URL exists. The backup deployment was inspected only.
- Gemini advisor, configured high advisor route, completed 2026-12-28 01:27 +0700 in 67.6s. Private evidence: .local/ai-scratch/wait_for_96q7ei60.log. Adopted expiring claims, strict secret and consent checks, bounded intake, public-safe errors, and retry classification. Keep affirmative consent evidence in the queue if the FaceReg mirror call fails, and retry it without acking or deleting the person. A private rotating code adds no barrier once included in the shared public link. The queue uses cryptographically random receipts and hard admission limits.
- 2026-12-28 10:20 +0700: changed QC first run 2,046 passed, one failed in 175.2 s (`wait_for_97m7uqyn.log`), plus LAN discovery shutdown noise. The web gate read old HEAD digests with new proof on disk. Committed matching screens and review at 76663392; the focused gate passed 65/65 in 13.1 s. Gemini confirmed the recovery with a fresh changed QC and no unstaged product or review edits (`wait_for_qwvsnn0s.log`); its first request was denied filesystem access and yielded no answer (`wait_for_dc2_0soc.log`).
- Apps Script owner view reconfirmed 2026-12-29: both FaceReg projects are owned by the signed-in account; Public Check-in active Version 4 is dated Dec 28 13:53 ICT, executes as owner, and allows Anyone. Prior fresh anonymous browser opened TH, EN, ZH and JA. Version 1 was also active in the earlier check. No deployment edits made; current storage ACL and exact repaired revision remain unverified.
- Anonymous Version 4 rejected malformed and oversized photos with `photo`, rejected a valid synthetic JPEG without consent with `consent`, and returned `missing` for its receipt. This matches the candidate's private-store gate before the consent check. Independently confirm deployed source and owners before treating it as direct ACL evidence. Playwright used a fake camera and synthetic gradient, never a guest photo. 27.6 s, `.local/ai-scratch/wait_for_2vunu4no.log`.
- Final candidate deep changed QC: 3,833 passed, four failed in 374.3 s (`wait_for_ych28j0d.log`). The detached replay could not attribute three skill reads, committed plan missed Help CSS, the Faces system header needed regeneration, and the RGB dev-link check measured no Hub link on its first frame. The writer worktree passed both web skill and plan gates, 93/93 in 122.4 s (`wait_for_h3wgloc0.log`). Regenerated system map verified sound. Isolated RGB rerun passed 19/19 in 31.0 s (`wait_for_wrsrvd67.log`), with no RGB product/test files in the branch diff. Earlier deployment-evidence QC 2,109/2,109 in 256.3 s (`wait_for_t1q8zsgu.log`). Repeat: 3,836 passed, Hub orphan cleanup failed, RGB passed both retries (351.6 s, `wait_for_btnixkpz.log`). Hub stop passed alone 15/15 in 17.6 s (`wait_for_8oj4ulbc.log`). Gemini advised preserving failure evidence, leaving unrelated shutdown/RGB code untouched, and keeping their local cause unproven (`wait_for_y80g3tu_.log`).
- Disposable real FaceReg `2051d122c835` with the local Apps Script queue harness accepted one offline synthetic receipt, synced one participant after a lost acknowledgement, and cleaned staging. It reported `consented` after a `declined` choice in both Google and Wi-Fi paths. FaceReg photo processing uses `/api/pdpa` and ignores `pub_no`. Before-fix witness 25.9 s in `wait_for_j8hgojnw.log`; first harness run used an unpaginated list as an envelope, corrected in `wait_for_wogzv6v8.log` follow-up.
- Gemini advisor confirmed the false-consent retry hazard at 19:20 ICT. The first advisory attempt hit headless read permission (`wait_for_lo024s6n.log`); a self-contained prompt worked (`wait_for_9g8rgmk7.log`). Followed the privacy-safe retry choice while preserving admin and later decisions.
- Fixed candidate against the same disposable real FaceReg: publication `declined` in both Google queue and Wi-Fi, one participant and backup request after lost ACK, staged photo cleaned, then a fresh station check-in recognized the declined participant. The Apps Script queue and backup receiver were isolated harnesses. Evidence `wait_for_wuudbi8r.log`; focused QC 130/130 in 8.0 s (`wait_for_jmndlavk.log`); post-`5430a418` changed QC 2,116/2,116 passed in 250.6 s (`wait_for_z7jvekpu.log`).

## Next

- 2026-12-31 (user said do it, project thread): first fix the two open findings from the Gemini review of d0d7dd8f (.local/ai_watch/gemini-face-google-enroll-review.log in the main checkout): enroll_google_script.gs:231 syncAliases_ needs plain-text format before setValues; enroll.py:516 rows with confirmed no participant must not retry forever. Then merge origin/main. Another thread stacks an enroll.html restyle PR on this branch: never rebase or force-push.

- Keep draft PR #758 labeled `auto-merge`. AI Watch starts independent code review after this managed writer exits, marks it ready on approval, and follows CI and squash merge. The merge gate tracks the code. Keep this task open for the deployment acceptance checks below.
- Compare Version 4 with branch source and verify owner-only storage. Use an isolated queue or ensure a receipt-specific test cannot consume another guest's record or replace the production alias mirror. Prove one synthetic offline signup transferred once into isolated real FaceReg with exact receipt and consent, staging cleanup, and the separate backup and Wi-Fi fallback. Rebuild and verify the merged Hub on the intended PC. No physical camera needed.

## Done
- Full pre-review evidence, failed approaches, screenshots, plan-review dispositions and rollout history are preserved in ee92edd6. Key evidence: local changed QC 2,004/2,004 in 176.6 s; CI full QC green at 93717b67 in 3m21s; corrected PR body gate at 006f77ea; genuine Gemini escalation recorded below. Initial PyInstaller proof 111 s in wait_for_o59sw4ub.log. Rebuild from merged source before intended PC verification.
- Final 12 camera-free phone/desktop views passed visual review with no console errors or horizontal overflow, max Help CLS 0.081 (`wait_for_o6xekd80.log`, Gemini GOOD `wait_for_4uvn95oc.log`). Localized capture first caught an intermediate encoding error (`wait_for_g7ul9btl.log`); UTF-8 rewrite passed. Earlier five mutations were caught and restored, 71/71 (`wait_for_nqmd6tb4.log`, `wait_for_cjxl817o.log`).
- Candidate excluding production deployment: exact localized build 45,549,771 B (`wait_for__3vl7e5m.log`); six pages plus six routes in 22.8 s (`wait_for_qwia1lys.log`). Intermediate build 45,550,978 B in 107.8 s, six pages plus six routes in 25.1 s (`wait_for_gfi_xe4h.log`, `wait_for_sv44740i.log`). Separate projects and storage exist; original backup untouched. Merged main 66369893 at 4557bbdb, regenerated the changelog, and verified it plus system map, API index, plan, skills and visual gates, 197/197 in 156.5 s (`wait_for_7pwcv2ic.log`). GitHub quick and full QC, including Windows, passed 4557bbdb at 19:05 ICT.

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
- Tried 2026-12-28 10:03:21 codex (architect): Run the first V8 review regression suite - failed: Two fixture assertions used the old photo payload and a singular consent field; corrected and reran 114/114 in 9.3 s
- Tried 2026-12-28 10:18:30 codex (architect): Run changed QC before committing the reviewed screen changes - failed: check_web_look uses HEAD screen digests and compared them with the newer proof on disk; 2046 passed, one failed
- Stronger 2026-12-28 10:20:07 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-28 12:29:13 gemini (architect): a code change - failed: still red: check_face_enroll
- Tried 2026-12-28 12:29:41 gemini (architect): a code change - failed: still red: check_face_enroll
- Stronger 2026-12-28 12:40:38 codex (hard): Codex independent review (2026-12-28 12:36) audited enroll_google_script.gs, enroll.py, enroll_cloud.py, enroll_backup_script.gs and enroll.html; all 6 code findings fixed (explicit biometric opt-in, syncAliases ACL + alias-only scope + atomic grid write, startup/periodic alias sync, legacy Wi-Fi compat, append-only backup columns).
- Tried 2026-12-29 18:54:58 codex (architect): Run branch-wide changed QC from a detached checkout at 5228e1c9 - failed: 3833 passed, four failed. Writer skill reads were not attributed in detached context, plan missed Help CSS in committed task, Faces header needed regeneration, and RGB dev link was missing on first frame. Scoped RGB rerun passed 19/19.
- Tried 2026-12-29 19:05:57 codex (architect): Repeat changed QC with committed plan, regenerated map, and recorded skill opens - failed: 3836 passed, one Windows synthetic orphan-process cleanup assertion failed during parallel QC; RGB timing failed in parallel and passed alone twice. GitHub quick and full QC passed on the current merged source.
- Stronger 2026-12-29 19:07:09 gemini (hard): Gemini advised after both changed-QC failures, wait_for_y80g3tu_.log. Hub stop and RGB passed alone, and current Windows CI passed. Document both local failures without attributing a root cause; review the FaceReg scope without modifying these paths.

## Plan review
Plan decision: codex - All round 1 & 2 plan findings resolved and preserved in git history (`ee92edd6`, `76663392`).
- Round 1, claude: CHANGES (all 6 findings addressed and preserved in git history `ee92edd6`)
- Round 2, codex: CHANGES (all 4 gaps addressed and preserved in git history `76663392`)

## Review findings
By codex, 2026-12-29 17:58 +0700. Fix each one, or write here why it is wrong.

apps/faces/enroll.py:547 — Wi-Fi enrollment reports success even when FaceReg fails to record a publication refusal. Persist and retry the choice against the existing participant until FaceReg confirms it, and cover this path with a transient-failure test.  
apps/faces/enroll.html:474 — An Admin label can replace the only biometric consent disclosure, and the event consent visibility and requiredness settings have no effect. Keep the biometric disclosure mandatory and apply those settings to a separate event consent field.  
apps/faces/enroll.html:613 — The Promise callback reads its own `arguments`, so Google’s random alias request drops the selected language and defaults to Thai. Forward the RPC arguments explicitly and test Chinese and Japanese through the page.  
apps/faces/enroll.html:701 — A lost upload reply hides **Check registration status** even when Google may have saved the photo. Keep status checking available for the saved receipt until Google confirms whether the guest needs to resubmit.  
apps/faces/enroll_cloud.py:70 — The alias mirror silently drops names after 5,000, and Unicode-heavy snapshots can exceed the Apps Script request limit before that. Publish complete snapshots in size-bounded batches.  
apps/faces/enroll_backup_script.gs:58 — The backup web app uses an active spreadsheet binding unavailable to web-app requests, so it can upload the photo and then fail to write the row. Open the configured spreadsheet by ID and verify the deployed backup with synthetic data.  
handoff/tasks/face-google-enroll.md:108 — Live evidence covers rendering and rejection. Before Hub cutover, verify owner-only storage and use one synthetic receipt on the exact deployed revision to prove offline queueing, exactly-once FaceReg delivery, and staging cleanup.

Repair evidence, 2026-12-29: Wi-Fi journals the choice before creating the participant and returns pending until FaceReg confirms. Biometric consent and configurable event terms are separate. The browser forwards RPC arguments and keeps its receipt after a dropped reply. Alias snapshots become visible after every bounded batch arrives. Backup opens its configured Sheet before a photo write. Initial focused QC hit a reused test receipt (135 passed, two failures, 80.5 s, `wait_for_qal3iw8c.log`); using a distinct fixture yielded 156/156 in 9.4 s (`wait_for_lab3v456.log`). Edge verified Chinese and Japanese RPCs, lost-reply and reload recovery, and 48 language/width cases with no overflow or errors, maximum CLS 0.080 (`wait_for_99v3528y.log`). Live exact-revision queue and backup remain open; Version 4 proves rendering and anonymous rejection. All four mutations were caught and restored (`wait_for_buhfjc24.log`). UTF-8 fixed a capture wrapper error and produced 12 views (largest Help CLS 0.081, `wait_for_nbamel1f.log`). Gemini found clipped list alignment, no backup gap, a page label mismatch, English duplication and Thai wording (`wait_for_mx_day5i.log`); corrected in Help. Real FaceReg c847debd accepted one offline queued photo in the harness but returned 422 for the drawn test portrait (`wait_for_d6yes082.log`). A previously generated synthetic portrait then passed against the same disposable FaceReg commit: one queued receipt, one participant and backup write after lost ACK, publication declined on Google and Wi-Fi, staged photo cleaned, and check-in recognized (`wait_for_zypj4s76.log`).

VERDICT: CHANGES
