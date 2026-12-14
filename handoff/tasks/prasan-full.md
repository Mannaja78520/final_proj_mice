# Guards stand aside for a Full access turn of the desk app (user order 2026-12-11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Updated: 2026-12-11 03:03 +0700
Branch: claude/prasan-full
Last commit: -
Plan: -

## Goal
User 2026-12-11: "ถ้าใน Prasan full ให้ full ได้เลย นึกว่าของ MICE เลือก C" - a Full access turn of the Prasan app is full, also in MICE.

## Doing now
Open a draft PR (no auto-merge label): the user sees the guard change first.

## File status
Baseline: 35c412ff

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/gemini_guard.py` | stand aside in a Full access turn | done | check_gemini_guard, sabotaged | this checkpoint |
| `tools/git_guard.py` | same for pre-push | done | check_git_guard, sabotaged | this checkpoint |
| `qc/checks/check_gemini_guard.py` | cases for Full access | done | run | this checkpoint |
| `qc/checks/check_git_guard.py` | case for Full access | done | run | this checkpoint |
| `docs/changelog/*`, `docs/experiments/experiment-records.md` | records | done | check_changelog | this checkpoint |

## Facts found
- tools/gemini_guard.py full_access / judge(full=): the installed copy in ~/.gemini/config updates after merge (pc_assistant_ensure reinstalls "old").
- tools/git_guard.py full_access: the .git/hooks copy updates after merge the same way.
- App side: Mannaja78520/prasan core/fullmark.py (job Local\ai-full-access), merged.

## Done
- Guards and their checks; check_git_guard + check_gemini_guard pass, 4 sabotages caught.

## Next
1. User looks at the draft PR; on their yes add the label auto-merge, then delete this task file.

## Blocked
- the user's look at the PR
