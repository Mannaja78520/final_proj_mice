# Finish VM full deploy test (run 9+)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:deploy-test
Conversation: mice-deploy-full-1220
Lease-until: 2026-12-20 23:38 +0700
Status: doing
Waiting-for:
Updated: 2026-12-20 21:38 +0700
Branch: gemini/deploy-test-full-1220
Last commit: -
Plan: -

## Goal
<the user's ask, in their words if possible>

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Requirements and decisions
- 2026-12-20 user (Thai): continue VM deploy test via Gemini or Codex because Claude is near its limit. Bypass dispatch allowed by user.

## Facts found
- Merged fixes #577-#580. Runs 6 and 8 FAILED before install: "Error starting guest session (current status is: starting)" after 10 min waiting for admin rights. Run 7 reached 1/8 install (killed by session end). No run passed install yet.
- Run 8 log: E:\final_proj\MICE\dq_full8.log, files E:\final_proj\MICE\wt-deploywait\_out\deploy_qc\20261220-203637_full_auto (problem.png = screenshot of VM screen). Read it first.
- Notes: E:\final_proj\MICE\deploy_test_progress.md. Design: docs/deploy_test.md.
- No leftover mice-deploy-1220-* clone at 21:40. Never kill a running VBoxManage (hangs VBoxSVC).
- 5 uninstall QC checks fail on this laptop only (unelevated firewall lookup); CI green.

## Next
1. Read run 8 files + problem.png: why does the guest session stay "starting" (Guest Additions, auto-logon, UAC, VM first boot)? Fix root cause in tools/deploy_vm/*, one narrow PR.
2. Run `python tools/deploy_qc.py run --level full --now` headless from this worktree; keep process running in background, no popup windows, scratch only under the worktree or E:.
3. Record numbers in docs/experiments/experiment-records.md; changelog entry; PR with label auto-merge.
