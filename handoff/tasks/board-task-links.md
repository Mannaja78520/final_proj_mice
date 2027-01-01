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
Updated: 2027-01-01 19:50 +0700
Branch: claude/board-task-links
Last commit: 7de574c1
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
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/task_work.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-01-board-task-links.md` | - | added | not run | uncommitted |
| `handoff/TEMPLATE.md` | - | modified | not run | uncommitted |
| `qc/checks/check_handoff_live.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |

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
- 2027-01-01 19:34 +0700 (claude): 1. ตอนนี้: ฝั่ง Prasan เสร็จและเปิด PR 54 แล้ว (ตั้ง auto-merge แล้ว, เทสผ่าน 136 ข้อ) ส่วน MICE ยังไม่ commit และ QC รอบสุดท้าย (`run_qc.py --changed`) ถูกหยุดกลางคัน จึงยังไม่รู้ผล / 2. ติดขัด: ไม่มี ทำต่อได้คือรัน QC ของ MICE ใหม่ในโฟลเด
