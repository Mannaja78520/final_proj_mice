# Use scoped permissions for Gemini CLI dispatch

Owner: codex
Conversation: codex desktop
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 11:45 +0700
Branch: codex/gemini-cli-permissions-1214
Last commit: -
Plan: -

## Goal
Enable Gemini CLI dispatch without disabling all permissions.

## Requirements and decisions
- 2026-12-14, user chat: fix Gemini CLI permissions and dispatch laptop work under the correct project; retain existing guards and prior local work.

## Doing now
Investigate supported per-session permissions and safe dispatcher design; preserve existing hooks and avoid broad command allowlists.

## File status
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/gemini-cli-permissions-1214.md | Record task and findings | doing | changed QC running | uncommitted |
| tools/gemini_dispatch.py | Scoped CLI permissions | pending | not run | uncommitted |

## Facts found
- tools/gemini_dispatch.py:63 currently invokes --dangerously-skip-permissions.
- Session-only settings with permissions.allow command(git status) permitted the exact command; whoami was denied in headless mode.
- TV worktree is behind its remote by four commits and has staged and unstaged task-file changes; preserve both.

## Done
- Created isolated branch and attached worktree from fetched origin/main.

## Next
1. Verify supported permissions for safe task execution, design dispatcher and tests.
2. Reconcile TV checkout via a separate fresh worktree without discarding the existing changes.

## Blocked
- nothing.
