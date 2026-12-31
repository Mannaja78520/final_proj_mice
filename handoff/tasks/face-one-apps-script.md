# One Apps Script for face sign-up and backup

Owner: claude
Status: doing
Kind: project
Tier: normal
Priority: urgent
Branch: claude/enroll-page-themes
Updated: 2026-12-31 19:00 +0700
Last commit: 4879ffd6
Plan: FACE-GOOGLE
Waiting-for: face-google-enroll

## Goal
One spreadsheet ("MICE Face Enroll Backup", private, owner's Google account) with ONE bound Apps Script project
and ONE web app. **That project is the only one to edit** (Extensions -> Apps Script in that sheet).

## Requirements and decisions
- User, 2026-12-31: too many scripts and sheets; keep one, point everything at it, say on the board which one to edit;
  the script must open from the sheet; make the sign-up page nicer with a light/dark choice; connect it to MICE.
- Coordinator, 2026-12-31: copy and verify data first, move extras to trash (no permanent delete).
  The gacha prize and APOE stock scripts do other jobs and stay.

## Found 2026-12-31
- Keep: sheet "MICE Face Enroll Backup" + bound project "MICE FaceReg Enrollment" (its URL and BACKUP_SECRET
  stay, so the PC's backup setting does not change). Data: 2 test rows.
- Retire after the live test: project "MICE FaceReg Public Check-in" (INTAKE_PAUSED=true on purpose: never tested
  end to end) and its sheet "MICE FaceReg Check-in Queue" (header only, 0 rows); "Untitled project" (check first).

## Next
1. Wait for #758 to merge (other thread), merge main here.
2. Put the four files in the bound project, set SHEET_ID, FOLDER_ID, SYNC_SECRET, keep intake paused.
3. On the PC write .local/faces_enroll_cloud.json, test end to end with synthetic data, then unpause.
4. Trash the retired project and sheet.
