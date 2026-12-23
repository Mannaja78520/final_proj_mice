# AI Watch writes down by itself what worked and what did not

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 05:09 +0700
Branch: claude/worked-watch-1224
Last commit:
Plan: claude 2026-12-24
Tier: hard
Kind: rules
After: worked-memory-1224

## Goal
tools/worked.py holds what was tried on which files. Today only a person or an AI that runs handoff.py adds to it. AI Watch sees the real end of every managed job, so it adds the record itself.

## Requirements and decisions
- User 2026-12-23 23:28: the memory of what worked must be smarter and capture by itself from real results. Agreed form: evidence and tokens spent, trust goes up and down, "may be old" when that code changed, never a ban.
- User 2026-12-23 22:32: it must not make silly mistakes; prove each part with deliberate failures.

## Plan
1. `tools/limitwatch/completion.py`: one helper `note(name, job, outcome, why, evidence)` that calls `worked.record` with the job's worktree, files changed on its branch, agent, last error and token units. Any fault in it becomes one event line; the watcher never stops for it.
2. "worked" only where delivery is verified: the merged case in `_follow_merge` and the two AUTO_DONE cases in `_check_ended`. Evidence is the branch and its commit. Units are the total of that task.
3. "failed" only with evidence that the approach did not work: LOOP in `_check_running`, SAME_ERROR and "over its token limit and nothing changed" in `_check_ended`, and `_give_up`.
4. Never recorded: usage limits, a provider switched off, transient network errors, a stall, a pause, a fold into the queue. They say nothing about the approach.
5. The way is that of an earlier record of the same task when there is one, else the task title. So failures and the later success of one task become one lesson with both counts.
6. `tools/worked.py`: a failed record keeps the file versions the attempt STARTED from (merge base), not those of its unmerged branch. Otherwise every other branch sees "may be old" at once.
7. No files on the branch: no record, since it could never match anything.
8. Tests in `qc/checks/check_worked.py` with the throwaway repo of `check_ai_completion.World`: each case of 2 and 3 writes exactly one record, each case of 4 writes none, a broken store does not stop the watcher, and nothing is written to the real store.

Risk: a wrong "failed" would steer later work away from a good way. So only the four cases in step 3 count and the text says it is not a ban.
Undo: remove the calls to `note`; the records stay readable.

## Plan review
