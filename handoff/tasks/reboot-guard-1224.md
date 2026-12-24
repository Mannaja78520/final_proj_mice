# Deny reboot and shutdown commands from AI sessions

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 14:29 +0700
Branch: claude/reboot-guard-1224
Last commit: -
Plan: -

## Goal
An AI session must not restart or switch off a real machine by itself.

## Requirements and decisions
- 2026-12-24, relayed by the project coordinator (project thread): the user asked to finish the remaining work from the reviewed video. One item: block reboot commands on real machines.
- Test VMs behind localhost stay allowed, and so does cancelling a shutdown.
- Not covered, open: Codex, chats opened outside the repo, reboots made from inside a script.

## Doing now
Opening the PR.

## File status
Baseline: 8086aa93

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/gemini_guard.py` | reboot rule and Claude hook entry | done | check_gemini_guard 112 passed | this branch |
| `qc/checks/check_gemini_guard.py` | cases | done | 112 passed | this branch |
| `.claude/settings.json` | PreToolUse hook | done | check_gemini_guard, stand-in run | this branch |
| `docs/changelog/entries/2026-12-24-reboot-guard.md` | entry | done | check_changelog | this branch |
| `docs/CHANGELOG.md` | rebuilt | done | check_changelog | this branch |

## Done
- Rule and hook written and checked.

## Next
1. Merge the PR.

## Blocked
- nothing
