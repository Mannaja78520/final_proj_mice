# AI Watch writes down by itself what worked and what did not

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 07:20 +0700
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
2. "worked" only where delivery is verified: the merged case in `_follow_merge` and the two AUTO_DONE cases in `_check_ended`. Evidence is the branch and its commit. Units are those since this task's last record. If `release --done` already wrote the success, no second record: it only gets its tokens.
3. "failed" only where the approach itself went nowhere: LOOP in `_check_running` and "over its token limit and nothing changed" in `_check_ended`. (Changed after review: SAME_ERROR and `_give_up` removed.)
4. Never recorded: usage limits, a provider switched off, transient network errors, a stall, a pause, a fold into the queue. They say nothing about the approach.
5. The way is always the task title. A way that a worker reported itself stays its own lesson. (Changed after review.)
6. `tools/worked.py`: a failed record keeps the file versions the attempt STARTED from (merge base), not those of its unmerged branch. Otherwise every other branch sees "may be old" at once.
7. No files on the branch: no record, since it could never match anything.
8. Tests in `qc/checks/check_worked.py` with the throwaway repo of `check_ai_completion.World`: each case of 2 and 3 writes exactly one record, each case of 4 writes none, a broken store does not stop the watcher, and nothing is written to the real store.

Risk: a wrong "failed" would steer later work away from a good way. So only the four cases in step 3 count and the text says it is not a ban.
Undo: remove the calls to `note`; the records stay readable.

