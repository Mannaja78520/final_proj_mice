---
date: 2026-12-31
kind: fixed
prs: -
area: web
title: Friendly empty and signed-out states without console errors
---
Problem: Signed-out or unstarted pages showed blank tabs (Voice), bare login text/links (Command room, Technician page, AI work), raw 401/503 console errors, and unstyled header links.
Method: Check `/api/whoami` before gated API calls (Voice, Command room, Technician page, AI work), gate Voice face/camera polling on `helperReady`, gate Faces watcher-backed fetches on `/api/faces/state` ok, add `.empty-state.mg-gate` cards and All-Jao retry card with 4-language packs, and style `.topbar a.btn` locally on Room and AI work.
Numbers: Logged-out console errors reduced from 3 (Voice 503), 1 (Room 401), 1 (AI work 401), 6 (Faces 503) to 0 across all 6 pages at 390 px and 1280 px.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/voice/, /app/room/, /app/room/tech.html, /app/ai-status/, /app/all-jao/, /app/faces/, 390 and 1280 px, console errors 0, checked logged-out cards, empty states, overflow, and web_look demo hub shots.
Fixed before: no
By: 2026-12-31 18:50 gemini - Friendly empty and signed-out states without console errors
