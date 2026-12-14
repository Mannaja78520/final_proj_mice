# Check cloud Git and board before working

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 11:43 +0700
Branch: codex/cloud-freshness-rule-1214
Last commit: -
Plan: -

## Goal
Check cloud Git, board and task leases before work and again before handoff, preserving uncommitted work.

## Requirements and decisions
- 2026-12-14 user chat: update the shared rule so every agent checks cloud changes first. Do not overwrite local changes or bypass leases; report an unavailable remote.

## Doing now
Update the existing pull-first rule in docs/ai_rules/safety_and_repos.md and rebuild generated rule files.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/cloud-freshness-rule-1214.md | Record task | doing | not run | uncommitted |
| docs/ai_rules/safety_and_repos.md | Clarify cloud freshness | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- docs/ai_rules/safety_and_repos.md:5 already requires pull or branch from fetched origin/main; the gap is verification on resume, before push, and preservation of dirty work.

## Done
- Isolated worktree created from fetched origin/main.

## Next
1. Update source rules, build generated files, run changed QC and open a PR.

## Blocked
- nothing.
