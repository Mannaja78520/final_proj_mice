# Allow ChocolateOwO and Kittifirst in auto-merge workflow

Owner: gemini
Conversation: 20d56cca-b3a0-430c-9b3e-fbf863c33ecf
Lease-until: 2026-12-10 18:47 +0700
Status: done
Updated: 2026-12-10 18:05 +0700
Branch: gemini/automerge-team-1210
Last commit: this checkpoint
Plan: -

## Goal
Allow `ChocolateOwO` and `Kittifirst` to use `auto-merge` across `mice_system` and all 5 friend repos (including `Kittifirst/APOE`).

## Doing now
Rebuilding changelog, running `python qc/run_qc.py --changed --quiet`, pushing branch, opening PR with `auto-merge`.

## File status
Baseline: 806eb7ab

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/auto-merge.yml` | Add `ChocolateOwO` and `Kittifirst` to `ALLOWED` | done | scoped QC pending | this checkpoint |
| `docs/changelog/entries/2026-12-10-automerge-team-1210.md` + `docs/CHANGELOG.md` | Changelog entry + index | done | scoped QC pending | this checkpoint |
| `handoff/tasks/automerge-team-1210.md` | Task handoff record | done | this checkpoint | this checkpoint |

## Facts found
- `ALLOWED` in `.github/workflows/auto-merge.yml` previously only had `[owner, 'claude[bot]']`.

## Done
- Updated `ALLOWED` in `.github/workflows/auto-merge.yml` and added changelog entry.

## Next
1. Build changelog, run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`.

## Blocked
- nothing
