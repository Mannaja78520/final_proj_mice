---
date: 2026-12-03
kind: improved
prs: -
area: install
title: MICE is always written in capitals
---
Problem: MICE is an acronym (Meetings, Incentives, Conferences, Exhibitions) but docs, installer messages, shortcuts and a few screens still wrote "Mice" or "mice".
Method: every readable mention now says MICE. The install folder is C:\MICE with MICE_system inside; the installer renames an older C:\Mice\mice_system in two steps (Windows ignores letter case, so nothing breaks). Shortcuts are "MICE ...". Code names (MiceHub.exe, mice.css, Mice.* scripts, mice.local, mice:: in firmware) stay, renaming them would break builds and updates.
