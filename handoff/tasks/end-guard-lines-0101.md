# The end-of-turn reminder reads a message with a special line break as one message

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: resend
ETA: 2027-01-02 00:45
Left: Wait for the active QC driver, run changed QC, and open the PR; CI/merge timing unknown
ETA-why: Similar changed QC took 26 minutes; an unowned --changed run is active now, and GitHub CI duration is unknown
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20270101235753
Lease-until: 2027-01-02 00:52 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 00:15 +0700
Branch: claude/end-guard-lines-0101
Last commit: 4031080a
Plan: -

## Goal
`tools/end_guard.py` `_turn_text` must find the newest user message also when that message has U+2028, U+2029 or U+0085 inside. Today `str.splitlines()` cuts the row there, the row is no JSON any more, and the work of an older turn is reported. User 2027-01-01: the model on this PC takes small jobs; this is its first job of the continuous queue.

## Requirements and decisions
- 2027-01-01, user in chat: the model on this PC takes small jobs; each code job has a check that is red first, and a stronger AI reads the diff.

## Doing now
1. Wait for the unowned QC process `40304` (`python qc/run_qc.py --changed --quiet`) to finish; do not interrupt it.
2. Confirm the shared QC resource is free, then run this task's changed QC.
3. Open a PR, track CI, and merge when green.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fb472e1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built | modified | built by tools/changelog.py | 18c13d41 |
| `docs/changelog/entries/2027-01-01-end-guard-lines-0101.md` | change log entry | added | read | 18c13d41 |
| `qc/checks/check_end_guard.py` | message with special line breaks | modified | red before, green after | 1a4f53d2 |
| `tools/end_guard.py` | rows cut only at a new line | modified | check_end_guard 22 passed | 18c13d41 |
| `handoff/tasks/end-guard-lines-0101.md` | delivery checkpoint | uncommitted | pending changed QC | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- JSON rows may hold U+2028, U+2029 and U+0085 unescaped; `str.splitlines()` cuts there.
- Fetched `origin/main` (`fb472e1c`) is already an ancestor of `HEAD` (`4031080a`); no reconcile commit is needed.
- Eight unowned UI files are dirty in this worktree; they are unrelated to this task and remain untouched.
- PIDs `46448` and `40180` ended; a separate process `40304` then started `python qc/run_qc.py --changed --quiet` (parent `47416`, source tree unknown).
- Similar changed QC took 26 minutes; GitHub CI duration is unknown.

## Done
- Written by the local model in 203 s (8 turns), diff read by claude: correct, smallest change.

## Next
1. Wait for process `40304`, run this task's changed QC, then open PR and follow CI to merge.

## Blocked
- Shared QC resource busy: process `40304` owns an unidentified `--changed --quiet` run; do not stop it or overlap it.

## Tried
- Tried 2027-01-02 00:16:23 codex (simple): a round of work by the program - failed: over its token limit and nothing changed: 527k of 500k units (start value), nothing ticked off
