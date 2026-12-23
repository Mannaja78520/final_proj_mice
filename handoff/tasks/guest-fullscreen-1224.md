# Guest activities page is a full-screen kiosk that staff can leave

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 00:02 +0700
Branch: claude/guest-fullscreen-1224
Last commit: -
Plan: -

## Goal
The visitor activity page (/guest/) is full screen like F11, shows no top bar, stays full screen when a visitor comes back from any activity, and staff can leave it to reach admin and other links.

## Requirements and decisions
- 2026-12-23, user in project chat: full screen activity page, visitors must not see the top; must be possible to leave; returning from any app stays full screen; one tap the first time is fine.
- Browser limit: a page can only enter full screen after a tap, and full screen drops on navigation.
- Decision (claude): /guest/ is a shell that opens same-origin activities in an overlay frame; cross-origin links navigate as before. The cross-app Apps menu (PR 630) does not show to visitors.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/web/guest/index.html` | shell, full screen, staff exit | done | headless Chrome against the live hub at 360/768/1440 | this checkpoint |
| `main_python/web/help.html` | help step | done | QC --changed | this checkpoint |
| `main_python/web/help/parts/hub.html` | help step | done | QC --changed | this checkpoint |
| `shared/web/lang/help/en.json` | translation | done | QC --changed | this checkpoint |
| `shared/web/lang/help/zh.json` | translation | done | QC --changed | this checkpoint |
| `shared/web/lang/help/ja.json` | translation | done | QC --changed | this checkpoint |
| `qc/checks/check_extensions.py` | guest page assert | done | QC --changed | this checkpoint |
| `docs/changelog/entries/2026-12-24-guest-fullscreen.md`, `docs/CHANGELOG.md` | change entry | done | QC --changed | this checkpoint |

## Next
1. Implement, verify in headless Chromium, add a check, help text in four languages, change log, PR.

## Blocked
- nothing
