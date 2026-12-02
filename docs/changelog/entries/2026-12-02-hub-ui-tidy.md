---
date: 2026-12-02
kind: improved
prs: -
area: hub
title: Unify online app (APOE) layout with All-Jao Games, gate AI work behind Technician details, and make Apps on this PC collapsible
---
Problem: Online apps (APOE) used a full-screen fixed frame that felt different from All-Jao Games, AI work cluttered the Tools grid for non-technicians, and Apps on this PC stayed expanded on the Tools tab.
Method: Unified main_python/web/webapp/index.html to use the same card + Open in a new tab button + embedded box as All-Jao Games, marked ai-status as tech-only (hidden until Show technical details), and wrapped Apps on this PC in a native closed <details> disclosure.
