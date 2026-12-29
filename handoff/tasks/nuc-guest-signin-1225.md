# Open the guest page at sign-in on a booth PC

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: nuc-thread-1225
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 00:45 +0700
Branch: claude/project-thread-y69v6l
Last commit: 59396470
Plan: -

## Goal
After sign-in a booth PC shows the guest page, and the live NUC runs the latest version.

## Requirements and decisions
- 2026-12-24 (project thread, user): the guest activity page is full screen without the top bar; staff can still leave full screen.

## Doing now
PR 690 waits for GitHub checks. Files and why:
- `config/install.json`, `config/install_text.json`, `tools/install_MICE.py`, `tools/installer/context.py`, `tools/installer/steps.py`: installer option for the page opened at sign-in; checked by check_installer.
- `main_python/supervisor.py`: wait for the hub, then open that page; checked by check_installer.
- `tools/visual/probe.js`: a guide may quote a Thai button name; checked by check_visual_language.
