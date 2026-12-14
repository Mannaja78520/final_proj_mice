# Use scoped permissions for Gemini CLI dispatch

Owner: gemini
Conversation: 621105b9-b7ae-4322-bb99-c1d1e3925b92
Lease-until: 2026-12-14 12:43 +0700
Status: doing
Waiting-for:
Updated: 2026-12-14 11:58 +0700
Branch: codex/gemini-cli-permissions-1214
Last commit: -
Plan: -

## Goal
Enable Gemini CLI dispatch without disabling all permissions.

## Requirements and decisions
- 2026-12-14, user chat: fix Gemini CLI permissions and dispatch laptop work under the correct project; retain existing guards and prior local work.

## Doing now
Review the scoped dispatcher and correct AGY's false-success exit on denied command before landing.

## File status
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/gemini-cli-permissions-1214.md | Record task and findings | doing | not run after edit | uncommitted |
| tools/gemini_dispatch.py | Scoped CLI permissions | doing | changed QC 423 passed; denial exit issue remains | uncommitted |
| docs/CHANGELOG.md | Build changelog | doing | changed QC 423 passed | uncommitted |
| docs/changelog/entries/2026-12-14-gemini-scoped-permissions.md | Change log | doing | changed QC 423 passed | uncommitted |

## Facts found
- tools/gemini_dispatch.py:63 currently invokes --dangerously-skip-permissions.
- Session-only settings with permissions.allow command(git status) permitted the exact command; whoami was denied in headless mode.
- AGY default mode allowed whoami despite allowlist. accept-edits mode permitted file edit and allowed git status, denied whoami, but the denied invocation exited 0: prevent false success and lease stalls before merge.
- TV worktree is behind its remote by four commits and has staged and unstaged task-file changes; preserve both.

## Done
- Created isolated branch and attached worktree from fetched origin/main.

## Next
1. Handle denied-command output as failure without breaking streaming logs; test lease release/failover.
2. Run scoped positive and negative tests through dispatcher, changed QC, then PR.

## Blocked
- AGY reports a denied headless command with exit code 0; do not mark dispatcher complete until handled.
