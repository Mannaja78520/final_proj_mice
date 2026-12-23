# Know what every task costs in tokens, and act on it

Status: doing
Tier: hard
Kind: project
Branch: claude/token-budget-1224
Owner: claude
Updated: 2026-12-24 00:33 +0700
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
2. `token_budget.py` (new, no side effects except its state): new / re-read / output for each AI, one number for comparing ("units" = new + 5 x output + 0.1 x re-read; the price ratio of the big vendors, an estimate), limit by tier = 75th percentile of earlier tasks of that tier x 1.5, with at least 3 tasks, kept between half and four times the start value from the config; share of the task file that is ticked off.
3. `completion.py`: check a running job every 2 minutes. Over the limit:
   - nearly finished (70 % ticked off or a pull request is open) and the work changed since the last look: half a limit more, as often as needed;
   - changed but not near: stop, save, back to the queue with a new limit; the next start is a fresh chat, which also drops the re-read text;
   - nothing changed: stop, save, stronger tier or another AI (the way that exists for loops).
   The same question is asked when a round ends by itself. Usage is recorded for stopped rounds too; today a stopped round is lost.
4. `ai_watch.py tokens [task]`: a table for people.
5. Checks with deliberate failures for each of the three ways, in `check_token_budget.py`; `check_run_usage.py` for the new field.

Could go wrong: Gemini tells its tokens only at the end of a round, so its limit works between rounds, not inside one; "unreported" rounds are shown as unknown and never guessed; a task that only grows its notes looks as if it moves (the loop check still stops talk without file changes); folding the same big task again and again (after 3 folds the event and the board say "split it").

## Doing now
Files: `tools/limitwatch/token_budget.py`, `tools/limitwatch/completion.py`, `tools/limitwatch/jobs.py`, `tools/ai_watch.py`, `config/ai_agents.json`, `qc/checks/check_token_budget.py`, `qc/checks/check_run_usage.py`, `docs/systems.json` and `docs/systems/`, `docs/changelog/`.

## Acceptance
- [ ] The three ways are proven in the check, and the check is red when the limit is taken out
- [ ] The table shows the real tasks of this PC
- [ ] Independent review by another AI
- [ ] Merged

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `tools/limitwatch/token_budget.py` | new module | doing | not run | uncommitted |
| `tools/limitwatch/completion.py` | limit step, record stopped rounds | doing | not run | uncommitted |
| `tools/limitwatch/jobs.py` | cache write field | doing | not run | uncommitted |
| `tools/ai_watch.py` | tokens command | doing | not run | uncommitted |
| `config/ai_agents.json` | start values | doing | not run | uncommitted |
| `qc/checks/check_token_budget.py` | new check | doing | not run | uncommitted |
| `qc/checks/check_run_usage.py` | cache write | doing | not run | uncommitted |
