# Enforce AI rules: 6 checks from audit

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:rule-enforce
Conversation: rule-enforce-1220
Lease-until: 2026-12-20 22:52 +0700
Status: doing
Waiting-for:
Updated: 2026-12-20 22:07 +0700
Branch: codex/ai-rule-enforce-1220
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
- 2026-12-20 user (Thai, "ทำตามนั้น"): do all 6 enforcement items. This order also allows editing rule-related files and QC for these items.
1. New QC check_ui_needs_lang: PR changing *.html/*.js under apps/ or web/ must touch lang/*.json or Help, else fail.
2. New QC check_one_app_per_pr: PR touching more than one apps/<x> needs label batch or a parent task.
3. auto-merge.yml: remove label auto-merge and comment when PR conflicts with main for over 1 hour (PR 575 is stuck).
4. handoff.py board: PROBLEM when a merged PR's task file still exists, and when a lease expired over 3 days ago (22 + 11 now).
5. gemini_dispatch.py: add --skip-permissions (runs agy --dangerously-skip-permissions; user allowed Gemini permanently 2026-12-02) or a default settings file, so headless jobs stop failing with permissions auto-denied.
6. QC/hook: no new AI-made files at drive roots (C:\, E:\) outside repo/.local; all tmp goes to .local/.
## Next
Run python tools/handoff.py split ai-rule-enforce-1220 first: one sub-task and one PR per item (or per narrow group: 1+2 QC, 3 workflow, 4 board, 5 dispatch, 6 hygiene). Each PR: changelog entry, systems.json, run_qc --changed, label auto-merge. Tests in temp folders. Record decisions here.