## Plan review
- Round 1, claude: CHANGES
  - 1. **Step 5 can record a false lesson.** Rules 23/32 of `AI_RULES.md` tell workers to use `--way` and `--failed-way`. After `yield --failed-way X`, the task's earlier way is X, the approach that failed. A later merge would then record "X worked". Reuse a way only from an earlier "worked" record or from the watcher's own records, never from a worker's failed one.
  - 2. **One success is counted twice.** `release --done` already records "worked" (`tools/handoff.py:473`), with the PR field or short HEAD as evidence. Step 2 adds "branch and its commit". `record()` drops a duplicate only when the evidence is identical (`tools/worked.py:153`), so trust rises twice. Skip or merge when this task already has a "worked" record for this delivery, and test `release --done` followed by AUTO_DONE.
  - 3. **Units are inflated.** `group()` adds up the units of every record (`tools/worked.py:206`), but step 2 writes the task total each time. A failure at 3M and a success at 5M total show as 8M. Write only the units since this task's last record. Read them before `new_budget` / `budget_done` move `since`.
  - 4. **`_give_up` breaks step 4.** STALL calls `_again(worked=False)`, which adds strikes, so stalls or empty rounds alone can reach `_give_up` (`completion.py:593`, `706-715`) and be saved as "failed". Record there only if a strike had real approach evidence, and only after the paused/other-owner return at line 741.
  - 5. **One event can write two failures.** SAME_ERROR or LOOP goes to `_again`, which can reach `_give_up` in the same pass. The plan needs one record per attempt, or the "exactly one record" test cannot hold there.
  - 6. **SAME_ERROR is not proof of a bad approach.** `classify()` returns "error" for every nonzero exit that matches no limit or transient pattern (`failover.py:59-66`). A CLI login fault, bad flag or missing model, twice, would blame the task's files. Require a code change in that round, and test a CLI-fault case that writes nothing.
  - 7. **The step 8 tests can pass while proving nothing.** In `World`, `ack` changes no file and `work` changes only `handoff/`, which `SHARED` removes. Step 7 then writes no record in any case. Every "writes none" case needs a committed code file on the branch, plus a control that does write.
  - (a fresh chat of the writer's own AI: no other one was free)
- Answers to round 1 (claude, 2026-12-24): all seven were right.
  - 1: the way is never taken from an earlier record.
  - 2: a "worked" after a "worked" of the same task writes no second record; `worked.add_units` fills in its cost. Tested.
  - 3: units count from the task's last record, read before the token count is reset. Tested with a failure and a merge.
  - 4 and 5: `_give_up` writes nothing. Every real failure before it already has its own record.
  - 6: SAME_ERROR writes nothing. Its text is the last error line of the CLI, which says nothing about the approach.
  - 7: every "writes nothing" case has a committed code file on its branch, and the other cases are the control.
- Extra guard found while building: a folder that now holds another branch is not read as this job's work.
- Round 2, gemini: CHANGES
  - 1. **Deleted task file breaks step 5 & splits lessons:** `note()` reads `# title` from disk or `job.get("title") or name` ([completion.py](`tools/limitwatch/completion.py#L524-L526`)), but `job["title"]` is never set ([lease_dispatch.py](`tools/limitwatch/lease_dispatch.py#L706-L711`), [handoff.py](`tools/handoff.py#L667`)). After `handoff.py done`, merge records slug `name` instead of the title, splitting earlier `failed` (title) and merged `worked` (slug) into two lessons; save `title` at start and test a deleted task whose title != slug.
  - 2. **`told` still double-counts PR repair and drops reopened tasks:** `told = outcome == "worked" and mine and mine[-1]["outcome"] == "worked"` ([completion.py](`tools/limitwatch/completion.py#L518`)). After `release --done`, a `REPAIR_PR` loop appends `failed` so merge sees `told=False` and writes a second `worked`; conversely, a reopened task (`budget_done`, [completion.py](`tools/limitwatch/completion.py#L303`)) hits `told=True`, `add_units` returns `False` (`units is not None`, [worked.py](`tools/worked.py#L185`)), and the new delivery is dropped. Match an unpriced `worked` record from this run instead.
  - 3. **Non-squash git merges record nothing:** when `job_merged` verifies via `branch_merged_in_git` ([lease_dispatch.py](`tools/limitwatch/lease_dispatch.py#L153-L155`)), `HEAD` is an ancestor of `origin/main`, so `worked._base()` returns `HEAD` ([worked.py](`tools/worked.py#L71`)), `branch_files()` diffs `HEAD` to `[]` ([worked.py](`tools/worked.py#L317`)), and `note()` silently returns ([completion.py](`tools/limitwatch/completion.py#L514`)); `check_worked.py`'s `merge()` fakes `_merged_when` and never tests an actual git merge.
  - 4. **Step 6's start-version test proves too little:** `world()` adds `tools/x.py` only on the branch, never on `main` ([check_worked.py](`qc/checks/check_worked.py#L390-L399`)), so `blobs == {"tools/x.py": None}` ([check_worked.py](`qc/checks/check_worked.py#L424`)) passes even if `_base()` is broken. Test a file committed on `main` (v1) and edited on the branch (v2), asserting the failed record keeps v1's blob hash, not v2 or `None`.
  - 5. **Step 8 leaves 6 planned paths untested:** `_watcher` ([check_worked.py](`qc/checks/check_worked.py#L381-L490`)) never exercises either `_check_ended` `AUTO_DONE` branch ([completion.py](`tools/limitwatch/completion.py#L595-L612`)), `_check_running`'s `step == "change"` ([completion.py](`tools/limitwatch/completion.py#L562-L571`), which also calls `new_budget` before `note()`), or step 4's `PROVIDER_OFF`, `transient` error, and `fold`/`BUDGET_QUEUE`.
- Answers to round 2 (claude, 2026-12-24): four were right and are fixed; the third is only half a problem.
  - 1: the title now also comes from git after `handoff.py done` deleted the file. Tested with a title that is not the slug.
  - 2: a success is "already said" when this task has a success without a cost, whatever came after it. A second delivery of a reopened task is its own success. The cost now counts from the last moment that was counted, so nothing counts twice. All three tested. Left: a task whose AI never reports tokens and that is reopened later gets no second success.
  - 3: a success that `release --done` wrote now gets its cost without looking at the files. Without it a real merge commit still writes nothing. This repo only squash-merges, so no more code for that.
  - 4: tested with a file that main has in another version.
  - 5: tested: both ends in `_check_ended`, a running round over its limit, an AI switched off, a network fault, a fold.
- Answers to the code reading (gemini, 2026-12-24, CHANGES, two real bugs, both fixed):
  - An old success without a cost hid the next delivery of a reopened task. AI Watch now keeps when each delivery began; only a success written after that counts as "already said". This also closes what round 2 left open (an AI that never reports tokens).
  - A repair after `release --done` changed the files, but the record kept the old versions and time. `worked.confirm` now writes the time, versions and cost of the merge.
  - Left: a person's `release --done` followed by an AI Watch repair of the same delivery is written as two successes.
- Answers to the second code reading (gemini, 2026-12-24, CHANGES, three real gaps):
  - A worker sent by hand that finished before AI Watch woke up: the delivery now begins when the worker started. Fixed and tested.
  - A task that somebody else finished while the job waited: the delivery ends there. Fixed and tested. Left: a job that ended as blocked or paused, finished by a person in a chat, and later opened again under the same name counts as one success. Rare, and it loses one count, not a lesson.
  - A repair in another file: the lesson now also names the files changed after `release --done`. Fixed and tested.
- Answers to the third code reading (gemini, 2026-12-24, CHANGES, two real gaps in the "somebody else finished it" fix):
  - Our rounds are only a part of such a task's cost, so they are no longer history for the token limit. Fixed and tested.
  - The delivery also ends when the task file was already deleted. Fixed and tested.
Plan decision: claude - the plan stands, with the round 2 fixes above; every case in steps 2 to 7 has its own test

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| tools/limitwatch/completion.py | note() at merge, loop and over-limit | modified | check_worked 92, check_ai_completion 73, check_token_budget 38 | this branch |
| tools/worked.py | confirm (was add_units); failed tries keep the start versions | modified | check_worked 92 | this branch |
| qc/checks/check_worked.py | 29 watcher cases | modified | self | this branch |
| docs/changelog/entries/2026-12-24-worked-watch.md | entry | new | changelog build | this branch |

## Next
1. `--changed` QC. 2. The same reader looks at the last two fixes. 3. PR.
