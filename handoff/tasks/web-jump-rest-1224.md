# Last two page jumps: Hub first-visit banner and Voice on a phone

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude_agy
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612241308
Lease-until: 2026-12-24 20:53 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 20:08 +0700
Branch: claude/web-jump-rest-1224
Last commit: -
Plan: -

## Goal
Nothing on a MICE page may jump while it loads. Two known jumps are left after PR 674:
1. Hub home: the first-visit password banner arrives with `/api/login` and makes the login card grow (page jump score 0.06 to 0.07).
2. Voice page at phone width (390 px): the apps-menu row arrives late (score 0.084).

Done means: each page measures 0.02 or less at 390 px and 1440 px on a slow connection with the cache off, measured before and after in the same way, or the task records with numbers why one of them should stay. Keep the wording, the ids and the behaviour. Do not hide, fade or delay content to mask a jump.

## Requirements and decisions
- 2026-12-24, user: finish all leftover work and test everything (project thread).
- 2026-12-24, scope: only these two jumps. No robot, no lab, no real board. Start test servers on a free port with test data, never the user's running hub (8642) or Voice (8767).
- Web rules apply: `docs/ai_rules/packs/ui_design.md`, the changelog lines `Web skills:` and `Web proof:`, and the look gate `tools/web_look.py`.

## Doing now
Not started. Measure first, then name the cause, then write the files here.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `docs/experiments/experiment-records.md` (search "apps menu row arrives late"): the earlier numbers and how they were measured.
- `handoff/tasks/web-audit-jump-1218.md`: how the other pages were fixed (PR 571, PR 674).

## Done
- Nothing yet.

## Next
1. Measure both pages at 390 px and 1440 px the same way as the record above, then fix the cause in `parts/` and run `python tools/build_web.py`.

## Blocked
- nothing
