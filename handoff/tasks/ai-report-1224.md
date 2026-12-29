# AI report: who does what, what is stuck, what finished

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: 2bb8a2b8
Lease-until: 2026-12-24 14:56 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 14:11 +0700
Branch: claude/ai-report-1224
Last commit: -
Plan: -

## Goal
See in one place what each AI is doing, on which machine, what is stuck, what finished overnight and which memory notes to check.

## Requirements and decisions
- 2026-12-24, relayed by the project coordinator (project thread): the user asked to finish the remaining work from the reviewed video.
- 2026-12-24, user (project thread): AI activity belongs with Prasan and ai_watch, not the command room.
- Memory notes are only listed; deleting one is the user's choice.
- "Who is it answering" is not a field for coding agents; the command room already shows robot voice answers.

## Doing now
Opening the PR.

## File status
Baseline: 8086aa93

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/ai_report.py` | new report command | done | check_ai_report, real run | this branch |
| `qc/checks/check_ai_report.py` | new check | done | changed QC | this branch |
| `docs/systems.json` | own the new files | done | check_systems | this branch |
| `docs/systems/*.md` | rebuilt | done | check_systems | this branch |
| `docs/changelog/entries/2026-12-24-ai-report.md` | entry | done | check_changelog | this branch |
| `docs/CHANGELOG.md` | rebuilt | done | check_changelog | this branch |

## Done
- Prasan tab that shows this report: Mannaja78520/prasan PR 27.

## Next
1. Merge this PR, then click through the Prasan tab against the real report.

## Blocked
- nothing

## Status check
- 2026-12-24 14:31 +0700 (claude): Ignoring 9 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["E:/final_proj/MICE/mice_system"].hasTrustDialogAccep
