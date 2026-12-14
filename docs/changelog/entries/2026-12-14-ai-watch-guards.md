---
date: 2026-12-14
kind: fixed
prs: -
area: tools
title: ai_watch: fix rc=None/worked limit detection and loop guards
---
Problem: detached send jobs (rc=None) and worked+limit logs skipped failover/same_error guards, task.md chatter reset strikes, CPU-only loops hid stalls, and merge conflicts still dispatched stale After: tasks.
Method: added code_signature (excluding task.md), stopped CPU-only progress_at resets, always scanned trailing log for limits, shortened wake_in for inbox, and skipped After: dispatch on merge conflict.
By: 2026-12-14 14:03 gemini - ai_watch: fix rc=None/worked limit detection and loop guards
