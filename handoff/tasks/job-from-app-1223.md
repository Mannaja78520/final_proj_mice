# Give work to the shared AI queue from the Prasan app

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-23 23:17 +0700
Branch: claude/job-from-app-1223
Last commit: -
Plan: -

## Goal
Give work from the Prasan app to the shared queue, so any free AI takes it, and keep jobs on the same subject together (user 2026-12-23).

## Requirements and decisions
- 2026-12-23 (user, project thread): send work from Prasan to AI Watch; group the queue by topic; spread work over all AIs unless the user names one.
- 2026-12-23 (Claude): the person writes only the goal; the AI that starts writes the plan. Private-looking text is refused.

## Doing now
New tools/new_job.py (JSON in, task branch out), a Topic header field, a check. Prasan calls it in its own repo.

## File status
Baseline: 01d45bfa

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/new_job.py` | make one queued job from JSON | done | check_new_job | this checkpoint |
| `config/handoff_fields.json` | Topic field | done | check_handoff_fields | this checkpoint |
| `qc/checks/check_new_job.py` | new check | done | itself | this checkpoint |
| `docs/systems.json` and headers | register both files | done | check_systems | this checkpoint |
| `docs/changelog/` | entry and build | done | check_changelog | this checkpoint |

## Facts found
- `tools/limitwatch/worktrees.py` ensure_worktree makes the job's own checkout.

## Done
- nothing merged yet

## Next
1. Merge this PR, then the Prasan PR (branch claude/prasan-send-to-watch-1223) that calls it.

## Blocked
- nothing
