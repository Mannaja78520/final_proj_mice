# Lab day: one ordered checklist of every pending board test

Owner:
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: <doing | done (done counts only when the Last commit is on origin)>
Updated: 2026-12-02 21:58 +0700
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

Owner: (unclaimed: run python tools/handoff.py check lab-day-merge-1202 --agent codex, then claim with your codex thread id)

## Goal
Simple tier chore. Budget: small context, grep not whole-file reads, no QC beyond python qc/run_qc.py --quiet check_handoff_first check_changelog. Merge EVERY pending board / hardware / lab test from the camera and lab threads into ONE file handoff/tasks/lab-day.md (it exists on main, unowned): one ORDERED checklist, hardware tasks first, each row = test name, what to connect/do, the command, the EXPECTED value and the PASS line, where the result is recorded, and which task file / plan id it came from. Sources: python tools/plan.py show (tasks marked [hw] or blocked on boards), handoff/tasks/*.md (grep -il 'hardware\|board\|bench\|BRIO\|UVC\|XU\|liveness\|lab'), docs/PLAN.html STATE block (grep, never read whole), the camera thread's files if present (E:/final_proj/mice/wt_camcaps handoff/tasks, read only). Do not invent expected values: copy them from the source and cite file:line; mark 'no expected value written yet' where none exists. Do not touch another task's file. Draft PR when done.

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
