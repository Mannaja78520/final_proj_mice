# Deploy four-language FaceReg enrollment to Google

Owner: gemini
ETA: unknown
Left: Build and test the Google queue and FaceReg sync, then review, merge and deploy
ETA-why: The FaceReg retry contract and Google deployment access must be verified before timing is known
Last commit: 8e4c79d0
Queue-reason: handoff
Priority: urgent
Updated: 2026-12-28 01:32 +0700
Queue: auto
Conversation: auto-20261228013237
Lease-until: 2026-12-28 02:17 +0700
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
- Architect/high, one coupled PR: the Google queue contract, watcher, and QR/fallback must change together. The previous failover created claims only. Scope and names reconciled from clean HEAD 8e4c79d0 against origin/main cc67bb6d and the live lease.
- Use a separate Apps Script project/version for the public page, the existing HTML, private Sheet/Drive storage, and authenticated outbound pull/ack. No new friend-repo code or ingress. The local QR fallback and original backup deployment retain their own paths.
- Use Google receipt as the basis for FaceReg's unique participant ID, recover by exact participant ID, and verify the recorded consent before final ACK. Use expiring per-row claims and status by receipt. Reject bad images or colliding aliases with a localized retry message. Use bounded intake, strict consent, generic failures, and a private folder. The guest gets the final result only after FaceReg responds.
- Plan review, localized Help, targeted fault checks, safe browser test, changed QC, draft PR with auto-merge, then deploy the reviewed version and verify real FaceReg with a synthetic registration.
- Skills: repo planning (grill-me/grilling/codebase-design), mice-debugging/mice-contract-check/mice-verification, token-thrift, and web-ui. No consequential unanswered design choice for implementation. Deployment account restrictions and actual project/link identity remain to verify.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/face-google-enroll.md | Planning, requirements and evidence | planned | lease CONTINUE, rule generator check green | this checkpoint |
| docs/system_integral.html | FACE-GOOGLE plan entry | planned | plan.py add | this checkpoint |
| docs/system_integral_state.js | Generated plan state entry | planned | plan.py add | this checkpoint |
| apps/faces/enroll.html | Shared Google and local UI | pending | not run | uncommitted |
| apps/faces/enroll_google_script.gs | Anonymous intake, private Sheets/Drive lease queue | pending | not run | uncommitted |
| apps/faces/enroll_cloud.py | External queue worker and private settings | pending | not run | uncommitted |
| apps/faces/enroll.py | Retry through existing FaceReg enrollment path | pending | not run | uncommitted |
| apps/faces/service.py | Start the same worker in both modes | pending | not run | uncommitted |
| main_python/hub_api_faces.py | Primary link and local fallback | pending | not run | uncommitted |
| apps/faces/index.html | QR and fallback on Faces | pending | not run | uncommitted |
| apps/faces/help/en.html | Guest and operator Help | pending | not run | uncommitted |
| apps/faces/help/th.html | Guest and operator Help | pending | not run | uncommitted |
| apps/faces/help/zh.html | Guest and operator Help | pending | not run | uncommitted |
| apps/faces/help/ja.html | Guest and operator Help | pending | not run | uncommitted |
| apps/faces/README.md | Deployment and rollback | pending | not run | uncommitted |
| qc/checks/check_face_enroll.py | Local parity, lost replies and recovery | pending | not run | uncommitted |

## Facts found
- apps/faces/enroll.html has all four languages and uses file capture, compatible with the Apps Script HTML iframe. Apps Script web apps cannot use a bound script's active Sheet functions at runtime. Open private storage by configured ID.
- Friend FaceReg backend app/api/people.py:67,155 and models/models.py:29 accept, search and uniquely enforce participant_id. app/api/pdpa.py:35,107 allows recording and exact per-person consent verification. No friend source change required.
- apps/faces/service.py:1133 and :1419 cover both Hub-started and standalone watcher. main_python/hub_api_faces.py:219 owns the QR link. Existing backup template is POST-only, and the private configured backup URL exists. No Google changes made.
- Gemini advisor, configured high advisor route, completed 2026-12-28 01:27 +0700 in 67.6s. Private evidence: .local/ai-scratch/wait_for_96q7ei60.log. Adopted expiring claims, strict secret and consent checks, bounded intake, public-safe errors, and retry classification. Keep affirmative consent evidence in the queue if the FaceReg mirror call fails, and retry it without acking or deleting the person. A private rotating code adds no barrier once included in the shared public link. The queue uses cryptographically random receipts and hard admission limits.
- The previous check returned NEWER_HEAD on the supplied SHA, then CONTINUE at 8e4c79d0 after fetching. No draft existed.

## Next
- Build and checkpoint the queue contract and watcher, then complete the UI/Help/browser proof and draft PR.

## Acceptance
Public Google /exec renders all four languages in a clean anonymous session and completes a synthetic consented registration. With MICE temporarily unavailable the Google registration queues, then reaches FaceReg once when MICE returns. The current MICE path and Google backup still work. Verify negative tests for missing consent, malformed/oversized input, and private Sheet/Drive. Verify merged PR and deployed version.
