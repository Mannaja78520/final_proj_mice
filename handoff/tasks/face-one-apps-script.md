# One Apps Script for face sign-up and backup

Owner: claude
Status: doing
Kind: project
Tier: normal
Priority: urgent
Branch: claude/enroll-page-themes
Updated: 2026-12-31 23:50 +0700
Last commit: a1dd5020
Plan: FACE-GOOGLE
Waiting-for: user

## Goal
One spreadsheet ("MICE Face Enroll Backup", private, owner's Google account) with ONE bound Apps Script project
and ONE web app. **That project is the only one to edit** (Extensions -> Apps Script in that sheet).

## Requirements and decisions
- User, 2026-12-31: too many scripts and sheets; keep one, point everything at it, say on the board which one to edit;
  the script must open from the sheet; make the sign-up page nicer with a light/dark choice; connect it to MICE.
- Coordinator, 2026-12-31: copy and verify data first, move extras to trash (no permanent delete).
  The gacha prize and APOE stock scripts do other jobs and stay.

## State 2026-12-31 23:50
- Edit ONLY bound project "MICE FaceReg Enrollment" (web app version 2: sign-up page, queue, backup).
- Laptop on origin/main; .local/faces_enroll_cloud.json and faces_backup.json point to it (old one in .bak-20261231).
- End to end passed with TEST-E2E into a disposable Reconize. Not tried: a real backup row, the real Reconize.
- Trashed (30 days): project "MICE FaceReg Public Check-in", sheet "MICE FaceReg Check-in Queue".
- Intake is paused: auto mode blocked opening it; the user was asked.

## Next
1. User's answer: open intake (INTAKE_PAUSED=false) or keep closed.
2. Old bound "Untitled project" (Dec 25): Google only offers permanent delete, needs the user's yes.
3. PR 771: run tools/web_look.py review on a PC, then independent review and merge.
