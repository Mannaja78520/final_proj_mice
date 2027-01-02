---
date: 2027-01-02
kind: fixed
prs: -
area: hub
title: Show failure instead of empty state when problem reports fail to load
---
Problem: Home page loadComplaints() ignored non-OK HTTP responses from GET /api/reports and displayed "No reports yet." instead of an error.
Method: Check response.ok and JSON ok===false in main_python/web/home/parts/complaints.js, rebuild hub.html, and add QC check check_reports_refused (drafted by local model Muse, verified and finished by Gemini).
Web skills: none - 3-line fetch error-handling fix in loadComplaints() with no layout, CSS, or DOM structure changes; browser proof via check_reports_refused (8/8 passed) and web_look (docs/changelog/looks/muse-reports-refused.json).
Fixed before: no
By: 2027-01-02 17:22 gemini - Show failure instead of empty state when problem reports fail to load
