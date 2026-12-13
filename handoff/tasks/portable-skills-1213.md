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
Vendor the verified MIT Emil skills with license and loading README; inventory remaining sources and do not copy unverified content.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 3e84ba14

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/portable-skills-1213.md` | Track inventory and progress | modified | changed QC passed 72/0 | this checkpoint |
| `.agents/skills/animate/RECIPES.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/animate/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/animate-expo/RECIPES.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/animate-expo/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/animation-performance/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/animation-vocabulary/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/apple-design/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/ask-emil/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/ask-sonner/API.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/ask-sonner/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/break-ui/CATALOG.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/break-ui/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/choreograph/RECIPES.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/choreograph/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/emil-design-eng/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/find-animation-opportunities/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/fix-layout-shift/CATALOG.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/fix-layout-shift/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/gestures/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/improve-animations/AUDIT.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/improve-animations/PLAN-TEMPLATE.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/improve-animations/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/interrupt-ui/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/learn-taste/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/mobile-native/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/pick-ui-library/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/prototype/PICKER.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/prototype/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/remove-animations/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/review-animations/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/review-animations/STANDARDS.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/write-swift/SKILL.md` | Vendor MIT-licensed skill | pending | not run | uncommitted |
| `.agents/skills/EMIL-LICENSE` | Preserve upstream MIT license | pending | not run | uncommitted |
| `.agents/skills/README.md` | Portable skill loading and provenance | pending | not run | uncommitted |



## Facts found
- config/skills_packs.json profiles name 20 skills: 9 exist in .agents/skills and 11 do not.
- Verified GitHub licenses: emilkowalski/skills MIT, vercel-labs/agent-browser Apache-2.0, pbakaus/impeccable Apache-2.0, google-deepmind/robotics-antigravity-plugin Apache-2.0, mvanhorn/last30days-skill MIT. Local files lack per-folder licenses; verify provenance before copying.

## Done
- Branch created and task claimed; changed QC passed 72/0 before claim.

## Next
1. Verify upstream source/version and licenses, then stage redistributable content and portable loading guidance.

## Blocked
- No confirmed sources yet for some local skill variants; do not redistribute them without license evidence.
