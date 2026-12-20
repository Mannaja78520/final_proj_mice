# Match 120 mm data and power covers to 65 mm

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation:
Lease-until: 2026-12-20 23:06 +0700
Status: doing
Waiting-for:
Updated: 2026-12-20 22:37 +0700
Branch: codex/gacha-120-data-power
Last commit: a09e2065
Plan: -

## Goal
Match the existing connector geometry of the 65 mm covers in both 120 mm covers, rebuild and verify their assembly fit.

## Requirements and decisions
- User 2026-12-20 (chat): authorized local hardware CAD edits, using the 65 mm native parts as references. Keep local CAD model files out of Git.

## Doing now
CAD delivery verified. Changed QC passed 80/80. Commit the record, open the documentation PR, and release the lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-20-gacha-120-cover-match65.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |

simulated/hardware. Do not attribute other owners' edits. No edits: say so.

## Facts found
- Measured native base diameters are 350 and 475 mm; base recess dimensions differ. Connector plane points differ by a 62.5 mm radial translation. Tested SetCoords in a copied native part; all three points moved to expected coordinates.

## Done
- Local CAD: built both 120 mm derivatives using the original 120 mm base with matching 65 mm connector profiles, transferred connector fillets, verified native and STL geometry, installed both canonical part and STL files, and saved/reopened the canonical assembly. Backed up old disk and live files. 102 components, no unresolved references, no changed transforms, no mate errors, 21 candidate interference pairs and zero intersections. Raw evidence stays in local hardware storage.

## Next
1. Push and open the documentation PR; the local CAD models are complete.

## Blocked
- Nothing for CAD delivery. Physical print/connector fit has not been tested.
