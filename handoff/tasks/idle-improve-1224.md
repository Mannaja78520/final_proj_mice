# One small improvement a day, by itself, when nobody needs the AIs

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 10:14 +0700
Branch: claude/idle-improve-1224
Last commit:
Plan: claude 2026-12-24
Tier: hard
Kind: project
Queue:
Queue-reason:
After:

## Goal
Once a day, when no AI work is waiting, AI Watch starts one small job that fixes one thing with real evidence behind it. It stays inside a token limit and goes through the normal PR and QC.

## Requirements and decisions
- User 2026-12-23 23:14 and 23:28: improve the system in idle time; do not ask which one, handle it in the back, but limit the tokens.
- User 2026-12-23 23:30: agreed that it is once a day, with a token limit, by normal PR and QC.
- Standing rule (user 2026-12-21): do not activate the old idle backlog. So a job may only come from fresh evidence, never from an old task file.
- Standing rule (user 2026-10-29): AI Watch never starts at logon and must not cost heat while gaming.

## Plan
1. `tools/idle_improve.py`, standard library only.
   - `candidates(root, now)` has two kinds, no AI used: (a) ways that failed twice or more in the last 14 days and never worked since (`tools/worked.py`, local file); (b) `Not run:` lines in the bodies of PRs merged in the last 7 days (`gh pr list --json body`, one call per try), and only a line that names something a PC can run: a `check_...`, a `tools/...` or a `qc/...` command. "nothing", "GitHub runs full QC", robot, lab, camera and person lines never match.
   - `pick(candidates, history)` takes the first one that was not tried in the last 14 days, a before b. None = no job.
   - `make_task(candidate, agent)` makes a worktree and branch from fetched origin/main and one task file: Tier normal, Kind project, `Queue: auto`, `One-shot: <agent> <units> <minutes>`, the evidence and one acceptance check.
2. When it runs. One file `idle_next` in the watcher's output folder; its time = "do not try before". The watcher calls `idle_improve.run()` when it is about to stop because nothing is left. `tools/rc_watchdog.ps1` calls `python tools/idle_improve.py run` when `idle_next` is in the past (its OFF check and running check stay first). That command does every check of step 3 itself, and starts the watcher only after it made a job, so a "no" costs one short command and no running watcher. After a job, or with no candidate: 20 hours. After any other "no": 1 hour. No file = the watcher has never stopped by itself, so the watchdog does nothing.
3. It says no when: the switch is off (`config/ai_watch.json` `idle_improve.enabled`); `idle_next` is in the future; GitHub or the board cannot be read; the last job still runs or its PR is open and not older than 3 days (a job that ended as `Waiting-for: idle run` counts as ended, its draft PR stays for the user); a full-screen game or presentation runs; no enabled AI has 40% of its 5-hour window AND a known weekly surplus of 0 or more (`limitwatch/share.py`; unknown = no).
4. `One-shot: <agent> <units> <minutes>` is one new task field that the watcher obeys (`config/handoff_fields.json`; the code is in `tools/limitwatch/one_shot.py`; checked by check_idle_improve):
   - `lease_dispatch.auto_dispatch` gives the task to that agent only. No failover to another AI.
   - `<units>` = `config/ai_watch.json` `idle_improve.max_units`, 600000 (the normal start is 1.5M). `idle_improve.max_minutes`, 40, stops a round too: Gemini writes its tokens only when a round ends, so the clock is the stop for a round that does not report.
   - `completion.py`: the limit is that number, not the history. Over it, moving or not, and at any other point where it would fold, change approach, go up a tier or hand over: the work is saved on its branch, `Queue` is emptied, `Status: blocked`, `Waiting-for: idle run` (never `person`), and the result goes to the worked/not-worked memory. It never asks the user and never starts again by itself.
5. Limits written in the task file: one coherent change; no rule files, guards, secrets, friend repos, hardware, experiment or thesis data; no deletes.
6. `python tools/idle_improve.py show` prints what it would pick or why it says no. It starts nothing. (Dropped while building: a list of unclosed merged tasks and old promo dates; `handoff.py tidy` already shows the first.)
7. `qc/checks/check_idle_improve.py`: every "no" of step 3 by its own case; no at the stop and yes one hour later makes the job; two tries in one day make one job; unknown surplus = no; offline = no and no watcher left running (tested through the command and through `cmd_run`); a stopped job of yesterday does not block today; `Not run: nothing` and a lab line are skipped; a round that reports no tokens ends at the clock; an old task file never becomes a job; the wrong AI never gets a one-shot task; over the limit with and without progress both end saved, blocked, not waiting for a person, not queued; a crash in `candidates` never keeps the watcher alive.

