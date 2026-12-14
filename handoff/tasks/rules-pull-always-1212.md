# Rules: require git pull --ff-only before editing any app and lift Photobooth freeze

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 20:36 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 20:16 +0700
Branch: gemini/rules-pull-always-1212
Last commit: -
Plan: -

## Goal
Require `git pull --ff-only` (or branching from fetched `origin/main`) before editing any app/repo, and lift the Photobooth code freeze (user 2026-12-12).

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b553385a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/safety_and_repos.md` | Require pull before editing any app and lift Photobooth freeze | modified | build_ai_rules.py ok; pending QC | uncommitted |
| `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Rebuilt shared AI rule files | modified | build_ai_rules.py ok; pending QC | uncommitted |
| `docs/changelog/entries/2026-12-12-rules-pull-always.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/rules-pull-always-1212.md` | Task handoff | modified | pending QC | uncommitted |

## Facts found
- User (2026-12-12) ordered lifting the Photobooth freeze and requiring pulling latest before editing any app/repo.

## Done
- Updated `docs/ai_rules/safety_and_repos.md` and ran `python tools/build_ai_rules.py`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
