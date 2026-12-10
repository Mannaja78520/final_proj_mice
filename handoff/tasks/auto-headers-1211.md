# Program writes task-file headers and file table; short board

Owner: gemini:ai-watch
Conversation: agy dispatch
Lease-until: 2026-12-11 01:45 +0700
Status: doing
Updated: 2026-12-11 01:00 +0700
Branch: claude/auto-headers-1211
Last commit: 26f2dbbf
Plan: -

## Goal
User 2026-12-11: everything repetitive or format-bound is written by a program, not an AI. AI writes only free text in marked places. (1) program owns header fields and File status rows + validator; (2) `board --brief`, at most 5 lines. PR is a draft, NO auto-merge label (user has not approved merging).

## Doing now
Writing tools/handoff_fields.py, config/handoff_fields.json, `handoff.py sync`, `board --brief`, qc/checks/check_handoff_fields.py.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c5b77962

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/handoff_fields.json` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-auto-headers.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `handoff/TEMPLATE.md` | - | modified | not run | uncommitted |
| `qc/checks/check_handoff_fields.py` | - | added | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_fields.py` | - | added | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |

## Facts found
- Nothing yet.

## Done
- Nothing yet.

## Next
1. Write code, sabotage proof, `python qc/run_qc.py --changed --quiet`, draft PR.

## Blocked
- nothing
