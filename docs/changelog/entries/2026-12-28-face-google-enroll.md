---
date: 2026-12-28
kind: new
prs: -
area: faces
title: Primary four-language Google FaceReg enrollment with offline queue and local fallback
---
Problem: Local MICE QR face check-in required guests to join the venue Wi-Fi and could not accept registrations while the MICE PC was offline.
Method: Added a separate Google Apps Script public intake and private Sheet/Drive lease queue (`apps/faces/enroll_google_script.gs`, `apps/faces/enroll_jpeg_decoder.gs`), outbound loopback sync worker (`apps/faces/enroll_cloud.py` in both Hub and standalone watcher modes), deterministic `QR-G-<receipt>` participant ID and PDPA-verified FaceReg recovery (`apps/faces/enroll.py`), shared four-language (`th`/`en`/`zh`/`ja`) Google and local check-in UI (`apps/faces/enroll.html`), primary Google QR with collapsible `Local Wi-Fi fallback` (`main_python/hub_api_faces.py`, `apps/faces/index.html`, `apps/faces/lang/*.json`), four-language Help and deployment docs, and Node V8 fault-injection QC (`qc/checks/check_face_enroll.py`).
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/faces/enroll.html, /app/faces/ (tab 'Sign up a face' + Local Wi-Fi fallback), and /help.html#faces, 390 and 1280 px, console errors 0, clicked TH/EN/中文/日本語 tabs, submit validation, 40-char worst-case alias, tab #5, and Local Wi-Fi fallback; overflow false, CLS <= 0.056.
Web proof (2026-12-28 review repair): 390 and 1280 px, verified ready and unreadable photo states across all four languages and the localized Hub QR and host PC fallback directions. Twelve screenshots, zero console errors, no horizontal overflow. Chinese Help at 390 px retained baseline CLS 0.192.
Web proof (2026-12-28 retry): Edge 390 and 1280 px, reloaded an interrupted upload, checked its status, and replaced the photo against the original receipt with MICE offline. The retry message appeared in all four languages. Twelve captures of enrollment, Hub and Help showed zero console errors and no overflow. Chinese Help at 390 px retained baseline CLS 0.192.
Late plan: Codex added FACE-GOOGLE to docs/system_integral.html during planning, and AI Watch auto-saved both plan and draft files together in WIP commit bea93e6c when Codex hit its 5h quota limit.
By: 2026-12-28 01:33 codex - initial Google queue, sync worker, FaceReg participant recovery, and enroll UI draft
By: 2026-12-28 04:08 gemini - hardened queue auth and missing-blob recovery, wired Hub/standalone primary QR and local fallback, updated 4-language Help, added Node V8 fault-injection QC, and completed web look
By: 2026-12-28 04:56 codex - preserved queued registrations through interrupted connections and nickname collisions, added pause-and-drain rollback, retried staged photo cleanup, and verified four-language Help at 390 and 1280 px with no Help console errors or horizontal overflow. Three 390 px Chinese Help comparisons matched baseline CLS 0.192.
By: 2026-12-28 09:21 codex - enforced owner-only Drive access and structural JPEG validation, made staging recoverable with a durable receipt and preallocated file ID, and corrected the multilingual photo hints and Wi-Fi fallback directions.
By: 2026-12-28 10:03 codex - removed Drive calls from idle polling, made the guest receipt recoverable while MICE is offline, reconciled FaceReg consent after a missing upload, and decoded bounded JPEGs before staging.
By: 2026-12-28 10:35 gemini - recorded bounded JPEG decoder plan coverage, drained small unread POST bodies before early 403 replies in `apps/faces/service.py` to prevent Winsock TCP RST (`WinError 10053`), and removed accidental local coordination log edits from the PR diff.
By: 2026-12-28 12:35 gemini - removed solo/group party mode, added optional real name (`last_name` + Sheet), added sheet-driven Admin config (`FaceEnrollConfig`) for field visibility/requiredness, custom footer note, and safe PDF rules link, separated event/research consent from PDPA publication choice (consented/declined), and upgraded random aliases to cool unique EN/local-language names with Google-side duplicate checks (`FaceEnrollTaken`).
Web proof (2026-12-28 admin-config): Edge 390 and 1280 px, verified zero solo/group buttons, EN-default and Thai random alias generation, live duplicate alias warning, PDPA decline toggle, footer note + target=_blank PDF link, worst-case 40-char alias + 80-char real name across TH/EN/ZH/JA with overflow false and CLS 0.
By: 2026-12-31 19:02 claude - Numeric aliases stay text in the Sheet; a Wi-Fi signup FaceReg never created is dropped after an hour
