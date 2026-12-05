# Accept current and installed APOE pairing cookies

Owner: codex:apoe-cookie-1206
Conversation: MICE laptop parallel work chat (Photobooth compatibility worker)
Lease-until: 2026-12-06 05:03 +0700
Status: doing
Updated: 2026-12-06 04:18 +0700
Branch: codex/apoe-cookie-1206
Last commit: this checkpoint
Plan: APOE-cookie-1206

## Goal
Keep the Hub able to open both supported Photobooth APOE backend versions without repeatedly pairing.
The new APOE checkout has a different cookie name. This task changes only MICE-side integration.

## Doing now
Add the configured current and legacy APOE cookie names, make one minimal lookup per candidate,
and strengthen the existing check_ways_in with name-aware kiosk behavior and captured headers.

## File status
Baseline: c3a74447 (origin/main).

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/apoe-cookie-1206.md | Claim and checkpoints | WIP | not run | this checkpoint |
| main_python/partner_enter.py | Ordered kiosk cookie validation | pending | not run | uncommitted |
| config/partners.json | APOE native cookie and legacy fallback | pending | not run | uncommitted |
| qc/checks/check_ways_in.py | Assert cookie names, order, scoping and pairing | pending | not run | uncommitted |
| docs/changelog/entries/2026-12-06-apoe-kiosk-cookie.md | Record the compatibility fix | pending | not run | uncommitted |
| docs/CHANGELOG.md | Generate the public list | pending | not run | uncommitted |
| docs/experiments/experiment-records.md | Record bounded verification | pending | not run | uncommitted |

## Facts found
- Legacy APOE 8e5491c and standard Photobooth accept pb_device_main. APOE a6197b6 accepts pb_apoe_device_main on the main listener and a separate cookie on the TV listener.
- Native /api/kiosk/status validates one request cookie by the configured name. An isolated actual startup exercised the native cookie and confirmed that the same token under the legacy name failed.
- The locally registered partner manifest inherits the pairing block. Keep the registered app folder and path to its runtime.
- Existing Hub code forwards the backend's Set-Cookie without changes. Validate current then legacy one at a time to avoid sending the shared legacy cookie when the current name succeeds.

## Done
- Read-only audit complete. Separate branch and worktree created and attached.

## Next
1. Prepare code and QC before the shared local driver is available.
2. Run changed QC and sabotage check_ways_in, record evidence, and submit the PR with auto-merge when green.

## Blocked
- Shared local QC driver is reserved by the Windows installer gate. Source edits and audit can continue.
