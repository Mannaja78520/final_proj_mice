# Program writes task-file headers and file table; short board

Owner: claude:autohdr-1211
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA37Jj9Dqum9C2qpVzK7Af7WV
Lease-until: 2026-12-11 01:47 +0700
Status: doing
Updated: 2026-12-11 01:11 +0700
Branch: claude/auto-headers-1211
Last commit: 26082729
Plan: -

## Goal
User 2026-12-11: everything repetitive or format-bound is written by a program, not an AI. AI writes only free text in marked places. (1) program owns header fields and File status rows + validator; (2) `board --brief`, at most 5 lines. PR is ready with label auto-merge (allowed later the same day).

## Doing now
Opening the pull request (ready, label auto-merge), then stop.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c5b77962

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/handoff_fields.json` | field list, status values, table columns, schema 1 | added | check_handoff_fields | 56318699 |
| `docs/CHANGELOG.md` | record / generated | modified | --changed 680 passed | 3df0708a |
| `docs/changelog/entries/2026-12-11-auto-headers.md` | record / generated | added | --changed 680 passed | 56318699 |
| `docs/experiments/experiment-records.md` | record / generated | modified | --changed 680 passed | 3df0708a |
| `docs/systems.json` | record / generated | modified | --changed 680 passed | 3df0708a |
| `docs/systems/agents.md` | record / generated | modified | --changed 680 passed | 3df0708a |
| `docs/systems/motion-smooth.md` | record / generated | modified | --changed 680 passed | 3df0708a |
| `docs/systems/qc.md` | record / generated | modified | --changed 680 passed | 3df0708a |
| `handoff/TEMPLATE.md` | two comments marking program-written parts | modified | check_handoff_first | 3df0708a |
| `qc/checks/check_handoff_fields.py` | new check with temp git repo and fake board data | added | --changed 680 passed | 56318699 |
| `tools/handoff.py` | sync, renew refreshes, new writes header, board --brief | modified | check_handoff_fields, check_handoff_first, check_handoff_lease | uncommitted |
| `tools/handoff_fields.py` | validator and git-derived refresh | added | check_handoff_fields, 10/10 sabotages | 56318699 |
| `tools/handoff_live.py` | digest() shared by render() and brief() | modified | check_handoff_live, check_handoff_fields | 3df0708a |

## Facts found
- tools/handoff_live.py digest() - one place that decides what is running / red; brief() and render() both use it.
- 2026-12-11 01:01 the AI watcher (run from wt_ciapp1211) reassigned this live claude lease to gemini:ai-watch, committed the staged files in 56318699 and pushed; the agy launch failed (--model gemini-4-neon-high conflicts with --effort low; log .local/ai_watch/gemini-auto-headers-1211.log.err in mice_system). The watcher was then stopped; Claude released that dead lease and claimed the task again (coordinator order).
- 7 of 13 open PRs (405, 401, 400, 391, 374, 372, 295) have task-file headers the new check refuses once they take main.

## Done
- Code, check, change-log entry; --changed 680 passed 0 failed; sabotage 10/10 caught.

## Next
1. If full-qc is red on the PR, fix it on this branch.
2. Delete this task file in a later PR.

## Blocked
- nothing
