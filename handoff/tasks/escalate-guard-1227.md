# A failed fix really moves to a stronger AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:rules
ETA: 2026-12-27 15:30-17:30
Tier: hard
Kind: rules
Conversation: d3d82823
Lease-until: 2026-12-27 14:35 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 13:50 +0700
Branch: claude/escalate-guard-1227
Last commit: 3fd53394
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
Checked by: the new check, `--changed` QC, and a trial on a real branch (two failures, red; stronger, green).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c8da2760

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/workflows/ci.yml` | - | modified | not run | uncommitted |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/start_here.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-27-escalate-guard.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | - | modified | not run | uncommitted |
| `docs/systems/installer.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_changelog.py` | - | modified | not run | uncommitted |
| `qc/checks/check_escalate.py` | - | added | not run | uncommitted |
| `tools/ai_advisor.py` | - | modified | not run | uncommitted |
| `tools/changelog.py` | - | modified | not run | uncommitted |
| `tools/escalate.py` | - | added | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/stuck.py` | - | modified | not run | uncommitted |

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
  - `quick-qc` uses an explicit check list. Add `check_escalate` to `.github/workflows/ci.yml:28` and verify both GitHub jobs reject two open tries.
  - `yield` can leave a task paused, and Codex `hard` and `architect` resolve to the same model and effort. Record `Stronger` after a qualifying launch or advisor response, and test paused queues, failed launches, and identical model settings.
  - `handoff.py:189` and `:666` let `queue` and `send` override the task tier before provider selection. Apply the tier floor there and in the retry path before checking capacity or launching.
  - `handoff.py:289` unlinks the task file directly. Guard `done` too and test deletion with two uncommitted `Tried` lines, which branch history cannot recover.
  - `stuck.py:82` hashes the task Markdown and all other working-tree changes. A lease renewal alone can look like a new fix attempt. Test a task-only edit and narrow the fingerprint.
  - `completion.py:589` already records managed failures through `worked.py`. Reuse that path for `Tried` so confirmed loops reach the branch gate, and test that provider outages stay out of the count.
  - Add the four generated rule files listed in `docs/ai_rules/manifest.json` and the affected generated system headers to the plan. QC checks them for drift.
- Answer (claude:rules): all 7 points accepted and written into ## Doing now.
- Round 2, codex: CHANGES
  - `stuck` emits one alert per check until a green run. Writing one `Tried` per alert leaves a repeatedly failing check below the two-try gate. Separate failure counting from advice and test three distinct code states. [stuck.py](E:/final_proj/MICE/mice_system/.staging/escalate-guard-1227/tools/stuck.py:127)  
  - `SAME_ERROR` escalates without calling `note()`, so recording failures only in `note()` misses the existing repeated-error trigger. [completion.py](E:/final_proj/MICE/mice_system/.staging/escalate-guard-1227/tools/limitwatch/completion.py:760)  
  - The Codex wrapper can start successfully and return `BUSY_CODE` before starting the model. Require evidence that the model started before writing `Stronger`, and test this exit. [codex_dispatch.py](E:/final_proj/MICE/mice_system/.staging/escalate-guard-1227/tools/codex_dispatch.py:119)  
  - Raising the tier leaves provider selection owner-first. Filter candidates for a qualifying upgrade before dispatch so the same configuration cannot take another round while a stronger option is free. [lease_dispatch.py](E:/final_proj/MICE/mice_system/.staging/escalate-guard-1227/tools/limitwatch/lease_dispatch.py:1004)  
  - The advisor accepts any question and treats exit zero plus nonempty output as success. Tie escalation credit to the recorded failure and verify the advisor’s model and effort. [ai_advisor.py](E:/final_proj/MICE/mice_system/.staging/escalate-guard-1227/tools/ai_advisor.py:120)  
  - Two `Fixed before` PRs can block merge while `open_tries()` sees zero, so advisor recovery never triggers. Use one count for dispatch, recovery, and CI, and test a changelog-only repeat.  
  - The running-loop path checkpoints before calling `note()`. Record `Tried` before the checkpoint so the pushed branch carries the failure even if the next worker cannot start. [completion.py](E:/final_proj/MICE/mice_system/.staging/escalate-guard-1227/tools/limitwatch/completion.py:669)  
- Answer (claude:rules): all 7 points of round 2 accepted and written into ## Doing now.

Plan decision: claude:rules - build it with all 14 points in: Stronger is written only when the new worker itself runs, and there is one count, the Tried lines
