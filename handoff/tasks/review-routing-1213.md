# Dynamic independent review and context cost

Owner:
Conversation: cloud-review-routing-1214
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 12:23 +0700
Branch: codex/review-routing-1213
Last commit: -
Plan: -

## Goal
Enable independent review by available AI providers dynamically with minimal necessary context; measure token use and quality without weakening safeguards. Claude Duet is separate and user-operated, not Claude Code.

## Requirements and decisions
- 2026-12-13, user (chat, quoted in this task's Resume 2026-12-13): review Claude work, integrate good results, prepare other GitHub work for Claude Duet.
- 2026-12-14, user (Claude Duet chat): this task and PR #482 may be worked in the cloud.
- 2026-12-14, cloud review: this PR stays the parent plan only (task file, no code). Each part below gets its own branch and PR (rule: one task / one PR = one narrow change).
- 2026-12-14, user (Claude Duet chat): "handle everything as you see fit, check whether it was done before, old tasks included". Decided: cloud builds part `pick` (PR #500); this plan PR goes ready with `auto-merge`. Parts `context`, `usage`, `measure` are not queued yet.

## Doing now
Part `pick` merged 2026-12-14 as PR #500 (1f07492); this plan merged as PR #482. Parts `context`, `usage` and `measure` come next.

## Split plan
Part `pick` was built in the cloud as PR #500. The others are not created yet: `handoff.py split --plan` pushes one branch per part with `Queue: auto`, which starts work on the PC watcher:
`python tools/handoff.py split review-routing-1213 --plan <file with the JSON below>`

```json
{"slug": "pick", "tier": "normal", "goal": "Send a reviewer task to an AI of a different vendor from the author, chosen from agents with quota left; when none is free, record 'no independent review' (never a pass) and say Claude Duet can be sent the brief by hand.", "done": "Unit test with a fake registry and quota: Claude-authored work goes to codex or gemini; all down gives the explicit unavailable status; QC --changed green.", "files": ["tools/limitwatch/lease_dispatch.py", "tools/limitwatch/agents.py", "config/ai_agents.json", "qc/checks/check_review_pick.py"]}
{"slug": "context", "tier": "normal", "after": ["pick"], "goal": "Give the reviewer only the PR diff, its task file and the files the diff names, with a size cap, and print the prompt size.", "done": "Test shows the brief holds only those parts and stays under the cap on a sample PR; QC --changed green.", "files": ["tools/limitwatch/brief.py", "qc/checks/check_review_brief.py"]}
{"slug": "usage", "tier": "normal", "goal": "Record input, cached input and output tokens per dispatched run where the CLI reports them (claude stream-json result, codex rollout jsonl, agy json); write unknown when it does not, never a guess.", "done": "Parser tests on saved sample outputs for each CLI; one real run per available CLI on the PC logged.", "files": ["tools/limitwatch/jobs.py", "qc/checks/check_run_usage.py"]}
{"slug": "measure", "tier": "simple", "after": ["context", "usage"], "goal": "On the PC, review three merged PRs fresh and resumed with each available provider; record tokens and findings checked against the code.", "done": "Raw numbers, setup, date and verdict in docs/experiments/experiment-records.md.", "files": ["docs/experiments/experiment-records.md"]}
```

## File status
Baseline: 901e8cf3 (main ab9b602f merged in 2026-12-14)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/review-routing-1213.md` | Parent plan, split, fresh status | committed | QC --changed (see Done) | this checkpoint |

## Facts found
- `tools/ai_panel.py:118-119` fixed Gemini panel (two flash models, flash head). `ask()` already reads `usage` from agy JSON and the report flags a failed panel as not a clean review (`:445-470`). Token totals there are only agy's.
- `config/ai_agents.json`: only `claude` has `auto_roles` (`planner`, `reviewer`); codex and gemini take any role (`tools/limitwatch/agents.py:54-57`). Nothing in `tools/limitwatch/lease_dispatch.py` matches reviewer vendor against author vendor, so "independent" is not enforced today.
- Token sources per CLI: claude dispatch uses `--output-format stream-json` (result line carries usage); codex usage comes from `~/.codex/sessions/**/*.jsonl` rollouts; gemini from `agy usage --output-format json` (pool percent, not per run). Per-run numbers for codex and gemini need checking on the PC.
- `tools/limitwatch/lease_dispatch.py:435` resumes with `ask_same`; `:492` starts fresh with `fresh_dispatch` when the agent has one (claude only).
- Why the earlier split blocked: `Planner.create` (`tools/limitwatch/planner.py:109-127`) branches each part from `origin/main`, where this parent file did not exist (it lives only on this PR branch), and the planner named only this file under "Only these files". Part `review-routing-1213-read-blocked` (branch `claude/review-routing-1213-read-blocked`, lease expired 2026-12-13 14:50 +0700) only records that blocker; it holds no work to keep.
- `handoff.py check/claim` read the live board through GitHub GraphQL, which the cloud cannot reach; lease was written by `tools/handoff_lease.py claim` directly.

## Done
- 2026-12-14: part `pick` merged as PR #500 (reviewer of another vendor than `Written-by:`; mock-data cases in check_ai_failover). Not tried with real AI Watch on the PC.
- 2026-12-13: read live board and origin/main paths; isolated worktree from origin/main.
- 2026-12-14 cloud: merged main `ab9b602f` (clean, no conflict); rechecked PR state via GitHub REST; rewrote stale notes; wrote the split plan from the code.

## Next
1. Queue or build `context`, `usage`, `measure` (JSON above, without `pick`). A reviewer task now writes `Written-by: <author agent>` so it goes to another vendor.
2. Stale part branch `claude/review-routing-1213-read-blocked`: no open PR, holds only its own blocker note; left in place.
3. Merge this parent PR when the plan is agreed; mark this task done in the PR that lands the last part.

## Blocked
- Nothing. Do not claim universal provider integration without checking actual access and interfaces.

## Resume 2026-12-13 (updated 2026-12-14)
- User asked to review Claude work, integrate good results and prepare other GitHub work for Claude Duet.
- PR #481 merged as 901e8cf3; merged-task tests cover active, expired and reused branch cases.
- PR #442 is still open as a draft (nong audio buffer); waits on the user listening on the robot. Keep its records.
- PR #443 (records) merged 2026-12-13 as 4ace240d. PR #479 merged as be660fe2 and PR #463 as 11d61cc6 on 2026-12-13, so their overlap is settled.
- The split part `review-routing-1213-read-blocked` is stale (see Facts found); do not overwrite it, and close it only with the user's word.
