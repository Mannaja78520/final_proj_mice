---
name: robot-lab-rules
description: Hardware and lab rules for robot work
metadata:
  type: project
---

Default robot lab session ends 21:00 Thai time; explicit task authorization may extend it. If hardware is unavailable, collect required real tests in handoff/tasks/lab-day.md and continue independent work. Almost nothing is tested on real hardware: say tested against fakes plainly. Explicit user task authorization to change an intended rig/CAD file is sufficient. Preserve recoverability where needed; no duplicate backup for every version.

Log in to boards and the hub yourself with `python tools/board_login.py login <ip>|hub`. If it says a person is needed, give the user the one printed line. Lab tests: `tools/lab_menu.py`, `tools/lab_tests/`, `tools/rs485_test.py`. On a real robot: camera on, start slow, STOP then HOME at the end.

**Why:** the lab is not always available; a blocked thread wastes the day.
**How to apply:** build against fakes, list the real test in the lab file.
