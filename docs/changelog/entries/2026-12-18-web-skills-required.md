---
date: 2026-12-18
kind: improved
prs: -
area: tools
title: Web pages are always made and checked with the web skills
---
Problem: the rule to use web skills was only text; in past logs agent-browser, break-ui and fix-layout-shift were called 0 times.
Method: the UI rule pack names the skills per step, and check_web_skills fails a screen change whose change-log entry has no Web skills line.
By: 2026-12-18 01:37 claude - Web pages are always made and checked with the web skills
