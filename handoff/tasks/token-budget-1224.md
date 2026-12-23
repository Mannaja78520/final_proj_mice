# Know what every task costs in tokens, and act on it

Status: doing
Tier: hard
Kind: project
Branch: claude/token-budget-1224
Owner: claude
Updated: 2026-12-24 00:41 +0700
Last commit:
Plan:

## Goal
AI Watch counts the tokens of every task it runs, for every AI, over all rounds. Each task has a limit. At the limit the work is saved first. Then: nearly finished goes on until it is finished, far but moving goes back to the queue, not moving gets another approach. A person can see used, limit and an estimate for each task.

## Requirements and decisions
- man, 2026-12-23 23:28: count the tokens of every task and every AI for real, limit them, and use the number to say whether a task is easy or has a lot left.
- man, 2026-12-23 23:34: at the limit put the task in the queue, "or dynamic: see if it is nearly finished; if not, fold it and continue later; if it is near, go on until finished". Save first. New and re-read tokens are counted apart. Rough start values are fine until there is history.
- Not here (next pull request): promotions such as double quota, and choosing the AI by what is left until its reset.

## Plan
1. `jobs.py`: Claude counts text it wrote to the cache as re-read. It is new text, so report it in its own field. The old fields stay as they are, so old rows and other readers keep working.
2. `token_budget.py` (new, no side effects except its state): new / re-read / output for each AI, one number for comparing ("units" = new + 5 x output + 0.1 x re-read; the price ratio of the big vendors, an estimate), limit by tier = 75th percentile of earlier tasks of that tier x 1.5, with at least 3 tasks, kept between half and four times the start value from the config; share of the check boxes in the task file that is ticked. Only finished tasks count as history.
3. `completion.py`: check a running job every 2 minutes. Over the limit:
   - nearly finished (70 % ticked off or a pull request is open) and something changed during the last half limit: half a limit more, as often as needed;
   - changed but not near: stop, save, back to the queue with a new limit; the next start is a fresh chat, which also drops the re-read text;
   - nothing changed: stop, save, stronger tier or another AI (the way that exists for loops).
   The same question is asked when a round ends by itself. Usage is recorded for stopped rounds too; today a stopped round is lost.
4. `ai_watch.py tokens [task]`: a table for people.
5. Checks with deliberate failures for each of the three ways, in `check_token_budget.py`; `check_run_usage.py` for the new field.

Could go wrong: Gemini tells its tokens only at the end of a round, so its limit works between rounds, not inside one; "unreported" rounds are shown as unknown and never guessed; a task that only grows its notes (notes alone do not count as moving: only other files or a ticked box do); folding the same big task again and again (the third stop sets it to blocked and asks a person to split it).

## Doing now
Files: `tools/limitwatch/token_budget.py`, `tools/limitwatch/completion.py`, `tools/limitwatch/jobs.py`, `tools/limitwatch/lease_dispatch.py`, `tools/ai_watch.py`, `config/ai_agents.json`, `qc/checks/check_token_budget.py`, `qc/checks/check_run_usage.py`, `docs/systems.json` and `docs/systems/`, `docs/changelog/`.

## Acceptance
- [x] The three ways are proven in the check, and the check is red when the limit is taken out
- [x] The table shows the real tasks of this PC
- [x] Independent review by another AI (Gemini: code review, 3 findings; plan review, 2 rounds, 11 findings; all fixed)
- [ ] Merged

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `tools/limitwatch/token_budget.py` | new module | done | check_token_budget, check_run_usage | this branch |
| `tools/limitwatch/completion.py` | limit step, record stopped rounds | done | check_token_budget, check_run_usage | this branch |
| `tools/limitwatch/jobs.py` | cache write field | done | check_token_budget, check_run_usage | this branch |
| `tools/limitwatch/lease_dispatch.py` | requeue with or without the queue | done | check_token_budget | this branch |
| `tools/ai_watch.py` | tokens command | done | check_token_budget, check_run_usage | this branch |
| `config/ai_agents.json` | start values | done | check_token_budget, check_run_usage | this branch |
| `qc/checks/check_token_budget.py` | new check | done | check_token_budget, check_run_usage | this branch |
| `qc/checks/check_run_usage.py` | cache write | done | check_token_budget, check_run_usage | this branch |

