# Ask necessary decisions together and never repeat answers

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-13 00:11 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 23:26 +0700
Branch: codex/grill-one-round-1212
Last commit: -
Plan: -

## Goal
User explicitly ordered a shared rule: investigate existing answers and ask all necessary known decisions together in the first round, then act without asking again where authorized.

## Doing now
Shared rule and four generated entry files pass QC; preparing PR.

## File status
Baseline: edf377cf.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/grill-one-round-1212.md` | User request and progress | added | not run | uncommitted |
| `docs/ai_rules/start_here.md` | Clarification and grilling rule | modified | build passed; changed QC 783/0 | uncommitted |
| `AI_RULES.md` | Regenerated shared rules | modified | build passed; changed QC 783/0 | uncommitted |
| `AGENTS.md` | Regenerated Codex rules | modified | build passed; changed QC 783/0 | uncommitted |
| `CLAUDE.md` | Regenerated Claude rules | modified | build passed; changed QC 783/0 | uncommitted |
| `GEMINI.md` | Regenerated Gemini rules | modified | build passed; changed QC 783/0 | uncommitted |
| `docs/changelog/entries/2026-12-12-batch-grilling-questions.md` | Changelog | added | changed QC 783/0 | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | changed QC 783/0 | uncommitted |
| `docs/experiments/experiment-records.md` | QC result | modified | pending QC | uncommitted |

## Facts found
- User says batch even 20-30 necessary questions in the first round; do not re-ask decisions already given, and continue authorized work.
- Safety rules and new consequential decisions not knowable in the first round still require appropriate confirmation.

## Done
- User explicitly authorized changing rule files; isolated worktree from origin/main.
- Gemini rule-pack split landed in PR #469; four packs exist and build_ai_rules.py --check passed before this edit.

## Next
1. Modify source part, build generated rule files, verify and open PR.

## Blocked
- Nothing.
