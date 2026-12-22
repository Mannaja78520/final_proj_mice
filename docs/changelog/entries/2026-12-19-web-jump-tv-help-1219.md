---
date: 2026-12-19
kind: fixed
prs: -
area: web
title: Remote page and Help no longer jump while loading
---
Problem: the Remote (TV) page and the Help page moved content down while loading (login strip, Hub link and language corner, app sections of Help arrive late).
Method: the login strip keeps its height; on a phone two empty boxes hold the Hub link and language corner until they arrive; Help keeps its text unpainted until the app sections are in.
Numbers: layout shift, cold load, local hub on the laptop: TV desktop 0.19 to 0.01, TV phone 0.30 to 0.01, Help desktop 0.12 to 0, Help phone 0.10 to 0. Studio 0.17-0.6 and hub 0.07-0.16 still above 0.1 (see docs/experiments/experiment-records.md).
Web skills: agent-browser, fix-layout-shift, break-ui
By: 2026-12-19 11:04 claude - Remote page and Help no longer jump while loading
