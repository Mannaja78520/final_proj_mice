# Rules that are only text get a guard

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 15:50 +0700
Branch: claude/rules-enforce-1226
Last commit: -
Plan: -

## Goal
The user asked (2026-12-26): are the rules complete, is there nothing to add, and why do the AIs still act clumsy. Find the rules that exist only as text and enforce the ones that can be.

## Requirements and decisions
- 2026-12-26, user, project thread: audit the rules, find what is missing.
- 2026-12-26, coordinator of that thread: add the root-cause rule, do the cheap enforcement fixes.
- 2026-12-24, user: no phone cameras in tests; the product still lists them.
- Plan (medium): 1 same guard for Claude and Codex, 2 camera rule in the guard and the boot probe, 3 three rules in docs/ai_rules and the shared rule files, 4 checks proven by breaking them, 5 fresh-chat review, merge, send to all repos.

## Doing now
QC, then a fresh-chat review, then the PR.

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
- Project chats of Claude start in the folder above the repo. No Claude hook was set there, and Codex had no hooks file: only Gemini was really held by tools/gemini_guard.py.
- Codex skips a new hook until the user trusts it with /hooks. It has no "ask" answer.
- The guard judges typed commands. It cannot see a web page that asks the browser for its default camera.
- A heredoc that only quotes a forbidden command is refused too. Known, kept strict.
- ~/.codex/hooks.json covers every project of the user, so end_guard.py at Stop would also ask there for unpushed commits.

## Done
- Guard live for Claude on this PC (2026-12-26): a dry-run push to main and a text with a numbered camera open were both refused in a real chat.

## Next
1. Merge, then python tools/share_rules.py run --now.

## Blocked
- Codex guard: the user has to trust it once with /hooks in Codex.
