---
date: 2026-12-24
kind: fixed
prs: -
area: camera
title: Cameras: Share and Live view say to log in where you tick, the virtual camera is no longer listed as a camera, and a hub crash is guarded
---
Problem: not logged in, a tick just cleared itself; the hub listed its own virtual camera as a source; the hub process died once (access violation in _ctypes) after sharing started.
Method: a log-in notice at the tick; the own output is hidden and refused; COM pointers are released before CoUninitialize (cause of the crash not proven).
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: console errors 0 (the one 401 line in the picture is the refusal under test); demo hub with a fake camera, 360/768/1440 px: no sideways scroll, Log in focuses the name field, notice gone after login; Thai text wraps; the notice appears only on the click that caused it. web_look reviewed by gemini: GOOD.
Late plan: two small fixes from a user report grew to seven web files through translations and Help; the plan was written after the first commit.
By: 2026-12-24 14:33 claude - Cameras: Share and Live view say to log in where you tick, the virtual camera is no longer listed as a camera, and a hub crash is guarded
