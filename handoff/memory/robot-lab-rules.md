---
name: robot-lab-rules
description: Hardware and lab rules for robot work
metadata:
  type: project
---

Default robot lab session ends 21:00 Thai time; explicit task authorization may extend it. If hardware is unavailable, collect required real tests in handoff/tasks/lab-day.md and continue independent work. Almost nothing is tested on real hardware: say tested against fakes plainly. Explicit user task authorization to change an intended rig/CAD file is sufficient. Preserve recoverability where needed; no duplicate backup for every version.

**Why:** the lab is not always available; a blocked thread wastes the day.
**How to apply:** build against fakes, list the real test in the lab file.
