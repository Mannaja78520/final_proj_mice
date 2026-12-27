# A failed fix really moves to a stronger AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:rules
ETA: 2026-12-27 15:00-15:15
Tier: hard
Kind: rules
Conversation: d3d82823
Lease-until: 2026-12-27 15:11 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 14:29 +0700
Branch: claude/escalate-guard-1227
Last commit: 292ab3f5
Plan: -

## Goal
The rule "a method fails: raise effort or model" exists since 2026-12-21, but a chat could skip it and nobody noticed
(the grey bars in the camera picture and the voice were each patched several times at the same strength).
Record every failed try in the task, raise the tier by itself, and refuse the merge when two tries failed and no
stronger AI was brought in.

## Requirements and decisions
- 2026-12-27, user in the project chat: the rule already exists, why was it not applied. Coordinator note the same
  day: record failed tries per task and force the higher effort or stronger model at the next dispatch.
- Measured 2026-12-27, so not built on: counting "still broken" in chats (49 hits in 532 messages, almost all quotes)
  and finding repeat fixes from git history (3 hits in 360 commits, all false). Changelog area + kind alone is no use
  either: 66 of 91 fixed entries have another fix in the same area within 2 days.
- State lives in the task file, so it travels to other PCs and other AIs. No new store, no new hook.
- Limits, said openly: no script hears a person say "still broken" in a chat, and none can change the model of a chat
  that is already running. The AI must write the line; the merge check asks for it.

## Doing now
1. `tools/escalate.py` (new): the `## Tried` section of a task file.
   `- Tried <time> <ai> (<tier>): <way> - failed: <why>` and `- Stronger <time> <ai> (<tier>): <who and how>`.
   `fail()` adds a Tried line and raises Tier: first failure one step, from the second at least hard, never lower, top is
   architect. `open_tries()` counts Tried lines since the last Stronger line. `keep_tier()` gives the higher of two tiers
   when the task has open tries. `credit()` writes the Stronger line, and only when the new worker itself runs (it renews
   or releases its lease): another vendor than the one that failed, or the same vendor in a job the program started with a
   higher tier and another (model, effort). Starting a process is no evidence: the wrapper can leave as "busy" first.
   `order()` puts the AIs that would count as stronger first and drops nobody.
   `branch_gap()` reads the task files over the branch history (as tools/plan_gate.py) and the working tree: a deleted
   task file or a removed line still counts; only lines this branch added. One count only: the Tried lines.
2. `tools/handoff.py`: `fail <task> --agent --way --why`, `stronger <task> --agent --how`; `yield --failed-way` does the
   same raise and never writes Stronger; `queue` and `send` use `keep_tier()` and `order()` before a provider is picked;
   `renew` and `release` call `credit()`; `release --done` and `done` refuse while two tries are open.
3. `tools/limitwatch/lease_dispatch.py`: `keep_tier()` in `task_tier()` and before the claim, `order()` where it picks.
   `tools/limitwatch/completion.py`: the retry path raises `job["tier"]` before it looks for capacity, a job that writes
   its tier back cannot lower it, and a Tried line for the outcomes it already calls "failed" (loops, over the token
   limit) and for the same error again, written before the checkpoint; outages, limits, stalls and "busy" stay out.
4. `tools/stuck.py`: every new code state in which a check fails, from the second on, adds one Tried line to the task of
   this branch (one per run, never in CI, not for paperwork checks such as changelog, systems, plan). The advice still
   comes once. `code_state()` counts file contents only, without `handoff/`, so a lease renewal or a commit is no new try.
5. `tools/ai_advisor.py`: the open Tried lines go above the question. An answer writes the Stronger line only when tries
   are open and the advisor is another vendor or a stronger (model, effort). `--raw` (plan and split) does not count.
6. `tools/changelog.py`: an entry of kind fixed from 2026-12-28 needs `Fixed before: no` or
   `Fixed before: #<PR>, #<PR> - <what still went wrong>`. `new --kind fixed` prints the last fixes in that area so the
   writer sees them. Each PR named must be in a Tried line of this branch (`handoff.py fail ... --way "#<PR> ..."`).
7. `qc/checks/check_escalate.py` (new), then this branch itself; two open tries are red. Added to the list of quick-qc in
   `.github/workflows/ci.yml`; full-qc runs every check. Cases: paused queue, busy start, same model and effort, `done`
   with two uncommitted lines, task-only edit, outage, three code states, a changelog-only repeat, stronger AI first.
   `qc/checks/check_changelog.py`, `qc/checks/check_stuck.py`: new cases.
8. `docs/ai_rules/start_here.md`: one clause in Completion and recovery naming the commands, then the built files
   `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`; `docs/systems.json`: owners, then the built `docs/systems/`.
   `tools/shared_rules/checked.txt`: written by `share_rules.py confirm` after the friend rules were read again; checked
   by `check_share_rules`.
