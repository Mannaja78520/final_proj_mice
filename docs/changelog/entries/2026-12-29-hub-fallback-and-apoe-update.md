---
date: 2026-12-29
kind: new
prs: -
area: hub
title: Customizable 404/unavailable screen in Hub Settings and Photobooth-APOE auto-rebuild on update
---
Problem: Updating Photobooth APOE from Hub did not stop, rebuild, or restart it; 404 and unavailable app pages showed raw technical errors instead of a customizable staff notice.
Method: Added `stop` and `afterUpdate` steps for `photobooth-apoe` in `config/partners.json`; added `main_python/hub_fallback.py`, `config/hub_fallback.default.json`, `/api/fallback`, `/fallback`, HTML 404/502 fallback rendering, and a Hub Settings editor card with live preview and scrolling ticker support.
By: 2026-12-29 12:25 gemini - Customizable 404/unavailable screen in Hub Settings and Photobooth-APOE auto-rebuild on update

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift, animate, review-animations
Web proof: /fallback, /#settings, 390 and 1280 px, console errors 0, opened Unavailable / 404 screen card, edited message, border, text outline, scroll text, saved, verified 404 HTML render and reset
