# Test the auto-merge rules by running the workflow script

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 13:18 +0700
Branch: claude/auto-merge-rules-test-1214
Last commit: bb80bdad
Plan: -

## Goal
Write tests for the auto-merge rules (item 1 of the 2026-12-14 test-gap survey). User, in Thai: "write item 1".

## Requirements and decisions
- 2026-12-14, user chat: write tests for the auto-merge rules as a draft PR.
- 2026-12-14, decision: test-only change; .github/workflows/auto-merge.yml is not edited. The check reads the script out of the workflow, so it always tests what CI runs.
- 2026-12-14, decision: the PR stays a draft with no auto-merge label, because it touches the merge path. The user merges it by hand.

## Doing now
Open the draft PR and wait for CI.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-auto-merge-rules-test.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_auto_merge_rules.py` | - | added | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- .github/workflows/auto-merge.yml - the whole rule set lives in the github-script `script: |` block; check_auto_merge_rules runs it with a fake `github`/`context`/`core`.
- The sweep's own label filter (prs = list.filter(...labels...)) is backed up by the label re-check after pulls.get, so removing the filter alone changes no outcome.
- check_auto_merge_sweep only checks the workflow text; the new check runs the logic.

## Done
- qc/checks/check_auto_merge_rules.py: 24 cases, 73 checks pass (`python qc/run_qc.py check_auto_merge_rules`). Sabotage: 13 edits to the workflow, 12 make the check fail (see Facts for the 13th); workflow restored after each.

## Next
1. Wait for quick-qc and full-qc on the draft PR; the user reviews and merges by hand.

## Blocked
- nothing
