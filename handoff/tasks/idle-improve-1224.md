# One small improvement a day, by itself, when nobody needs the AIs

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 04:43 +0700
Branch: claude/idle-improve-1224
Last commit:
Plan: claude 2026-12-24
Tier: hard
Kind: project
Queue: paused
Queue-reason: waits for quota-share-1224 and worked-memory-1224 (same files), then the plan review
After: quota-share-1224, worked-memory-1224

## Goal
Once a day, when no AI work is waiting, AI Watch starts one small job that fixes one thing with real evidence behind it. It stays inside a token limit and goes through the normal PR and QC.

## Requirements and decisions
- User 2026-12-23 23:14 and 23:28: improve the system in idle time; do not ask which one, handle it in the back, but limit the tokens.
- User 2026-12-23 23:30: agreed that it is once a day, with a token limit, by normal PR and QC.
- Standing rule (user 2026-12-21): do not activate the old idle backlog. So a job may only come from fresh evidence, never from an old task file.
- Standing rule (user 2026-10-29): AI Watch never starts at logon and must not cost heat while gaming.

## Plan
1. `tools/idle_improve.py`, standard library only.
   - `candidates(root, now)` reads local facts, no AI: (a) ways that failed twice or more in the last 14 days and never worked since (`tools/worked.py`); (b) `Not run:` lines of PRs merged in the last 7 days, without the ones that need a robot, a lab, a camera or a person; (c) an offer in `config/ai_promos.json` whose `checked` date is older than 7 days; (d) task files whose branch is merged and that nobody closed.
   - `pick(candidates, history)` takes the first one that was not tried in the last 14 days. Order a, b, d, c. No candidate = no job that day, one line in the events log.
   - `make_task(candidate)` makes a worktree and a branch from fetched origin/main and one task file: Tier normal, Kind project, `Queue: auto`, the evidence, one acceptance check, and the limits below.
2. `tools/ai_watch.py`: call it at the one place where the watcher is about to stop because nothing is left to do. A job was made = go on instead of stopping. Any error = one line in the log, then stop as before.
3. It says no when: the switch is off (`config/ai_watch.json` `idle_improve.enabled`); a job was already made less than 20 hours ago; the last job's PR is still open; a full-screen game or a presentation runs (`SHQueryUserNotificationState`); no enabled AI has 40% of its 5-hour window and a surplus of 0 or more on its week (`limitwatch/share.py`).
4. Limits written in the task file: one coherent change; no rule files, guards, secrets, friend repos, hardware, experiment or thesis data; no deletes except closing a merged task file through `handoff.py tidy`. The existing token limit per task applies (`task_tokens.start.normal`), with `max_folds` 0 for this kind: at the limit it is saved and left, not queued again.
5. `python tools/idle_improve.py show` prints what it would pick today and why it says no, and starts nothing.
6. `qc/checks/check_idle_improve.py`: every "no" in step 3 proven by its own case; twice in one day makes one job; an old task file never becomes a job; a failing `candidates` never stops the watcher from stopping; a lab line is skipped.

Risks: a job nobody wants (kept small, one open PR at most); quota gone when the user needs it (the 40% and surplus rule); two workers in the same file (only when no task is live or queued).
What can go: no web page, no setting in the app. The `show` command and the switch are enough.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|

## Facts found
- `tools/ai_watch.py` cmd_run: the stop is at `auto_stop_when_idle and not w.has_active_work()`.
- `tools/limitwatch/token_budget.py` decide(): go, extend, fold, change; `max_folds` is one number for all tasks today.