Risks: a job nobody wants (small, one open at most); quota gone when the user needs it (step 3); two workers in the same file (only when no task is live or queued).
What can go: no web page and no setting in the app. Closing merged tasks and promo dates are only shown, not made into AI jobs.

## Doing now
- `tools/limitwatch/one_shot.py`: new; the one-AI, one-limit rules live here so `completion.py` stays small. Checked by check_idle_improve.
- `config/handoff_fields.json`: the `One-shot` field and the `idle run` value have to be allowed there. Checked by check_handoff_fields.
- `tools/limitwatch/watcher.py`: one line in `has_active_work()`, so an idle job that is done no longer keeps AI Watch on (Gemini reading 2). Checked by check_idle_improve, block "nothing-to-do".

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| tools/idle_improve.py | new: finds the evidence, decides, makes the task | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| tools/limitwatch/one_shot.py | new: one AI, one limit, ends without asking | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| tools/limitwatch/completion.py | asks one_shot before folding or handing over | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| tools/limitwatch/lease_dispatch.py | gives the task to its own AI only | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| tools/limitwatch/watcher.py | a done idle job is not active work | done | check_idle_improve 71/71 | this branch |
| tools/ai_watch.py | tries one job before it stops by itself | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| tools/rc_watchdog.ps1 | tries again when idle_next has passed | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| config/ai_watch.json | idle_improve limits | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| config/handoff_fields.json | One-shot field, `idle run` | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| qc/checks/check_idle_improve.py | new check | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| qc/checks/check_rc_watchdog.py | one line for the new start | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |
| docs/systems.json | owns the new files | done | check_idle_improve 57/57, check_rc_watchdog 43/43; --changed QC PASS 1442/0 | this branch |

## Facts found
- `tools/ai_watch.py` cmd_run: the stop is at `auto_stop_when_idle and not w.has_active_work()`.
- `tools/limitwatch/token_budget.py` decide(): go, extend, fold, change; `max_folds` is one number for all tasks today.

- Gemini reading 2 (2026-12-24): a job that finds nothing to do ended in the state but stayed `Queue: auto`, so it was sent a second time. Fixed: `one_shot.found_nothing()` takes it out of the queue, `one_shot.finished()` skips an old copy.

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
- Round 2, claude: CHANGES
  - 1. **Step 3 and 4 lock each other.** A job over its limit ends as `Status: blocked` and nobody is asked. Step 3 says no while "the last job's task or PR is still open". A blocked task never counts as done, so the first failed job stops the feature forever. Say that blocked + `Waiting-for: idle run` counts as ended, decide what happens to its open PR, and test that the next day's job starts.
  - 2. **The token limit has no number.** Step 4 says "the limit is that number", but the plan names no value and no config key. The tier default is 1.5M units for `normal` (`config/ai_agents.json:445-452`). The user asked for a limit, so write the number and where it lives.
  - 3. **The hard stop does not work while Gemini runs.** `gemini_dispatch.py:107,162` writes token counts only after the round ends, so `budget_step` counts the running round as 0 (`completion.py:279-295`). One round can pass the limit by any amount. Pin only an AI that reports live, or add a time limit per round, and test an "unreported" round.
  - 4. **Step 1 (b) picks lines that are not evidence.** `Not run: nothing, all of it was run` is the text the template and `tools/pr_body.py:75` tell people to write. The filter drops only robot, lab, camera and person lines, so this line becomes a job. Drop "nothing" and "GitHub runs full QC" lines too, and test both.
  - 5. **Offline, the new watchdog start keeps AI Watch on.** With GitHub unread, `has_active_work()` returns True (`watcher.py:131-133`). So `start --if-work` launches the watcher (`ai_watch.py:260`), and it cannot auto-stop until GitHub answers (`:212`). The step 3 checks, including the game check, never run. This breaks the "no heat while gaming" rule. Check `idle_next` and the game before that, and do not start for an unread board when only `idle_next` is due.
  - 6. **The "offline still gives kind (a)" test proves too little.** For the same reason, neither hook in step 2 is reached offline, and `auto_dispatch` skips too (`lease_dispatch.py:855`). Test through `cmd_start` and `cmd_run`, not only `candidates()`, or drop the offline promise.
  - (a fresh chat of the writer's own AI: no other one was free)
- Answers to round 2 (claude, 2026-12-24): all six accepted and in the plan above: a stopped job counts as ended, the limit is a number in the config, a clock for rounds that do not report, only runnable `Not run:` lines, a separate command for the watchdog, and offline is now a plain "no".
Plan decision: claude - build the plan as it stands after round 2; every point of both rounds is accepted and has its own test in step 7.
