# Program writes task-file headers and file table; short board

Owner: claude:autohdr-1211
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA37Jj9Dqum9C2qpVzK7Af7WV
Lease-until: 2026-12-11 02:24 +0700
Status: doing
Updated: 2026-12-11 00:54 +0700
Branch: claude/auto-headers-1211
Last commit: -
Plan: -

## Goal
User 2026-12-11: everything repetitive or format-bound is written by a program, not an AI. AI writes only free text in marked places. (1) program owns header fields and File status rows + validator; (2) `board --brief`, at most 5 lines. PR is a draft, NO auto-merge label (user has not approved merging).

## Doing now
Writing tools/handoff_fields.py, config/handoff_fields.json, `handoff.py sync`, `board --brief`, qc/checks/check_handoff_fields.py.

## File status
Baseline: c5b77962

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Nothing yet.

## Done
- Nothing yet.

## Next
1. Write code, sabotage proof, `python qc/run_qc.py --changed --quiet`, draft PR.

## Blocked
- nothing