Checked by: the new check, `--changed` QC, and a trial on a real branch (two failures, red; stronger, green).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c8da2760

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/ci.yml` | runs check_escalate in quick-qc | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `AGENTS.md` | built from docs/ai_rules | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `AI_RULES.md` | built from docs/ai_rules | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `CLAUDE.md` | built from docs/ai_rules | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `GEMINI.md` | built from docs/ai_rules | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/CHANGELOG.md` | built | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/ai_rules/start_here.md` | names the `fail` command and the two-try gate | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/changelog/entries/2026-12-27-escalate-guard.md` | change log entry | added | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems.json` | owns the two new files | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems/agents.md` | built header | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems/ai-watch.md` | built header | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems/installer.md` | built header | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems/motion-smooth.md` | built header | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems/qc.md` | built header | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `docs/systems/studio.md` | follows this change | modified | single checks passed; full --changed in the PR | d605bd3c |
| `qc/checks/check_ai_completion.py` | same error twice on a red pull request | modified | single checks passed; full --changed in the PR | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | follows this change | modified | single checks passed; full --changed in the PR | 292ab3f5 |
| `qc/checks/check_changelog.py` | `Fixed before:` line | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `qc/checks/check_escalate.py` | new check | added | single checks passed; full --changed in the PR | uncommitted |
| `tools/ai_advisor.py` | an answer credits only the tries it saw | modified | single checks passed; full --changed in the PR | uncommitted |
| `tools/changelog.py` | `Fixed before:` line | modified | single checks passed; full --changed in the PR | 5bf28573 |
| `tools/escalate.py` | counts failed tries, raises the tier, gates | added | single checks passed; full --changed in the PR | uncommitted |
| `tools/handoff.py` | `fail`, `stronger`, gate in `done` | modified | single checks passed; full --changed in the PR | uncommitted |
| `tools/limitwatch/completion.py` | writes a failed try from a repeated error | modified | single checks passed; full --changed in the PR | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | conversation ids carry seconds | modified | single checks passed; full --changed in the PR | uncommitted |
| `tools/shared_rules/checked.txt` | follows this change | modified | single checks passed; full --changed in the PR | d605bd3c |
| `tools/stuck.py` | same red check three times is a failed try | modified | single checks passed; full --changed in the PR | 292ab3f5 |

## Facts found
- `tools/limitwatch/completion.py` `tried()`: writes a failed round before the checkpoint; the watcher never stops on it.
- `tools/escalate.py` `credit()`: a worker the program started counts only when it started after the last failed try.
- Codex hard and architect are the same model and effort, so for Codex the Tier alone is no upgrade.

## Done
- All 8 points of ## Doing now are written. Not merged yet.

## Next
1. `python qc/run_qc.py --changed --quiet`, then a code review by another vendor, then the PR.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - 7 points, all accepted and written into ## Doing now (full text of both rounds: commit 292ab3f5).
- Round 2, codex: CHANGES
  - 7 points, all accepted and written into ## Doing now.

Plan decision: claude:rules - build it with all 14 points in: Stronger is written only when the new worker itself runs, and there is one count, the Tried lines

## Code review

Round 1, codex, 2026-12-27: CHANGES, 9 findings, all accepted and fixed, each with a test: times carry seconds;
`stronger` needs `--by <AI>` of another vendor; an advisor credits only the tries it saw; equal lines are counted; merge
commits are read; `yield --tier` never lowers; one failure told twice counts once; a worker on a red pull request is
counted; edits of the built plan files are no new try.

Round 2, codex, 2026-12-27 14:10: CHANGES. 25 of its own in-memory assertions passed. Fixed, each with a test: `stronger` needs an open try; all task files of the branch are one list; a reassigned task gets
a new conversation id; a removed task file is restored before the try is written; the built system-plan page is skipped.

Not changed, with the reason:
- Launch and failure in the same second: a worker cannot start a model and fail inside one second, and the
  watcher uses one clock value for a failure and the relaunch after it, so equal must count as launched after.
- Two real failures with exactly the same words given to `yield`: they cannot be told apart from one failure
  written twice; `fail` records a second run.

Round 3, codex, 2026-12-27 14:25: CHANGES, 4 points, all fixed, each with a test: git settings that number grep lines;
start ids in UTC against Tried lines in local time (in Bangkok a stronger worker got no credit); a removed task file
before a pull request; a try written while an advisor answer was saved.

Round 4, codex, 14:32: CHANGES. Fixed with tests: a removed task file is no progress when the exit code is unread; an advisor
answer starts again from the newer file (a renewed lease no longer loses it); a closed task is no crash. Argued: the gap
between last read and write is under a millisecond and no writer here locks the file; clock change does not exist in Bangkok.
Round 6, codex, 14:36: CHANGES. Fixed with a test: the same removed file on a red pull request. Argued again: every writer of a task
file (renew, claim, sync, fail, an editor) reads and writes it whole; a lock in one of them protects nothing; the old gap is wider.
