# One Apps Script for face sign-up and backup

Owner: claude
Status: doing
Kind: project
Tier: normal
Priority: urgent
Branch: claude/enroll-page-themes
Updated: 2027-01-01 00:16 +0700
Last commit: a1dd5020
Plan: FACE-GOOGLE
Waiting-for: ci

## Goal
One spreadsheet ("MICE Face Enroll Backup", private, owner's Google account) with ONE bound Apps Script project
and ONE web app. **That project is the only one to edit** (Extensions -> Apps Script in that sheet).

## Requirements and decisions
- User, 2026-12-31: too many scripts and sheets; keep one, point everything at it, say on the board which one to edit;
  the script must open from the sheet; make the sign-up page nicer with a light/dark choice; connect it to MICE.
- Coordinator, 2026-12-31: copy and verify data first, move extras to trash (no permanent delete).
  The gacha prize and APOE stock scripts do other jobs and stay.

## State 2027-01-01 00:16
- Edit ONLY bound project "MICE FaceReg Enrollment" (web app version 2: sign-up page, queue, backup). It is the only Apps Script left.
- Laptop on origin/main; .local/faces_enroll_cloud.json and faces_backup.json point to it.
- End to end passed with TEST-E2E into a disposable Reconize. Not tried: a real backup row, the real Reconize.
- User, 2026-12-31: opened intake (card) and ordered the old Dec 25 script deleted for good. Both done.
- Trashed (30 days): project "MICE FaceReg Public Check-in", sheet "MICE FaceReg Check-in Queue".

## Next
1. PR 771: web_look review on the laptop, then checks, ready and auto-merge.
