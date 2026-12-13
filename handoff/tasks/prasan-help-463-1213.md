# Recover Prasan project Help and experiment records

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:pr463
Conversation:
Lease-until: 2026-12-13 09:50 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 09:05 +0700
Branch: codex/prasan-help-463-1213
Last commit: 8d4cb23d
Plan: -

## Goal
Recover four-language Prasan project Help, changelog, and experiment records from PR #463, which conflicts with main.

## Requirements and decisions
- 2026-12-13 (user, project chat 07:57Z): resolve conflicts on PR #479 and PR #463, check the duplicated parts, keep Help and records complete.
- 2026-12-13 (user, project chat 02:30Z): read rules from the checkout's own paths, not E:/; report skills or tools that are missing here, never claim they ran.
- 2026-12-13 (Claude): merging, closing either PR or adding the auto-merge label were not asked; left to the user.
- Open: whether to merge both PRs or merge #479 and close #463 (they carry the same Help); user decides.

## Doing now
Conflicts resolved with origin/main 7390b168 (Claude, Linux cloud clone). Waiting for the user to merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4e1a9a72

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |

## Facts found
- PR #463 carries byte-identical Help (help.html, parts/hub.html, th/zh/ja.json), changelog entry and Prasan record block; this PR adds only one QC line and this task file.
- Prasan PR #9 merged; MICE PR #463 remains open and conflicts. Its Help and records are absent from main.
- Existing task prasan-project-context-1212 returned STOP; this is a separate recovery task.

## Done
- 2026-12-13 Claude: merged origin/main 7390b168; kept every line of experiment-records.md from both sides; rebuilt CHANGELOG.md; aligned records with PR #463 so either PR can merge second cleanly. Non-browser QC green; 6 browser checks not run (no Edge on Linux).
- Restored four-language Help and experiment records from PR #463; changed QC 1837/0 after staging entry.
- Created worktree from fetched origin/main; prior PR untouched.

## Next
1. User: merge this PR (and #463 or close it). Browser checks still need a run on GitHub full-qc or the PC.

## Blocked
- Nothing.
