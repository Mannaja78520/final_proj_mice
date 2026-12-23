---
date: 2026-12-23
kind: fixed
prs: -
area: hub
title: Fix Forgot password shown while logged in, TV phone button wrap, and /mod theme 404
---
Problem: Visual comparison (old 8865359 vs new claude/web-visual-1223, ja + indigo/carnival) found three regressions: (1) Forgot password button stayed visible above Logged in super_admin on /app/camera/, /app/voice/, /app/tv/, /app/gacha/; (2) on 390px phone the TV Home button wrapped only the final character in ja; (3) /mod emitted 404 /api/dev/themes/settings on every load.
Method: Move [data-mice-forgot] inside the login form element and hide it under .mlogin.mlfold; span an odd last .btn-row button full width below 480px in apps/tv/index.html; exclude /api/themes/ from the /mod SHIM device proxy rewrite in main_python/main.py.
Numbers: 440 shots compared (old vs new, ja + indigo/carnival, desk/phone, 0 fails, 0 overflowX, 0 stuck dialogs). After fix: 0 console errors on /mod, /app/tv/, /app/camera/, /app/voice/, /app/gacha/; TV Home button 332x52 on 390px (was wrapping); CLS 0.0125 (390px) / 0.0136 (1280px).
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/tv/, /app/camera/, /app/voice/, /app/gacha/, /mod, 390 and 1280 px, console errors 0, clicked mode tabs, checked worst-case long Home label and CLS
By: 2026-12-23 22:42 gemini - Fix Forgot password shown while logged in, TV phone button wrap, and /mod theme 404
