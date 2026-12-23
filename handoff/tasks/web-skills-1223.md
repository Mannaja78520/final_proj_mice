# Web QC needs the full skill set and browser proof; skills in the repo

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: rules
Conversation:
Lease-until: 2026-12-23 14:06 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 13:21 +0700
Branch: claude/web-skills-1223
Last commit: -
Plan: -

## Goal
Items 6 and 7 of the 2026-12-23 teamwork audit: web QC needs the full skill set and browser proof, and every skill the rules name is in the repo.

## Requirements and decisions
- 2026-12-23, user (project thread): fix all ten audit items, shared rules and config included.
- `none - <reason>` stays, for changes nobody can see.
- `impeccable` is copied without its scripts: they fetch a separate program, and its SKILL.md has steps for that case.

## Doing now
PR and QC.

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
- config/skills_packs.json `must_run`, `paths`, `code_words` drive tools/skill_pick.py, systems.py which and check_web_skills.

## Done
- Code, checks and rule text.

## Next
1. Follow the PR to merge.

## Blocked
- nothing
