# Close merged QUEUED task files and audit pushed Codex branches

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 14:52 +0700
Branch: gemini/board-cleanup-1214
Last commit: 0525c881
Plan: -

## Goal
Clean up stale task files whose PRs already merged, inspect the 3 pushed-no-PR Codex branches (`codex/qc-child-thread-1214`, `codex/prasan-lease-gate-1212`, `codex/portable-skills-1213`), and unblock PR #497 if PR #517 merged.

## Requirements and decisions
- 2026-12-14 user/parent: delete fully merged stale task files or mark `Status: done` if a follow-up step remains; inspect the 3 Codex branches without opening empty PRs; only unblock PR #497 if PR #517 is `MERGED`.

## Doing now
Done: removed 5 fully merged task files, marked `checkout-guard-1212` done, audited the 3 pushed Codex branches, verified PR #517 is still `OPEN` (so PR #497 remains untouched), and ran changed QC.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0525c881

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | changed QC 72/0 (21.3s) | uncommitted |
| `docs/changelog/entries/2026-12-14-board-cleanup-1214.md` | Changelog entry | added | changed QC 72/0 (21.3s) | uncommitted |
| `handoff/tasks/checkout-guard-1212.md` | Marked Status: done (PR #460 merged) | modified | changed QC 72/0 (21.3s) | uncommitted |
| `handoff/tasks/prasan-context-1212.md` | Removed merged task file (PR #452) | deleted | changed QC 72/0 (21.3s) | uncommitted |
| `handoff/tasks/prasan-local-rules.md` | Removed merged task file (PR #451) | deleted | changed QC 72/0 (21.3s) | uncommitted |
| `handoff/tasks/task-decisions-1213.md` | Removed merged task file (PR #484) | deleted | changed QC 72/0 (21.3s) | uncommitted |
| `handoff/tasks/ui-pass-tv-1212.md` | Removed merged task file (PR #491) | deleted | changed QC 72/0 (21.3s) | uncommitted |
| `handoff/tasks/voice-local-slots-1212.md` | Removed merged task file (PR #464) | deleted | changed QC 72/0 (21.3s) | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `handoff/tasks/ui-pass-tv-1212.md` (PR #491), `prasan-context-1212.md` (PR #452), `prasan-local-rules.md` (PR #451), `task-decisions-1213.md` (PR #484), and `voice-local-slots-1212.md` (PR #464) were 100% merged into `origin/main` and had no remaining hardware/local follow-up.
- `handoff/tasks/checkout-guard-1212.md` (PR #460) merged into `origin/main`, with a deferred root-checkout reconciliation note; marked `Status: done`.
- `origin/codex/qc-child-thread-1214` (1 commit `7e8f08a6`): adds only `handoff/tasks/qc-child-thread-1214.md` (task stub, no code).
- `origin/codex/prasan-lease-gate-1212` (5 commits): `Status: blocked` on atomic shared-claim dependency; only task/changelog/experiment-record updates, no Prasan dispatch code.
- `origin/codex/portable-skills-1213` (7 commits): bundles 23 MIT/Apache skills under `.agents/skills/` (45 files, +6645/-5 lines) + AI rules/changelog/records; lease expired 2026-12-13 10:17 +0700.
- PR #517 (`gemini/fix-ai-dispatch-linux-1214`) is still `OPEN` (conflicts with `main`), so PR #497 (`codex/gemini-cli-permissions-1214`) was not merged with `origin/main`.

## Done
- Removed 5 fully merged task files (`ui-pass-tv-1212`, `prasan-context-1212`, `prasan-local-rules`, `task-decisions-1213`, `voice-local-slots-1212`) and marked `checkout-guard-1212` as `Status: done`.
- Audited `codex/qc-child-thread-1214`, `codex/prasan-lease-gate-1212`, `codex/portable-skills-1213`, and PR #517/#497.
- Added changelog entry `docs/changelog/entries/2026-12-14-board-cleanup-1214.md` and rebuilt `docs/CHANGELOG.md`.

## Next
1. Wait for GitHub `full-qc` + `auto-merge` on this PR.
2. Unblock PR #497 after PR #517 merges.

## Blocked
- Nothing.
