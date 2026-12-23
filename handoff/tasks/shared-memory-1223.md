# One memory every AI sees; old rules are reported at the start

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: rules
Conversation:
Lease-until: 2026-12-23 19:30 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 18:47 +0700
Branch: claude/shared-memory-1223
Last commit: fce832f5
Plan: -

## Goal
Every AI on this PC sees the same durable facts, private ones stay off the public repo, and a session is told at its start when its rules are older than origin/main.

## Requirements and decisions
- User 2026-12-23 (project thread): fix all 10 points of the approved AI teamwork plan. This task is point 8: shared facts, private data kept out, freshness and rule version at session start.
- Decision 2026-12-23: read Claude's own notes in place instead of copying them (copies would go stale). Private facts go to `.local/shared_memory` with `add --pc`.
- Five public facts were moved from Claude's notes without addresses, device ids or personal paths.

## Doing now
Code, checks and rule texts are written. Running --changed QC, then PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 553f7402

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | start text: one worktree, PR | modified | --changed QC 1559 passed | 8ad4303f |
| `AGENTS.md` | entry | modified | --changed QC 1559 passed | 8ad4303f |
| `AI_RULES.md` | entry | modified | --changed QC 1559 passed | 8ad4303f |
| `CLAUDE.md` | entry | modified | --changed QC 1559 passed | 8ad4303f |
| `GEMINI.md` | entry | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/CHANGELOG.md` | generated | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/ai_rules/brief_style.md` | memory and skills line | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/ai_rules/start_here.md` | memory line | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/ai_rules/vendor/ai_rules_header.md` | memory line | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/changelog/entries/2026-12-23-shared-memory-pc-notes.md` | entry | added | --changed QC 1559 passed | 8ad4303f |
| `docs/systems.json` | ownership | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/systems/agents.md` | generated | modified | --changed QC 1559 passed | 8ad4303f |
| `docs/systems/qc.md` | generated | modified | --changed QC 1559 passed | 8ad4303f |
| `handoff/memory/MEMORY.md` | entry | modified | --changed QC 1559 passed | 8ad4303f |
| `handoff/memory/merge-green-prs-yourself.md` | entry | added | --changed QC 1559 passed | 8ad4303f |
| `handoff/memory/old-nong-firmware-sd.md` | entry | added | --changed QC 1559 passed | 8ad4303f |
| `handoff/memory/phrase-test-to-the-end.md` | entry | added | --changed QC 1559 passed | 8ad4303f |
| `handoff/memory/record-data-not-thesis.md` | entry | added | --changed QC 1559 passed | 8ad4303f |
| `handoff/memory/search-web-before-answering.md` | entry | added | --changed QC 1559 passed | 8ad4303f |
| `qc/checks/check_memory.py` | PC notes stay private | modified | --changed QC 1559 passed | 8ad4303f |
| `qc/checks/check_start_note.py` | old rules are named | added | --changed QC 1559 passed | 8ad4303f |
| `tools/ai_brief.txt` | entry | modified | --changed QC 1559 passed | 8ad4303f |
| `tools/handoff.py` | check and claim print the note | modified | --changed QC 1559 passed | 8ad4303f |
| `tools/memory.py` | PC notes: list and add --pc | modified | --changed QC 1559 passed | 8ad4303f |
| `tools/resume_hint.py` | prints the note; skips closed tasks | modified | --changed QC 1559 passed | 8ad4303f |
| `tools/start_note.py` | old rules and memory note | added | --changed QC 1559 passed | 8ad4303f |


## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
