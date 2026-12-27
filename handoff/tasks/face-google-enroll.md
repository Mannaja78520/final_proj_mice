# Deploy four-language FaceReg enrollment to Google

Owner: gemini
Last commit: fccbf536
Queue-reason: escalate
Priority: urgent
Updated: 2026-12-28 01:11 +0700
Queue: auto
Conversation: auto-20261228011104
Lease-until: 2026-12-28 01:56 +0700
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
1. Read current rules, faces subsystem docs, UI profile and skills. Use structured planning and independent review for cloud intake, private handoff and offline retry. Confirm exact owned paths before editing.
2. Reuse the four-language enrollment markup in apps/faces/enroll.html and FaceEnroller path in apps/faces/enroll.py. Extend Apps Script with a Google-facing UI transport and durable submissions. Determine minimal durable sync/ack integration and verify both startup modes. Plan any coupled Hub entry-point changes, including packaging, before editing.
3. Update four-language Help, targeted tests and changelog. Run changed QC and independent review, follow PR through auto-merge, then deploy from verified source and test public access in a fresh session with synthetic data. Keep browser work with the signed-in interactive chat if worker access is unavailable.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/face-google-enroll.md | Requested scope and acceptance | queued planning | not run | uncommitted |
| apps/faces/enroll.html | Reuse four-language page | pending | not run | uncommitted |
| apps/faces/enroll_backup_script.gs | Google intake and existing backup contract | pending | not run | uncommitted |
| apps/faces/enroll.py | Sync enrollment through existing validation | pending | not run | uncommitted |
| qc/checks/check_face_enroll.py | Both enrollment paths and retry | pending | not run | uncommitted |

## Facts found
- apps/faces/enroll.html already has all four languages. Its existing fetch calls target the MICE enrollment/check routes.
- Google project copy contains backup Code.gs. The checked-in template is POST-only. A private local backup URL exists. No deployment modifications have been made.

## Next
1. Confirm worker starts and owns the task branch from fresh origin/main. Review minimum sync design before implementation.

## Acceptance
Public Google /exec renders all four languages in a clean anonymous session and completes a synthetic consented registration. With MICE temporarily unavailable the Google registration queues, then reaches FaceReg once when MICE returns. The current MICE path and Google backup still work. Verify negative tests for missing consent, malformed/oversized input, and private Sheet/Drive. Verify merged PR and deployed version.
