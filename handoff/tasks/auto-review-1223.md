# Hard work is read by an AI of another vendor before it merges

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation:
Lease-until: 2026-12-23 19:49 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 19:04 +0700
Branch: claude/auto-review-1223
Last commit: af03de10
Plan: -

## Goal
Hard work never merges unread: AI Watch gets an AI of another vendor to review it. Conflicting branches are repaired and parts of a split do not edit one file at the same time.

## Requirements and decisions
- User 2026-12-23 (project thread): fix all 10 points of the approved AI teamwork plan. This task is point 9: automatic independent review, parent tracking, shared-file check, repair of conflicts.
- Decision 2026-12-23: GitHub does not merge drafts, so the gate is the PR's draft state; no new service or permission is needed.
- Decision 2026-12-23: the approval belongs to the changed lines, so merging main in does not ask for a new review.
- Limit: a PR of an interactive chat that AI Watch did not start is covered by the rule text only.

## Doing now
PR is open; waiting for GitHub checks and auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f8624c0d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | entry | modified | --changed QC 1611 passed | eede85c9 |
| `AI_RULES.md` | entry | modified | --changed QC 1611 passed | eede85c9 |
| `CLAUDE.md` | entry | modified | --changed QC 1611 passed | eede85c9 |
| `GEMINI.md` | entry | modified | --changed QC 1611 passed | eede85c9 |
| `config/ai_agents.json` | review settings, prompts, commands | modified | --changed QC 1611 passed | eede85c9 |
| `docs/CHANGELOG.md` | generated | modified | --changed QC 1611 passed | uncommitted |
| `docs/ai_rules/start_here.md` | merging line | modified | --changed QC 1611 passed | eede85c9 |
| `docs/changelog/entries/2026-12-23-auto-review-1223.md` | entry | added | --changed QC 1611 passed | uncommitted |
| `docs/systems.json` | ownership | modified | --changed QC 1611 passed | eede85c9 |
| `docs/systems/ai-watch.md` | generated | modified | --changed QC 1611 passed | uncommitted |
| `docs/systems/qc.md` | generated | modified | --changed QC 1611 passed | uncommitted |
| `qc/checks/check_review_gate.py` | tests of the gate and the order | added | --changed QC 1611 passed | eede85c9 |
| `tools/limitwatch/completion.py` | calls the gate; keeps writers | modified | --changed QC 1611 passed | eede85c9 |
| `tools/limitwatch/lease_dispatch.py` | conflict repair, review capacity, UTF-8 git | modified | --changed QC 1611 passed | eede85c9 |
| `tools/limitwatch/planner.py` | parts on one file wait | modified | --changed QC 1611 passed | eede85c9 |
| `tools/limitwatch/review_gate.py` | the review gate | added | --changed QC 1611 passed | eede85c9 |


## Facts found
- Parent tracking already existed: `split` queues the parent with `After:` all its parts (check_handoff_split).
- `_default_git` read git output in the PC's own code page: a Thai diff broke it. Now UTF-8.

## Done
- Gemini read the change: 2 findings (Thai diff, a head not fetched yet was not held); both fixed and covered by check_review_gate.

## Next
1. Follow the PR to merge.

## Blocked
- nothing
