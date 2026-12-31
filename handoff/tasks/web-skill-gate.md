# Web skill check fails when the skills were not opened

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 00:32 +0700
Branch: claude/web-skill-gate-0101
Last commit: -
Plan: -

## Goal
<the user's ask, in their words if possible>

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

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

## Requirements and decisions
- 2027-01-01, user, project chat: web skills must really be opened for web work, not only named. Coordinator: fix the check so skipping fails.
- Root cause (proven): `skill_use.opened` credited a branch with the skills of any chat that mentioned its name; made-up names returned skills.
- Limit: GitHub has no chat logs, so CI still checks only the written lines. A hook that blocks the edit itself needs the user's yes (settings change).

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| tools/skill_use.py | a chat counts only if it worked on the branch | done | check_skill_use | this PR |
| tools/skill_pick.py, config/skills_packs.json | new look also needs frontend-design | done | check_skill_packs | this PR |
| qc/checks/check_web_skills.py, check_skill_use.py | new-look rule and tests | done | 59/0 targeted | this PR |
