---
name: browser-floor-chrome93
description: Test everything from Chrome 93 up (user 2026-12-02)
metadata:
  type: feedback
---

User 2026-12-02: check everything from Chrome 93 up, not Chrome 75. config/web_apps.json min_chrome=93 tells older screens to update Chrome / Android System WebView. Legacy lowering for Chrome 75 (hub_legacy.py, check_old_browser) still exists; changing it is a separate task.
