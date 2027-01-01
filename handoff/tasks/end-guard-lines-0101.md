# The end-of-turn reminder reads a message with a special line break as one message

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: resend
ETA: 2027-01-02 00:15
Left: Reconcile one main commit, run scoped QC, open PR and track CI/merge
ETA-why: No PR exists yet; branch is one main commit behind
Queue: auto
Tier: simple
Kind: project
Conversation: auto-20270101235753
Lease-until: 2027-01-02 00:42 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 23:57 +0700
Branch: claude/end-guard-lines-0101
Last commit: d4f7ff63
Plan: -

## Goal
`tools/end_guard.py` `_turn_text` must find the newest user message also when that message has U+2028, U+2029 or U+0085 inside. Today `str.splitlines()` cuts the row there, the row is no JSON any more, and the work of an older turn is reported. User 2027-01-01: the model on this PC takes small jobs; this is its first job of the continuous queue.

## Requirements and decisions
- 2027-01-01, user in chat: the model on this PC takes small jobs; each code job has a check that is red first, and a stronger AI reads the diff.

## Doing now
1. Reconcile the branch with the latest `origin/main`.
2. Run changed QC for the end guard and changelog.
3. Open a PR, track CI, and merge when green.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0639cff6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built | modified | built by tools/changelog.py | 18c13d41 |
| `docs/changelog/entries/2027-01-01-end-guard-lines-0101.md` | change log entry | added | read | 18c13d41 |
| `handoff/tasks/end-guard-lines-0101.md` | lease and delivery checkpoint | modified | merge/QC/PR pending | uncommitted |
| `qc/checks/check_end_guard.py` | message with special line breaks | modified | red before, green after | 1a4f53d2 |
| `tools/end_guard.py` | rows cut only at a new line | modified | check_end_guard 22 passed | 18c13d41 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- JSON rows may hold U+2028, U+2029 and U+0085 unescaped; `str.splitlines()` cuts there.

## Done
- Written by the local model in 203 s (8 turns), diff read by claude: correct, smallest change.

## Next
1. Finish changed QC, open PR, follow CI and merge.

## Blocked
- nothing
