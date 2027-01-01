# ADRs: every AI reads them; record the other big decisions

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 12:35 +0700
Branch: claude/adr-ai-reads
Last commit: -
Plan: -

## Goal
"แล้ว ADR ที่เคยบอกเพื่อให้ ai ทำเรื่องเดียวอะที่ตามใน video ที่เคยส่ง" (user, 2027-01-01): every AI should reach the same decision by reading the records.

## Requirements and decisions
- 2027-01-01, thread: the message above is read as the order to add the rule line (offered in the reply before it) and to record the other big decisions.
- 0002 is taken by task account-continuity; this task uses 0003-0005.

## Doing now
Records and rule line written; QC, then PR.

## File status
Baseline: origin/main c4f1c2c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/decisions/0003-alone-and-together.md` | new record | done | read from standalone-apps.md | this checkpoint |
| `docs/decisions/0004-board-identity-is-the-chip.md` | new record | done | read from scaling-ids.md | this checkpoint |
| `docs/decisions/0005-settings-live-in-config-files.md` | new record | done | HANDOFF.md rule 8 | this checkpoint |
| `docs/decisions/README.md` | 3 index rows | done | QC | this checkpoint |
| `docs/ai_rules/architecture_and_ui.md` | one line: read the records | done | build_ai_rules.py | this checkpoint |
| `AI_RULES.md` `CLAUDE.md` `AGENTS.md` `GEMINI.md` | generated | done | check_ai_rules in QC | this checkpoint |
| `docs/changelog/entries/2027-01-01-adr-ai-reads.md` `docs/CHANGELOG.md` | entry | done | check_changelog | this checkpoint |

## Facts found
- PR 786 (rules slim) rebuilds the same generated files: if it merges first, merge origin/main and run tools/build_ai_rules.py again.

## Done
- nothing merged yet

## Next
1. Open PR with label auto-merge; follow to merge.

## Blocked
- nothing