## Plan review
- Round 1, gemini: CHANGES
  - 1. [token_budget.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/token_budget.py#L87-L93) vs [handoff_fields.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/handoff_fields.py#L90): `done_share()` treats `## File status` `State` starting with `"done"` as complete, but `handoff.py sync` only writes `added|modified|deleted`; every synced file dilutes the checkbox share so near-done tasks miss 70% and fold instead of extending—count checkboxes only.
  - 2. [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L287-L290) + [handoff_live.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/handoff_live.py#L656-L664): at `max_folds` (3), `fold()` still sets `Queue: auto`, so `auto_dispatch` immediately restarts and refolds it forever, and once re-claimed `WORKING NOW` hides `Queue-reason` ("split it"); clear `Queue` and set `Waiting-for: person` at `max_folds`.
  - 3. Plan assumption error ("the loop check still stops talk without file changes"): both `looping()` ([completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L229)) and `budget_step()` ([completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L265)) call `work_signature(include_task=True)`, not `code_signature()` (`:179`), so notes-only edits to `task.md` defeat both checks.
  - 4. [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L16-L24) never imports `token_budget as TB` (`NameError` at `:147`); also `:260` adds `extra` to `cap` before `:273` adds `cap * extend`, compounding 1.5x per extension instead of adding half the base limit.
  - 5. [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L261): `rec.setdefault("work", job.get("start_work"))` keeps round 1's signature across `RESEND` rounds, so a later stalled round crossing the limit still sees `work != rec["work"]` and folds/extends instead of switching approach (`change`).
  - 6. [token_budget.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/token_budget.py#L31) & [L68-L69](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/token_budget.py#L68-L69): `limit()` pools all non-running tasks in `token_usage.jsonl`—including folded/queued, failed, and pre-PR Claude rows lacking `cache_write_tokens` (weighted 0.1x instead of 1x)—biasing tier limits down.
  - 7. Missing tests: add cases in `check_token_budget.py` for `done_share()` on a `handoff.py sync` table, `max_folds` halting auto-dispatch, a `RESEND` round followed by an unchanged over-limit round hitting `change`, and `ai_watch.py tokens`.
- Answer to round 1: all 7 points were right and are fixed, each with a test: only check boxes count, the third stop asks a person, notes alone are not progress, the extension no longer grows on itself, progress is measured over the last half limit, unfinished and old mixed Claude rounds are no history.
- Round 2, gemini: CHANGES
  - 1. [token_budget.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/token_budget.py#L81-L97) & [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L331-L334): `limit()` blacklists `unfinished()` instead of allowlisting finished tasks, so paused/blocked/gave-up tasks ending before 2 min, pre-PR unfinished Codex/Gemini rows, and tasks with `unknown > 0` still count as history; `budget_done()` also skips tasks not yet in `token_budget`, losing their `since` watermark if reopened—always write `{"done": True, "since": ...}` in `budget_done()` and allowlist `done` tasks with `unknown == 0` in `limit()`.
  - 2. [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L273-L277): `rec["unpriced"]` stays `True` when a silent-mid-round AI (Gemini) stops via `PROVIDER_OFF`, `NEAR_LIMIT`, `STALL`, or `LIMIT_HIT` (`:554-583`, `:615-618`) because `budget_step(..., running=False)` never runs; on the next round, `:275` overwrites `moved_at = spent` even with zero edits, making a stalled over-limit round `fold`/`extend` instead of `change`—settle/clear `unpriced` in `_record_round_usage()` or `start_record()`.
  - 3. [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/completion.py#L316-L322) vs [lease_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/lease_dispatch.py#L678-L689): at `max_folds`, `fold()` writes `Status: blocked`, `Waiting-for: person`, and `## Blocked` to `task.md` before `_requeue_task()` checks whether another owner holds the lease; run `_requeue_task()` first and only write the blocked fields/section when it returns `True`.
  - 4. Missing tests ([check_token_budget.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/qc/checks/check_token_budget.py#L53-L83), [check_run_usage.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/qc/checks/check_run_usage.py#L24-L36)): `ai_watch.py tokens` ([ai_watch.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/ai_watch.py#L340-L347)) is still untested (`:53` only calls `TB.table()`), and there are no tests for non-compounding `extend` + stalling into `change`, open-PR `near`, or live/stopped assistant-only `cache_write_tokens` ([jobs.py](file:///E:/final_proj/MICE/mice_system/.staging/token-budget-1224/tools/limitwatch/jobs.py#L141-L149)).
- Answer to round 2: all 4 points were right and are fixed, each with a test: only tasks seen finished and without a silent round are history; the end of a round settles its cost whatever ended it; the lease is asked before a task is set to blocked; the `tokens` command, the single extension, the open pull request and a cut off Claude round are tested.
