# A failed fix really moves to a stronger AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:rules
ETA: 2026-12-27 15:30-17:30
Tier: hard
Kind: rules
Conversation: d3d82823
Lease-until: 2026-12-27 14:07 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 13:22 +0700
Branch: claude/escalate-guard-1227
Last commit: -
Plan: -

## Goal
The rule "a method fails: raise effort or model" exists since 2026-12-21, but a chat could skip it and nobody noticed
(the grey bars in the camera picture and the voice were each patched several times at the same strength).
Record every failed try in the task, raise the tier by itself, and refuse the merge when two tries failed and no
stronger AI was brought in.

## Requirements and decisions
- 2026-12-27, user in the project chat: the rule already exists, why was it not applied. Coordinator note the same
  day: record failed tries per task and force the higher effort or stronger model at the next dispatch.
- Measured 2026-12-27, so not built on: counting "still broken" in chats (49 hits in 532 messages, almost all quotes)
  and finding repeat fixes from git history (3 hits in 360 commits, all false). Changelog area + kind alone is no use
  either: 66 of 91 fixed entries have another fix in the same area within 2 days.
- State lives in the task file, so it travels to other PCs and other AIs. No new store, no new hook.
- Limits, said openly: no script hears a person say "still broken" in a chat, and none can change the model of a chat
  that is already running. The AI must write the line; the merge check asks for it.

## Doing now
1. `tools/escalate.py` (new): the `## Tried` section of a task file. `- Tried <time> <ai>: <way> - failed: <why>` and
   `- Stronger <time> <ai>: <who and how>`. `fail()` adds a Tried line and raises Tier: first failure one step, from the
   second at least hard, never lower, top is architect. `stronger()` adds the other line. `open_tries()` counts Tried
   lines since the last Stronger line. `keep_tier()` gives the higher of two tiers when the task has Tried lines.
   `branch_gap()` reads the task files over the branch history (as tools/plan_gate.py does, so a task file deleted in the
   merging PR still counts, and a removed line still counts), only lines this branch added.
2. `tools/handoff.py`: `fail <task> --agent --way --why`, `stronger <task> --agent --how`; `yield --failed-way` does the
   same raise and, because the task goes back to the queue with that tier, writes the Stronger line only when the tier
   really is higher than before or another AI must take it; `release --done` refuses while two tries are open.
3. `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/completion.py`: where a job writes its own tier back into the
   task, `keep_tier()` so an old job cannot lower a raised tier, and the next round of a running job uses the raised one.
4. `tools/stuck.py`: a check that failed twice after code changes adds one Tried line to the task of this branch (once per
   run, never in CI, not for paperwork checks such as changelog, systems, plan). The advice names the commands.
5. `tools/ai_advisor.py`: a real answer from a hard-tier advisor writes the Stronger line in the task of `--cwd`'s branch
   when it has open tries. `--raw` (plan and split) does not count.
6. `tools/changelog.py`: an entry of kind fixed from 2026-12-28 needs `Fixed before: no` or
   `Fixed before: #<PR>, #<PR> - <what still went wrong>`. `new --kind fixed` prints the last fixes in that area so the
   writer sees them. Each PR named counts as one failed try of this branch in `branch_gap()`.
7. `qc/checks/check_escalate.py` (new): throwaway repositories for each case, then this branch itself. Two open tries
   fail quick-qc and full-qc, so it binds every AI. `qc/checks/check_changelog.py`, `qc/checks/check_stuck.py`: new cases.
8. `docs/ai_rules/start_here.md`: one clause in Completion and recovery naming the commands; `docs/systems.json`: owners.
Checked by: the new check, `--changed` QC, and a trial on a real branch (two failures, red; stronger, green).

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
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
