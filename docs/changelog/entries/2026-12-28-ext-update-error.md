---
date: 2026-12-28
kind: fixed
prs: -
area: hub
title: Show real error message when updating an app fails
---
Problem: Updating an app without an `afterUpdate` rule (such as Photobooth or Photobooth APOE) returned `{"ok": false}` without an `error` field on failure, causing the Hub UI to show `the hub said no (200)`.
Method: Return a plain-language `error` (via `AppUpdate.why` for `git pull` or the last output line for custom update commands) plus raw `detail` in `Extensions.update()`.
Fixed before: no
By: 2026-12-28 21:08 gemini - Show real error message when updating an app fails
