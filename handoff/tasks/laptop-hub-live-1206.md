# Validate the new laptop Hub without overwriting the original checkout

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-06 00:59 +0700
Status: doing
Updated: 2026-12-06 00:14 +0700
Branch: codex/laptop-hub-live-1206
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Bring the laptop Hub up to date without overwriting the original checkout or app data.

## Doing now
Plan a safe activation using the verified source checkout. Original shortcut remains on the original checkout.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| docs/experiments/experiment-records.md | Source launch evidence | done | HTTP 200 for version, Hub and fonts | this checkpoint |
| handoff/tasks/laptop-hub-live-1206.md | Live activation checkpoint | doing | not run | this checkpoint |

## Facts found
- Desktop MICE Hub.lnk opens the original source supervisor, not dist/MiceHub.exe.
- Root HEAD 5e668b60 is 13 commits behind. Local edits to PLAN and plan_state overlap upstream.
- New sibling worktree at c3a74447 serves its Hub and fonts. It can find sibling partners by their normal paths, but activation must preserve user auth, extensions and Studio data paths.

## Next
- Make the production route concrete without replacing the original user changes or database. Voice and RL may progress in parallel if shared QC, VM and GPU resources allow.
