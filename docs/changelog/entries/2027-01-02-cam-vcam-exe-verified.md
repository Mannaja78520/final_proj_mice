---
date: 2027-01-02
kind: improved
prs: -
area: camera
title: Record real frozen MiceHub.exe virtual camera verification
---
Problem: Archived cam-vcam-exe still listed the PC rebuild and real FHD Camera virtual-camera check as left over, and the old branch kept re-opening the closed task.
Method: Synced claude/cam-vcam-exe with main, rebuilt standalone MiceHub.exe from origin/main in the worktree, verified pc:FHD Camera -> Unity Video Capture end-to-end, removed the stale task file, and updated docs/archive/tasks_done.md.
Numbers: 65/65 check_virtual_cam passed; standalone MiceHub.exe (94,091,509 B) sent 20 frames to Unity Video Capture with 11/15 live non-black 1280x720 frames captured via ffmpeg dshow (mean 124.30, std 112.84).
By: 2027-01-02 13:19 gemini - Verified rebuilt standalone MiceHub.exe with real FHD Camera and updated closed-task archive
