# Shorter handoff board (token saving)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:ai-watch
Queue: auto
Tier: simple
Kind: project
Conversation: claude dispatch
Lease-until: 2026-12-25 07:35 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 06:50 +0700
Branch: claude/board-short-1225
Last commit: -
Plan: -

## Goal
User 2026-12-25: find why AI token use spikes; if a problem is real, fix it.

## Requirements and decisions
- 2026-12-25 (user, project thread): fix real problems found. Anything that lowers quality, drops a user rule or changes a chosen model waits for the user.

## Doing now
handoff.py board: do not repeat each merged-but-open task as a problem line (tools/handoff_live.py, one test). Measured: 1.9k of 10k chars, 910 runs since 2026-12-11.

## File status
Baseline: origin/main at task start.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/handoff_live.py` | hide merged-open problem lines unless --all | done | check_handoff_live (see PR) | this checkpoint |
| `qc/checks/check_handoff_live.py` | test short and full board | done | same | this checkpoint |
| `docs/CHANGELOG.md` | generated | done | check_changelog | this checkpoint |
| `docs/changelog/entries/2026-12-25-board-short.md` | entry | done | check_changelog | this checkpoint |

## Next
1. PR with auto-merge; then the merging PR or `handoff.py tidy` closes this file.

## Blocked
- nothing
