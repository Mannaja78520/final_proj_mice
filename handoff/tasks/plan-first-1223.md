# A task needs a written plan before its code

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: rules
Conversation: direct-202612232209
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-23 22:14 +0700
Branch: claude/plan-first-1223
Last commit: -
Plan: -

## Goal
The rules say "plan first", but on 2026-12-23 only 2 of 12 merged code branches had a written plan before the code. Make the tools and QC enforce it.

## Requirements and decisions
- 2026-12-23, user (project thread): asked whether every task is planned before it starts. Evidence said no.
- 2026-12-23, Claude: enforce the existing rule in code. The rule texts are not changed (they need a user order).
- 2026-12-23 22:32-22:38, user (project thread): from 4 files or 150 lines a plan is needed; medium work starts with a short plan; a short plan must grow when it does not cover the work; large or risky work is also argued with one other AI, at most 2 rounds; make it tight and prove each gate with a deliberate failure. "Do it."
- User asked why only Gemini argues: any other vendor, a fresh chat of the writer's own AI only when no other is free.
- The old idle backlog is not started by this task (standing user rule).

## Doing now
1. `tools/plan_gate.py`: size of the summed diff (4 files / 150 lines; language files of a page count as one; tests, notes and built pages do not count; deletions count), risky paths, plan committed before the change grows past small, plan names every changed file, and `review` = one round with another AI written into the task file, at most 2 rounds, then a written decision.
2. `tools/handoff.py` (`queue`, `send` refuse a task without a plan, `claim` warns) and `tools/limitwatch/direct_gate.py` (direct Codex/Gemini start): work given to another AI always needs a plan, whatever its size.
3. `qc/checks/check_plan_first.py` runs on every branch through `qc/data/scope.json`; a branch older than the gate is not judged. A forgotten plan is written down as `Late plan: <reason>` in the change-log entry.
4. Fixtures of `check_ai_failover`, `check_direct_gate`, `check_handoff_live` get a plan. Owner in `docs/systems.json`.
   `tools/limitwatch/planner.py`: parts made by `split` get a `## Doing now` with goal, check and files.
   `tools/limitwatch/lease_dispatch.py`: a queued task without a plan still starts, but its prompt begins with "PLAN FIRST".
   `tools/changelog.py`: `Late plan:` is its own line and never part of `Problem:`.
5. Checked by: about 30 throwaway git histories, most of them wrong on purpose; `--changed` QC; Gemini reviews plan and diff.
Limits: it cannot say that a plan is good. A plan extended after the file was changed passes, because the order inside a branch is easy to fake.
Risk: an urgent one-line fix in a risky file also needs a plan and a review; `Late plan:` covers the plan, a fresh chat covers the review.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `alwaysRunInBranch` in `qc/data/scope.json` runs a check on every branch; CI fetches full history.

## Done
- Gate, task tools, check and fixtures; plan argued with Gemini for two rounds (6 + 2 points).

## Next
1. Review, QC, PR as a draft, then the escalation and skill checks as their own branches.

## Blocked
- nothing
- 2026-12-23 22:09 +0700: AI Watch legacy `codex -> gemini_argon` handoff misfired into this worktree (sweeping 17 old Oct-Nov `codex:*` backlog tasks because fresh worktree mtimes < 48h) and `direct_gate` auto-claimed `plan-first-1223` (`2e90a6a2`). Lease released without touching code, dirty web files, or old idle backlog.

