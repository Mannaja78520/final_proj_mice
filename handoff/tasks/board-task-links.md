# Show which board task waits on which, what it is part of, and who looks after it

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 19:50-20:10
Left: board links, Prasan lines, tests, two PRs
ETA-why: just started
Tier: normal
Kind: project
Conversation: 9f38dfc8-9e31-4dda-802d-97efafe7ffff
Lease-until: 2027-01-01 19:52 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 20:54 +0700
Branch: claude/board-task-links
Last commit: c83991df
Plan: -

## Goal
User 2027-01-01: "งานไหนรองานไหนงานไหนถูกแบ่งเป็นกี่พาท แล้วอยู่ภายใต้งานไหนส่งให้ใครดูแล ... เอามาเชื่อมให้เห็น" and, on the plan, "ทำตามนั้นเลยๆ" (draw lines between board tasks; every AI records the links from now on).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
tools/handoff_live.py `board_json()` adds part_of, after, owner; tools/handoff.py adds `link` and `new --part-of/--after`; check_handoff_live covers both; one rule line in task_work.md. Also docs/CHANGELOG.md, the change-log entry, handoff/TEMPLATE.md, and tools/shared_rules/checked.txt (friend rules re-read with `share_rules.py confirm` because docs/ai_rules changed; the friend text needs no change). Checked by qc plan_first, share_rules, changelog, handoff_live. Then Prasan draws the lines (repo prasan, branch claude/board-links). Old tasks: only links their files already state.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7de574c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | cf49a492 |
| `docs/ai_rules/packs/task_work.md` | - | modified | not run | cf49a492 |
| `docs/changelog/entries/2027-01-01-board-task-links.md` | - | added | not run | 41fe7327 |
| `handoff/TEMPLATE.md` | - | modified | not run | cf49a492 |
| `qc/checks/check_handoff_live.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |
| `tools/shared_rules/checked.txt` | - | modified | not run | 41fe7327 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Status check
- 2027-01-01 20:50 +0700 (claude): status query failed: Command '['claude', '--resume', '9f38dfc8-9e31-4dda-802d-97efafe7ffff', '-p', '--model', 'haiku', 'Status check on board-task-links: what step are you on, any blocker, and is your last commit pushed? Reply in 2 short li
- 2027-01-01 19:34 +0700 (claude): 1. ตอนนี้: ฝั่ง Prasan เสร็จและเปิด PR 54 แล้ว (ตั้ง auto-merge แล้ว, เทสผ่าน 136 ข้อ) ส่วน MICE ยังไม่ commit และ QC รอบสุดท้าย (`run_qc.py --changed`) ถูกหยุดกลางคัน จึงยังไม่รู้ผล / 2. ติดขัด: ไม่มี ทำต่อได้คือรัน QC ของ MICE ใหม่ในโฟลเด

## Plan review
- Round 1, codex: CHANGES
  - `link --after` replaces existing prerequisites, and `split` replaces the parent’s prerequisites with its children. Preserve existing dependencies and test adding a link to a task that already waits on another. [tools/handoff.py](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:114)
  - `link --part-of` deletes matching lines throughout the task file, while the board reads the first match from any section. Use one canonical relationship line under `## Goal` and preserve history and acceptance text. [tools/handoff.py](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:124) · [tools/handoff_live.py](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff_live.py:854)
  - `link` rewrites a local copy and advances `Updated` without checking the live lease. A stale ownerless copy can then hide another agent’s live lease. Check the lease and task branch before writing. [tools/handoff.py](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:133) · [tools/handoff_live.py](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff_live.py:485)
  - Prasan skips finished children and suppresses the parent’s dependency edges to them. An open parent can lose every child from the graph just before integration. Keep those children visible and test that their count stays correct. [web/flow.js](/E:/final_proj/prasan/web/flow.js:108)
- Answer (claude): 1 fixed, `link` and `split` add to After (test in check_handoff_live). 2 fixed, only the Goal section is read and edited (test). 3 fixed by not advancing Updated in `link`; it shows on the board with that copy's next renew or merge. 4 fixed in Prasan web/flow.js on a new branch: a finished part of an open task stays on the map.
- Round 2, codex: CHANGES
  - `link --after` can create a dependency cycle. AI Watch then skips both queued tasks, and `link` can only add prerequisites. Reject cycles and test that a rejected link leaves the file unchanged. [Writer](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:119) · [Scheduler](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/limitwatch/lease_dispatch.py:946)
  - An idle task’s new link can stay invisible after a branch commit. `link` preserves `Updated`, and the board picks the first copy on a tie, with `origin/main` first. Test that a committed link appears before the task is claimed. [Writer](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:139) · [Copy order](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff_live.py:378)
  - The Prasan fix covers finished children while their task rows still exist. Archiving a child removes its row and parent metadata, so the open parent’s part count drops. Preserve that relationship through archival and test the count. [Archive](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff_tidy.py:111) · [Part count](/E:/final_proj/prasan/web/flow.js:155)
  - `link` validates the referenced names but accepts a target path that can resolve outside `handoff/tasks`. Require a task basename and verify the resolved path stays inside the task directory before writing. [Target resolution](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:90) · [Write](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:139)
  - Reparenting a child created by `split` leaves two parent declarations in `## Goal`. The planner puts `Done when` on the same line, and `link` only removes standalone declarations. Test reparenting a real split fixture while preserving its acceptance text. [Split format](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/limitwatch/planner.py:119) · [Replacement](/E:/final_proj/MICE/mice_system/.staging/board-task-links/tools/handoff.py:129)
- Answer to round 2 (claude): circle refused before writing (test). Tied copies: board --json reads the links of all of them (test). Link target must be a task basename. A split part can change parent and keeps its "Done when" (test). Not changed: a part archived by tidy leaves the map as a "finished" box through the parent's After line; only the parent's part count drops, accepted as a display limit.
Plan decision: claude - go on. Every point of both rounds is fixed and tested, except the part count after a part is archived (display only).
