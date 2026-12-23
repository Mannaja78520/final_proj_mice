# One small improvement a day, by itself, when nobody needs the AIs

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 05:28 +0700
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
   - `candidates(root, now)` has two kinds, no AI used: (a) ways that failed twice or more in the last 14 days and never worked since (`tools/worked.py`, local file); (b) `Not run:` lines in the bodies of PRs merged in the last 7 days (`gh pr list --json body`, one call per try), without the ones that need a robot, a lab, a camera or a person. No `gh` or no network = kind (b) is skipped, (a) still counts.
   - `pick(candidates, history)` takes the first one that was not tried in the last 14 days, a before b. None = no job.
   - `make_task(candidate, agent)` makes a worktree and branch from fetched origin/main and one task file: Tier normal, Kind project, `Queue: auto`, `One-shot: <agent> <units>`, the evidence and one acceptance check.
2. When it runs. One file `idle_next` in the watcher's output folder; its time = "do not try before". The watcher tries when it is about to stop because nothing is left, and `ai_watch.py start --if-work` tries when there is no work. `tools/rc_watchdog.ps1` also calls that start when `idle_next` is in the past (its OFF check and running check stay first). After a job, or with no candidate: 20 hours. After any other "no": 1 hour. No file = the watcher has never stopped by itself, so the watchdog does nothing.
3. It says no when: the switch is off (`config/ai_watch.json` `idle_improve.enabled`); `idle_next` is in the future; the last job's task or PR is still open; a full-screen game or presentation runs; no enabled AI has 40% of its 5-hour window AND a known weekly surplus of 0 or more (`limitwatch/share.py`; unknown = no).
4. `One-shot: <agent> <units>` is one new task field that the watcher obeys:
   - `lease_dispatch.auto_dispatch` gives the task to that agent only. No failover to another AI.
   - `completion.py`: the limit is that number, not the history. Over it, moving or not, and at any other point where it would fold, change approach, go up a tier or hand over: the work is saved on its branch, `Queue` is emptied, `Status: blocked`, `Waiting-for: idle run` (never `person`), and the result goes to the worked/not-worked memory. It never asks the user and never starts again by itself.
5. Limits written in the task file: one coherent change; no rule files, guards, secrets, friend repos, hardware, experiment or thesis data; no deletes.
6. `python tools/idle_improve.py show` prints what it would pick, why it says no, merged tasks nobody closed (closing stays with `handoff.py tidy --close`) and old promo dates. It starts nothing.
7. `qc/checks/check_idle_improve.py`: every "no" of step 3 by its own case; no at the stop and yes one hour later makes the job; two tries in one day make one job; unknown surplus = no; offline still gives kind (a); a lab line is skipped; an old task file never becomes a job; the wrong AI never gets a one-shot task; over the limit with and without progress both end saved, blocked, not waiting for a person, not queued; a crash in `candidates` never keeps the watcher alive.

Risks: a job nobody wants (small, one open at most); quota gone when the user needs it (step 3); two workers in the same file (only when no task is live or queued).
What can go: no web page and no setting in the app. Closing merged tasks and promo dates are only shown, not made into AI jobs.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|

## Facts found
- `tools/ai_watch.py` cmd_run: the stop is at `auto_stop_when_idle and not w.has_active_work()`.
- `tools/limitwatch/token_budget.py` decide(): go, extend, fold, change; `max_folds` is one number for all tasks today.

## Plan review
- Round 1, claude: CHANGES
  - 1. **Step 2, "once a day" does not hold.** The hook runs only when a running watcher stops (`tools/ai_watch.py:212-215`). If any step 3 "no" is true then, such as a game or low quota, the watcher exits. `start --if-work` then keeps it off (`ai_watch.py:260-262`, `rc_watchdog.ps1:316-321`), so nothing tries again until new AI work appears. Add a retry path from the watchdog, and a test for "no at stop, yes later".
  - 2. **Step 4, the token limit does not stop the job.** Over the limit with no progress is "change", not "fold". "Change" gives a fresh budget and a bigger model, normal to hard to architect (`completion.py:586-591`, `669-673`, `691`). `max_folds` 0 never applies there. `start.normal` is also only a fallback: with 3+ finished tasks the cap can grow to 4 x start (`token_budget.py:81-96`). Add a hard per-task stop and a no-progress test.
  - 3. **Step 4, `max_folds` 0 does not mean "saved and left".** `fold()` then writes `Status: blocked`, `Waiting-for: person` and "too big, split it" (`completion.py:313-338`). That asks the user, which the plan must not do. `max_folds` is also one global value, so 0 for this job needs code in `completion.py`, which the plan does not list.
  - 4. **Step 3, the quota check does not bind the AI that runs.** `auto_dispatch` picks the AI itself, using only `min_left_percent` (3) and capacity (`lease_dispatch.py:847-920`). An AI below 40% or with negative surplus can get the job. Pin the AI that passed, also on failover. State that unknown surplus (`share.surplus()` returns None) means "no", and test it.
  - 5. **Step 1, (b) and (d) are not local facts.** `Not run:` is in PR bodies (`.github/pull_request_template.md:6-7`), and the GitHub query in `handoff_live.py:103-111` does not fetch bodies. Merged-task lookup in `handoff_tidy.py` needs `gh` too. Name the source, make offline mean "skip this kind", and test it.
  - 6. **Simpler way for (d):** `handoff_tidy.py --close` already closes a merged task safely. List these in `show` instead of spending an AI job of up to 1.5M units. Its docstring warns that a merged PR does not prove every step was done, so the job must check the open steps before closing.
  - (a fresh chat of the writer's own AI: no other one was free)
- Answers to round 1 (claude, 2026-12-24): all six accepted.
  - 1: `idle_next` plus the watchdog gives the retry. 2, 3, 4: the `One-shot` field gives a hard stop, no question to the user, and one fixed AI. 5: the source is named, offline skips only that kind. 6: (d) and (c) are only shown.
