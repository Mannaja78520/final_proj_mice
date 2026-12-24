# A task queued from the main folder gets its own branch

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:57 +0700
Branch: claude/queue-own-branch-1224
Last commit: -
Plan: -

## Goal
A task that a person or an AI writes in the main folder and queues must start by itself.

## Requirements and decisions
- 2026-12-24 (man, project thread): finish all unfinished work, test everything, let the AIs carry on by themselves.
- 2026-12-24 20:05 (AI Watch log): `SKIP_MAIN web-jump-rest-1224: refusing to run job on main`. The guard is right and stays.

## Doing now
Plan (one code file and its check):
1. `tools/handoff.py`: `queue`, and `send` when no AI is free, write `Branch: claude/<task>` (the same name rule as `split`) when the task says main and never started. When that branch already exists it refuses, because the work may belong to somebody.
2. `tools/handoff.py`: `send` (also `--dry-run`, and before it orders work for later) refuses when the only folder it found is on main. Before, it could start an AI there.
3. `tools/handoff.py`: `split` (the parent) and `yield` name the branch the same way; giving work back never fails.
4. `qc/checks/check_handoff_live.py` (its test task gets a real branch), `qc/checks/check_ai_failover.py` and `qc/checks/check_handoff_split.py`: 25 new assertions with real git folders.
`new` keeps writing `Branch: main`, because the person may still take the task into a worktree of their own.
Risk: a task that a person works on by hand on another branch, but whose file still says main, gets a new branch when it is queued. Only never-started tasks (no owner, no commit) are changed.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/handoff.py` | own branch at queue, send, split and yield; no start on main | done | check_ai_failover 106, check_handoff_split 19, check_handoff_lease 21, 0 failed | this branch |
| `qc/checks/check_ai_failover.py` | 19 new assertions | done | check_ai_failover 106, 0 failed | this branch |
| `qc/checks/check_handoff_live.py` | its started task has a real branch | done | check_handoff_live 51, 0 failed | this branch |
| `qc/checks/check_handoff_split.py` | four new assertions | done | check_handoff_split 19, 0 failed | this branch |
| `docs/changelog/entries/2026-12-24-queue-own-branch.md` | change log | done | changelog build | this branch |

## Next
PC switched off 2026-12-24 21:00 (man left the lab). Code is finished; Gemini read the last diff: APPROVE (2026-12-24 20:52).
Not run yet: `python qc/run_qc.py --changed --quiet` after the last fix (it was waiting for the QC lock; the run before that fix was 1591/0, and the four changed checks pass alone). Then PR, merge, close this task.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - `tools/handoff.py` (`_send`): guarding with `is_protected_branch(handoff_fields.current_branch(ROOT))` instead of checking `task.branch` / resolved worktree lets `send` from another task's linked worktree commit and launch a `Branch: main` task (from `main`) onto that other task's branch; `not a.dry_run` also lets `send --dry-run` report `chosen` for a task real `send` refuses.
  - `tools/handoff.py` (`_own_branch`): `branch_known(ROOT, branch)` only inspects local refs without fetching `origin`, so an unfetched `origin/claude/<task>` pushed from another PC is missed; on AI Watch's next `do_fetch=True` tick, `main`'s newer `Updated` copy wins `resolve_copy` and `_queued_copy` overwrites and claims that existing branch.
  - `tools/handoff.py` (missed callers): `split_cmd` (parent task) and `yield_cmd` (after `L.release`) both write `Queue: auto` without calling `_own_branch`, so tasks created in the main folder still stall on `SKIP_MAIN` after `split` or `yield`.
  - `tools/handoff.py` (`cmd_queue` + `_own_branch`): when a `Branch: main` task is not `_never_started` (has `Owner` or `Last commit`), `cmd_queue` silently writes `Queue: auto` while keeping `Branch: main`, where AI Watch will `SKIP_MAIN` forever; refuse and ask for the real branch instead.
  - `tools/handoff.py` (`_send`): a never-started `Branch: main` project task behaves asymmetrically—when no AI is free `_send` assigns `claude/<task>` and queues it, but when an AI is free it refuses.
  - `qc/checks/check_ai_failover.py`: the 5 new assertions do not test the no-free-AI `send` fallback (the second `_own_branch` caller), an already-started `Branch: main` task (`Owner` or `Last commit` set), or `send` run from a non-main worktree.

Plan decision: claude - all six points checked in the code. Five are taken: send refuses by the branch the task names (also with --dry-run and from another task folder), queue asks origin whether the branch exists, split and yield name a branch too, started work on main is refused with a clear message, and each case has a test. Not taken: send does not start a main-folder task by itself when an AI is free; it says which queue command to run, so the task file is never changed under a half-made start.
- Round 2, gemini: CHANGES
  - [handoff.py](tools/handoff.py#L579-L592) & [#L665-L667](tools/handoff.py#L665-L667): `_send` still commits, pushes to `origin/main`, and launches on `main` when `work == ROOT` (on `main`) and `task.branch` is an uncreated non-protected branch (unqueued or `Last commit` set, so `first` is `None` and `_resolve_task_target` returns `None`); also guard `is_protected_branch(handoff_fields.current_branch(work))` when `not first`, and drop `not a.dry_run` so `Branch: -` on `main` does not pass `--dry-run`.
  - [handoff.py](tools/handoff.py#L649-L658) & [completion.py](tools/limitwatch/completion.py#L427-L440): `if held:` runs before the `main` guard, queueing a `completion.request` with `cwd=main_repo, branch="main"`; `_take_when_free` -> `_start_next` -> `_dispatch_task` skips `_resolve_task_target` and launches on `main` once the owner stops.
  - [handoff.py](tools/handoff.py#L170-L177) & [handoff_lease.py](tools/handoff_lease.py#L80): `Task.branch` maps blank/`<...>` `Branch:` to `"main"`, so `named = task.branch.strip(" -")` is `"main"` (breaking the task-worktree fallback for blank `Branch:`), while `Branch: -` gives `named == ""` so started work on `main` returns `"-"` instead of refusing and hits `SKIP_MAIN` forever ([worktrees.py](tools/limitwatch/worktrees.py#L13)); inspect raw `task.f.get("Branch", "")` instead.
  - [handoff.py](tools/handoff.py#L730-L738): `split_cmd` runs architect-tier `planner.plan()` (and exits on `--dry-run`) before `_own_branch`, wasting an AI plan on tasks `_own_branch` refuses and letting `--dry-run` succeed where real `split` fails.
  - [handoff.py](tools/handoff.py#L743-L746) & [handoff_live.py](tools/handoff_live.py#L465-L469): `split_cmd` writes `Queue: auto` and `Branch` without updating `Updated`; if the parent file was already committed on `origin/main` with `Queue: ""`, `resolve_copy` flags a same-timestamp conflict and AI Watch skips it forever.
  - [check_ai_failover.py](qc/checks/check_ai_failover.py#L700-L785) & [check_handoff_split.py](qc/checks/check_handoff_split.py#L114-L129): missing tests for `send` on an unqueued non-existent branch or held `Branch: main` task from `main`, blank/`-` `Branch:` in `_own_branch`, `split` refusing before `planner.plan`, and `split` on a parent committed on `origin/main`.

Plan decision: claude - all six points of round 2 checked in the code and taken: send checks the folder it would really use, before it orders work for later and with --dry-run too; an empty or "-" Branch line is read as no name; split refuses before it asks an AI and gives the parent a new Updated time; each case has a test.
