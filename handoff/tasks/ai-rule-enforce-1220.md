# Enforce AI rules: 6 checks from audit

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Queue-reason: ai_watch gave up after 3 round(s), 3 without progress
Queue:
Conversation: auto-202612201547
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-20 22:49 +0700
Branch: codex/ai-rule-enforce-1220
Last commit: aeab3db5
Plan: -

## Goal
<the user's ask, in their words if possible>

## Requirements and decisions
- 2026-12-20, user chat: read CLAUDE.md, AGENTS.md and this task; claim lease; split as Next specifies; renew each step; keep handoff and File status current; run `python qc/run_qc.py --changed --quiet` before each push; add changelog entries; open PRs and label auto-merge; no popup windows; do not write thesis.
- 2026-12-20, task file: implement six checks: UI language parity QC; one app per PR QC; remove auto-merge label/comment for conflicts older than 1h; board detects merged-task leftovers and leases expired >3 days; Gemini dispatch permissions option/default; prevent AI files at C:/E: roots outside repo/.local. Split groups: (1+2), (3), (4), (5), (6).
- Unresolved: none. Scope note: task groups require separate sessions/PRs per repository rules.

## Doing now
Finalize parent split handoff: record latest checkpoint, leave implementation to the five queued fresh-session subtasks, and release this parent lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 25e83402e7c58dff458ed229d5bc1182baf093af; clean worktree at fetched task branch head.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/ai-rule-enforce-1220.md | Record user scope, baseline, split plan, and split outcome | done | `run_qc --changed`: 80 passed, 0 failed in 24.7s | this checkpoint |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `HANDOFF.md` ?How to hand off?: each child task must have a fresh session and one PR; each changed/generated file must appear in File status.
- `tools/handoff.py split`: generated five child task groups and matching remote `origin/claude/...` branch refs; `handoff.py list` did not show child task files locally on this parent branch.

## Done
- Recorded user scope, baseline, and five-group split plan in this task. `python tools/pc_assistant_ensure.py` confirmed keep-running check already on. `python qc/run_qc.py --changed --quiet`: 80 passed, 0 failed (29.1s); only existing SyntaxWarning messages from three QC scripts.
- `python tools/handoff.py split ai-rule-enforce-1220` created five groups: `ai-rule-enforce-1220-pr-qc-rules`, `ai-rule-enforce-1220-merge-conflict-timeout`, `ai-rule-enforce-1220-board-stale-tasks`, `ai-rule-enforce-1220-gemini-permissions`, and `ai-rule-enforce-1220-drive-root-hygiene`. `handoff.py list` showed corresponding `origin/claude/...` branches; child tasks need fresh sessions.

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- Parent implementation is split across five queued tasks; fresh sessions must take those tasks.

## Requirements and decisions
- 2026-12-20 user (Thai, "ทำตามนั้น"): do all 6 enforcement items. This order also allows editing rule-related files and QC for these items.
1. New QC check_ui_needs_lang: PR changing *.html/*.js under apps/ or web/ must touch lang/*.json or Help, else fail.
2. New QC check_one_app_per_pr: PR touching more than one apps/<x> needs label batch or a parent task.
3. auto-merge.yml: remove label auto-merge and comment when PR conflicts with main for over 1 hour (PR 575 is stuck).
4. handoff.py board: PROBLEM when a merged PR's task file still exists, and when a lease expired over 3 days ago (22 + 11 now).
5. gemini_dispatch.py: add --skip-permissions (runs agy --dangerously-skip-permissions; user allowed Gemini permanently 2026-12-02) or a default settings file, so headless jobs stop failing with permissions auto-denied.
6. QC/hook: no new AI-made files at drive roots (C:\, E:\) outside repo/.local; all tmp goes to .local/.
## Next
Each queued child task must be claimed in a fresh session, then implemented, QC-verified, pushed, opened as a PR, and labeled `auto-merge`. Child tasks: `ai-rule-enforce-1220-pr-qc-rules`, `ai-rule-enforce-1220-merge-conflict-timeout`, `ai-rule-enforce-1220-board-stale-tasks`, `ai-rule-enforce-1220-gemini-permissions`, `ai-rule-enforce-1220-drive-root-hygiene`.

## Merge decision (user 2026-12-20, Thai)
The user wants ONE rules pass: fold the 6 items above AND the new-system rules into task `ai-persistence-escalation` (Codex, branch codex/ai-persistence-escalation, worktree mice_system_ai_persistence, uncommitted work there: do not touch it while its lease is live). When that task resumes (Codex limit until 2026-12-21 20:00 +0700), read this file and the 5 child tasks (branches claude/ai-rule-enforce-1220-*), then do all rule changes together: the rule text from the persistence task, plus the 6 enforcement checks. Children stay paused (Queue: empty). Do not start them separately.
