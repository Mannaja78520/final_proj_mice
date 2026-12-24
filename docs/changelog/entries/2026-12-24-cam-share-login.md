---
date: 2026-12-24
kind: fixed
prs: -
area: camera
title: Cameras: Share and Live view say to log in where you tick, the virtual camera is no longer listed as a camera, and a hub crash is guarded
---
Problem: not logged in, a tick just cleared itself; the hub listed its own virtual camera as a source; the hub process died once (access violation in _ctypes) after sharing started.
Method: a log-in notice at the tick; the own output is hidden and refused; COM pointers are released before CoUninitialize (cause of the crash not proven).
By: 2026-12-24 14:33 claude - Cameras: Share and Live view say to log in where you tick, the virtual camera is no longer listed as a camera, and a hub crash is guarded
