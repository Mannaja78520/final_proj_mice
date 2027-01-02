---
date: 2027-01-02
kind: fixed
prs: -
area: hub
title: Show failure instead of empty state when problem reports fail to load
---
Problem: Home page loadComplaints() ignored non-OK HTTP responses from GET /api/reports and displayed "No reports yet." instead of an error.
Method: Check response.ok and JSON ok===false in main_python/web/home/parts/complaints.js, rebuild hub.html, and add QC check check_reports_refused (drafted by local model Muse, verified and finished by Gemini).
Fixed before: no
By: 2027-01-02 17:22 gemini - Show failure instead of empty state when problem reports fail to load
