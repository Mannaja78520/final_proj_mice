---
date: 2026-12-22
kind: new
prs: -
area: faces
title: Add QR face enrollment page with PDPA consent, alias check, and Sheet backup
---
Problem: Guests at events needed a no-Google-login way to self-enroll their face with PDPA consent and real-time alias duplicate check before using Photobooth or games.
Method: Added `apps/faces/enroll.py` (`EnrollConfig`, `SheetBackup`, `FaceEnroller`), mobile-first 4-language `apps/faces/enroll.html`, Apps Script backup template `apps/faces/enroll_backup_script.gs`, and dual-mode endpoints on both `:8769` (`/enroll`, `/enroll/check`) and MICE Hub (`/api/faces/present`, `/api/faces/enroll`, `/api/faces/enroll/check`), plus 4-language Help and `qc/checks/check_face_enroll.py`.
Web skills: webapp-design
By: 2026-12-22 02:18 gemini - Add QR face enrollment page with PDPA consent, alias check, and Sheet backup
