# Admin duplicate-face report, Sheet alert, and FaceReg multi-embedding

Owner: codex
Queue-reason: explicit queue
Priority: urgent
Conversation: auto-20261228140325
Lease-until: 2026-12-28 14:48 +0700
Status: doing
Waiting-for:
Updated: 2026-12-28 14:03 +0700
Branch: claude/face-duplicate-report-multi-embed
Last commit: -
Plan: -
Kind: project
Tier: hard
Queue: auto

## Goal
Detect very similar faces during enrollment without exposing other guests' photos on the public page, alert Admin/Staff on a dedicated FaceReg Report / Duplicate Review page plus Google Sheet alert log, and support multi-embedding per participant in Face_Regonize for higher recognition accuracy.

## Requirements and decisions
- User chat, 2026-12-28 12:22 & 14:01: NEVER show another guest's face photo or allow self-service account merge on the public enrollment page (PDPA/biometric privacy & account-takeover prevention).
- User chat, 2026-12-28 12:22: When FaceReg detects a very similar existing face on enrollment, alert Admin in a Report / Duplicate Review page in FaceReg (after admin login, showing both faces side-by-side so Admin/Staff can merge or keep separate) AND send an alert row to the private Google Sheet.
- User chat, 2026-12-28 12:22: Support multi-embedding per participant in Face_Regonize (store multiple reference face photos/embeddings per person and match against all of them when Admin merges a duplicate or adds photos; separate people remain separate entries).
- User chat, 2026-12-28 14:01: Assign to Codex via managed AI Watch queue (no security-question field on guest form; staff verify the guest in person).

## Plan & file ownership
1. Inspect existing `ChocolateOwO/Face_Regonize` branch `feature/duplicate-face-review` and `main` (`backend/app/models/models.py`, `backend/app/api/people.py`, recognition index, frontend admin pages).
2. Add multi-embedding storage and index matching per person (migration-safe for existing single-embedding rows).
3. Add duplicate-face detection on enrollment -> Admin Report / Duplicate Review queue (merge into multi-embedding with choice of alias, or dismiss/keep separate) + webhook/callback or MICE watcher hook to log duplicate/important alerts into a private Google Sheet tab (`FaceEnrollAlerts`).
4. Add isolated regression tests (no live data touched) and verify in real browser (admin login -> Report page -> side-by-side compare -> merge/separate).

## File status
Baseline: main
(No edits yet — worker will create task branch/worktree from fetched origin/main.)

## Next
- Claim this task, inspect `ChocolateOwO/Face_Regonize` (`main` and `feature/duplicate-face-review`), create task branch/worktree from fetched `origin/main`, implement multi-embedding + Admin Report/Duplicate Review + Google Sheet alert log, run isolated tests and browser verification, open PR with `auto-merge`.

## Acceptance
- Public enrollment page never exposes another person's photo or alias on duplicate face.
- Very similar face enrollment creates an Admin Report / Duplicate Review item in FaceReg (with both photos visible only after admin login) and logs an alert in the private Google Sheet.
- Admin can merge two entries into one participant with multiple embeddings (and choose which alias to keep) or mark them as distinct people; recognition matches against all stored embeddings for that participant.
