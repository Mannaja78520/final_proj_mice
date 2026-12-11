# Reset every password to factory default, local proof only

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:pwreset-1211
Conversation:
Lease-until: 2026-12-11 17:08 +0700
Status: doing
Updated: 2026-12-11 16:23 +0700
Branch: claude/password-reset-1211
Last commit: -
Plan: -

## Goal
User: one command that forces every password back to the factory default, for when a user forgets it.

## Doing now
QC green, commit, PR with label auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b384af39

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/reset_passwords.py`, `tools/reset_guard.py`, `config/password_reset.json` | new reset command | done | check_password_reset 18/18, sabotage 4/4 | this checkpoint |
| `tools/hub_reset_password.py`, `main_python/hub_usb.py`, `firmware/src/*` | admin gate, hub guard, FACTORY LOGIN | done | pio 4 envs OK; QEMU not run (not installed) | this checkpoint |
| help parts, lang, changelog, launchers, systems | docs | done | --changed QC | this checkpoint |

## Facts found
- Partner app password tools are listed in config/password_reset.json; Photobooth and APOE not installed on this PC, so those two entries are untested.

## Done
- Code, tests, help.

## Next
1. Lab day: flash one board, run `python tools/reset_passwords.py --board COMx`.

## Blocked
- nothing
