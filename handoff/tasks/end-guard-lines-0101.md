# The end-of-turn reminder reads a message with a special line break as one message

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: escalate
ETA: unknown
Left: Regression proof and changed QC, then draft PR, independent review, GitHub QC and merge
ETA-why: The named process exited; another QC run is active. Similar changed QC took 26 minutes, and the independent reviewer and GitHub run times are unknown.
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270102001623
Lease-until: 2027-01-02 02:03 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 00:23 +0700
Branch: claude/end-guard-lines-0101
Last commit: 364699a6
Plan: -

## Goal
`tools/end_guard.py` `_turn_text` must find the newest user message also when that message has U+2028, U+2029 or U+0085 inside. Today `str.splitlines()` cuts the row there, the row is no JSON any more, and the work of an older turn is reported. User 2027-01-01: the model on this PC takes small jobs; this is its first job of the continuous queue.

## Requirements and decisions
- 2027-01-01, user in chat: the model on this PC takes small jobs; each code job has a check that is red first, and a stronger AI reads the diff.
- 2027-01-02, user in chat: treat delivery as hard. Open a draft PR with `auto-merge`; AI Watch owns independent review and marks it ready. Verify both GitHub QC jobs and the merge.

## Doing now
1. Rerun `python qc/run_qc.py --changed --quiet` with Windows temporary storage outside `.staging`, using QC's normal lock.
2. Open the draft PR and track independent review, CI and merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fb472e1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built | modified | built by tools/changelog.py | 18c13d41 |
| `docs/changelog/entries/2027-01-01-end-guard-lines-0101.md` | change log entry | added | read | 18c13d41 |
| `qc/checks/check_end_guard.py` | message with special line breaks | modified | sabotage caught 1/1 and green after restoring the fix | 1a4f53d2 |
| `tools/end_guard.py` | rows cut only at a new line | modified | check_end_guard 22 passed, rerun green after sabotage | 18c13d41 |

## Facts found
- JSON rows may hold U+2028, U+2029 and U+0085 unescaped; `str.splitlines()` cuts there.
- On resume, fetched `origin/main` (`fb472e1c`) is an ancestor of `HEAD` (`364699a6472c`), which matches the remote task branch. No reconcile commit is needed.
- The eight web files listed by status are byte-for-byte equal to `HEAD` on resume. They have no content diff and do not add web scope.
- PIDs `46448` and `40180` ended; a separate process `40304` then started `python qc/run_qc.py --changed --quiet` (parent `47416`, source tree unknown).
- PID `40304` no longer exists. PID `33104` was running `python qc/run_qc.py --quiet --no-build check_worked`; no result from that run is attributed to this task.
- Similar changed QC took 26 minutes; GitHub CI duration is unknown.

## Done
- Written by the local model in 203 s (8 turns), diff read by claude: correct, smallest change.
- Lease returned `CONTINUE`; read the AI Watch brief. Generated AI rules match their sources. Reviewed the five-file branch diff and confirmed the regression asserts exclusion of the older turn for each of the three separators.
- PID `33104` exited. The sabotage run caught the old parser and passed again with the fix restored (1/1 caught, 193 s including the external wait).
- First changed QC selected 25 checks, with 1,140 assertions passing and four failing in `check_gemini_guard` (361.5 s). `check_end_guard` ran in 9.9 s. Original output: `.local/ai-scratch/wait_for_q7nn7ynp.log`.
- The four failures concern parent rule contents, propagation, following main and resolving a linked worktree. The fixture landed under the worker's `.staging/.../.local/ai-scratch`, and `gemini_guard.main_root()` explicitly strips `/.staging/…`. Rerun with Windows temp to verify whether that placement accounts for all four failures.

## Next
1. Rerun changed QC with Windows temp outside `.staging`, then open the draft and follow AI Watch review, CI and merge.

## Blocked
- Draft creation awaits green changed QC.

## Tried
- Tried 2027-01-02 00:16:23 codex (simple): a round of work by the program - failed: over its token limit and nothing changed: 527k of 500k units (start value), nothing ticked off
- Stronger 2027-01-02 00:23:13 codex (hard): codex works on it now, model gpt-6.2-sol, effort high
