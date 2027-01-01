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
Why: every AI should reach the same decision (user 2027-01-01). Files and checks:
- `docs/ai_rules/architecture_and_ui.md`: one line telling every AI to read the records; checked by build_ai_rules.py and check_ai_rules.
- `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`: generated from that part.
- `docs/decisions/README.md`, `docs/decisions/0003-alone-and-together.md`, `docs/decisions/0004-board-identity-is-the-chip.md`, `docs/decisions/0005-settings-live-in-config-files.md`: the records; checked against their source docs.
- `tools/shared_rules/`: friend short rules read again (`share_rules.py confirm`); the records are MICE-only, so no friend text changes.
- `docs/CHANGELOG.md`, `docs/changelog/entries/2027-01-01-adr-ai-reads.md`: entry.

## File status
Baseline: origin/main c4f1c2c1, then merged main after PR #786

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

## Plan review
Plan decision: claude - all seven findings of both rounds were checked against the code and written into the records; the hub-to-hub merge limit is recorded, its code fix is not part of a documents task.
- Round 1, codex: CHANGES
  - Split apps inherit the ADR rule without `docs/decisions/`. Link to the canonical MICE index and verify the reference in both fresh builds and rule syncs. The existing generated-file check only checks for drift. [split_app.py](E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/tools/split_app.py:124) · [share_rules.py](E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/tools/share_rules.py:115)
  - ADR 0003 says standalone apps never look for a hub. `way_back()` explicitly looks up the hub by app ID. Say the hub is optional and qualify capability-based discovery as service lookup. [alone.py](E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/main_python/alone.py:96)
  - ADR 0004 caps each board at three routes. `modules_everywhere()` appends remote-hub routes to the same row. Drop the cap. [hub_modules.py](E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/main_python/hub_modules.py:290)
  - ADR 0005 adds a universal `*.default.json` rule that HANDOFF rule 8 never set. The build ships `config/voice.json` and `config/page_access.json`. Keep the accepted rule about one configuration source. [HANDOFF.md](E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/HANDOFF.md:120) · [MiceHub.spec](E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/MiceHub.spec:73)
- Round 2, codex: CHANGES
  - ADR 0004 overstates cross-hub deduplication. `/api/mine` drops the chip and cable key, so remote RS485 boards with the same ID and type can merge into one row. Record this limit and reserve a two-hub regression test for the implementation fix. [API payload](/E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/main_python/main.py:2945) · [Merge key](/E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/main_python/hub_modules.py:42)
  - ADR 0003 should allow configured endpoints. The face watcher uses `peers.where()`, which prefers a live configured address before trying capability discovery. [Caller](/E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/apps/faces/service.py:1497) · [Lookup](/E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/main_python/peers.py:146)
  - ADR 0003 promises camera sharing whenever another app owns the camera. Sharing requires a stream, and existing QC verifies the busy response when none is available. [Camera check](/E:/final_proj/MICE/mice_system/.staging/adr-ai-reads/qc/checks/check_camera_standalone.py:83)
