# Make project skills available in cloud checkouts

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:portable-skills
Conversation: 01a26d11
Lease-until: 2026-12-13 10:17 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 09:32 +0700
Branch: codex/portable-skills-1213
Last commit: -
Plan: -

## Goal
Make every referenced skill accessible in a cloud GitHub checkout, with a loading guide and valid redistribution terms.

## Doing now
Inventory profile skills, verify source licenses, then make safe skills available and document loading; retain restrictions for unverified sources.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 3e84ba14

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/portable-skills-1213.md` | Track inventory and progress | modified | changed QC pending | uncommitted |



## Facts found
- config/skills_packs.json profiles name 20 skills: 9 exist in .agents/skills and 11 do not.
- Verified GitHub licenses: emilkowalski/skills MIT, vercel-labs/agent-browser Apache-2.0, pbakaus/impeccable Apache-2.0, google-deepmind/robotics-antigravity-plugin Apache-2.0, mvanhorn/last30days-skill MIT. Local files lack per-folder licenses; verify provenance before copying.

## Done
- Branch created and task claimed; changed QC passed 72/0 before claim.

## Next
1. Verify upstream source/version and licenses, then stage redistributable content and portable loading guidance.

## Blocked
- No confirmed sources yet for some local skill variants; do not redistribute them without license evidence.