## Plan review
- Round 1, gemini: CHANGES
  - `tools/limitwatch/planner.py` (`Planner.task_text`): `handoff.py split` writes `Only these files:` under `## Goal` and only `part["goal"]` under `## Next`; `plan_gate.PLAN_SECTIONS` excludes `## Goal`, so split child tasks fail `gap()` on short goals and fail `uncovered()` on their file list.
  - `tools/changelog.py` (`FIELDS`, `parse`): `parse()` only stops `Problem:`/`Method:`/`Numbers:` at `FIELDS + ("By",)`, so `Late plan: <reason>` placed above `By:` gets swallowed into the preceding field in `docs/CHANGELOG.md`; add `Late plan` to the field boundary.
  - `tools/plan_gate.py` (`branch_gap`) vs `.github/workflows/full-qc.yml` (`batch/**`) & `tools/batch_land.py`: `full-qc` runs `check_plan_first` on multi-PR `batch/**` merges, where summing two small (<4-file) PRs or a small + planned PR false-fails `branch_gap()`/`uncovered()`.
  - `tools/handoff.py` (`yield_cmd`) & `tools/limitwatch/lease_dispatch.py` (`auto_dispatch`, `_launch`): `yield` sets `Queue: auto` without `_need_plan()`, and `auto_dispatch` launches with `PASS_ENV` which bypasses `direct_gate.enter()`, letting unplanned tasks reach another AI; `direct_gate.enter()` also skips branches with no task file.
  - `tools/plan_gate.py` (`built_pages`) vs `tools/git_guard.py` (`RULE_FILES`): `pre-commit` auto-rebuilds `tools/ai_brief.txt` on `docs/ai_rules/` edits, but `plan_gate.py` counts it as uncovered code unless excluded like `built_pages()`.
  - Missing deliberate failure tests and fast CI: only `handoff.py queue` has a refusal test (`qc/checks/check_plan_first.py`), leaving `handoff.py send`, `claim` warning, and `direct_gate.py` untested for missing plans; `.github/workflows/ci.yml` (`quick-qc`) also omits `check_plan_first`.
  Answers (claude, 2026-12-23 22:58):
  - planner: right. `task_text` now writes `## Doing now`; tested with `gap` and `uncovered`.
  - changelog: right. "Late plan" is a field boundary; tested.
  - batch: right. `branch_gap` skips `batch/`, because each pull request in it was judged alone; tested.
  - yield and auto-dispatch: half agreed. Refusing there would leave work standing with nobody to fix it, so `yield` warns, the worker's prompt starts with "PLAN FIRST", and QC refuses the branch. A branch without a task file is also refused by QC once it is past small.
  - ai_brief.txt: right. It counts as a generated file; tested.
  - tests: added for `send`, `yield`, `direct_gate`, the worker prompt and `split`. `quick-qc` is not changed: `full-qc` must be green before a merge and runs this check, and so does the local `--changed` run before a push.
- Round 2, gemini: CHANGES
  - Round 1 fixes (`planner.py`, `changelog.py`, `ai_brief.txt`, `yield`/`auto_dispatch`, added tests) hold up in code, leaving two concrete bugs:
  - `tools/plan_gate.py:142-144` vs `tools/batch_land.py:163` and `tools/ci_qc.py:106`: `GitBatch._fresh()` runs in a detached worktree (`--detach`), so on local fallback (`--local` or GitHub unavailable) `GITHUB_REF_NAME` is unset and `rev-parse --abbrev-ref HEAD` returns `HEAD`, not `batch/...`; `branch_gap()` still runs and false-fails valid multi-PR batches. Also skip when `name == "HEAD"` and `git log -1 --format=%s` starts with `batch:`.
  - `qc/checks/check_plan_first.py:160-175` vs `tools/handoff.py:270,379`: `H.yield_cmd(["empty", ...])` leaves `H.ROOT` at the real repo, so `_note_holder(..., end=True)` calls `owner_proof.clear()` against the real main worktree's `_out/ai_watch/`, and `H.TASKS`/`H._ensure_watcher` are never restored; stub `H._note_holder` and restore all patched `H` attributes in `try/finally`.
  Answers (claude, 2026-12-23 23:05): both right, both fixed and tested. A batch is known by its own merge commits ("batch: #n"), so it works on GitHub and on this PC. The check no longer touches the real owner records and puts `handoff.py` back as it was.

Plan decision: claude - keep the plan; every point of round 2 is fixed, and the only open difference (a queued task without a plan starts with a PLAN FIRST order instead of standing still) is caught by QC at the pull request.
