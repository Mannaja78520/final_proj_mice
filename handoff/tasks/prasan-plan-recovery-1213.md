# Prasan: recover interrupted plans without duplicating active agents

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for: hardware
Updated: 2026-12-14 04:32 +0000
Branch: claude/prasan-plan-recovery-1213
Last commit: ee69cf0a
Plan: -

## Goal
Moved from handoff/tasks/prasan-project-context-1212.md (PR #463, done) so the follow-up is not lost when that file is deleted. Prasan app only.
On Prasan startup, running plans become stopped and waiting/running tasks become skipped. Recover interrupted plans safely, without starting a second agent on work that is still running.

## Requirements and decisions
- 2026-12-12 (prasan-project-context-1212, Next): interrupted-plan recovery without duplicating active agents is separate follow-up work.
- 2026-12-13 (user, project chat 08:36Z): handle the task-file cleanup fully; this file was split out so the follow-up stays open.
- 2026-12-14 (user, project chat 05:25Z): handle all the work as you see fit and check whether it was already done. So a new PR replaces #492, and it gets ready + auto-merge once CI is green.
- 2026-12-13 (user, project chat 13:48Z): take this task on its own task, branch and PR per repo rules; check board, GitHub, task history and leases first; do not overwrite others' work; list steps that need a real Windows PC as untested.
- 2026-12-13 (claude, AI decision, open to user change): a restart decides an agent is gone by the OS process recorded when its turn started (PID + process start time, so a reused PID is not mistaken). Not a lease or heartbeat: Prasan's CLI turns write none, and anything the app writes stops with the app, so it cannot show whether the child still runs.
- 2026-12-13 (claude, AI decision): while that process is still alive the plan cannot be continued (no second agent on the same work); the person waits or presses Stop, which ends only that recorded process. On continue, the coordinator is told which tasks were cut off so it can delegate them again.

## Doing now
Nothing running. Waiting for the Windows PC test (Next 2).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 11d61cc6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | rebuilt with this task's entry (and PR #486's) | modified | not run | ee69cf0a |
| `docs/changelog/entries/2026-12-13-handoff-cleanup-479.md` | from PR #486, not this task | added | not run | ca076a10 |
| `docs/changelog/entries/2026-12-13-prasan-plan-recovery.md` | change-log entry for Prasan PR #14 | added | not run | ee69cf0a |
| `docs/experiments/experiment-records.md` | Prasan #14 test record (and PR #486's) | modified | not run | ee69cf0a |
| `handoff/tasks/lang-default-rollout-1213.md` | from PR #486, not this task | added | not run | ca076a10 |
| `handoff/tasks/prasan-help-463-1213.md` | from PR #486, not this task | deleted | not run | 316f20ee |
| `handoff/tasks/prasan-project-context-1212.md` | from PR #486, not this task | deleted | not run | ca076a10 |

## Facts found
- From prasan-project-context-1212 (not re-checked): Prasan core/orchestrator.py startup changes running plans to stopped and waiting/running tasks to skipped; automatic safe recovery is unresolved.
- (checked 2026-12-13, Prasan main 5f28c59) core/orchestrator.py Runner.__init__ lines 70-77: running/planning plans -> stopped, running/waiting tasks -> skipped, no process check. core/chat.py Chat.send uses subprocess.Popen with no kill-on-close job, so a CLI turn can outlive the app. fullmark job is only a name mark, not kill-on-close.
- Prasan CI (.github/workflows/auto-merge.yml) runs python -m unittest discover tests on windows-latest; tests/test_app.py imports core.trash which needs ctypes.windll, so the suite does not import on Linux.
- core/server.py uses the currently selected project on every coordinator turn; switching projects mid-run can route later work to the wrong folder.

## Done
- 2026-12-14: PR #486 merged and the bot deleted its branch, which closed #492 unmerged. Merged origin/main 0844a3b into this branch (conflicts: task file kept this branch's full version over main's stub; CHANGELOG.md rebuilt; experiment-records.md kept every line of both sides) and opened a new PR into main.
- 2026-12-14 04:31Z: user marked Prasan PR #14 ready and added auto-merge; Windows CI passed and it merged (squash). Live Prasan picks it up after a pull + restart on the PC.
- 2026-12-13: Prasan draft PR #14 (branch claude/prasan-plan-recovery-1213, files core/procs.py new, core/orchestrator.py, core/server.py, web/app.js, web/i18n.js, README.md, tests). Linux: 70/71 (1 Windows-only error, same on main), sabotage 2/2. Changelog entry + experiment record here.
- 2026-12-13: board --all (GitHub NOT READ, checked by REST): no branch, PR or lease for this task in MICE or Prasan; claim refused (UNSURE, GitHub not readable), so Owner set with take. Task file still only on PR #486 branch, so this branch starts from it.

## Next
1. The new PR into main (replacing #492) merges once CI is green (ready + auto-merge per the user's 2026-12-14 05:25Z word).
2. On the Windows PC (untested): kill Prasan mid-plan while a real AI turn runs, restart, check the plan shows the PID, Continue is refused, Stop ends only that process, and Continue then tells the coordinator the cut-off task.

## Blocked
- Nothing.
