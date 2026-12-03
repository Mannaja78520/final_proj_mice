# Fast and rule-following QC for every AI

Owner: claude
Conversation: jqlvr6
Lease-until: 2026-12-04 04:47 +0700
Status: doing
Updated: 2026-12-04 01:47 +0700
Branch: claude/project-thread-jqlvr6
Last commit: this checkpoint
Plan: none

## Goal
User 2026-12-03: why is Gemini so fast, does it follow the rules (QC, PRs), and can every AI be that fast with the rules kept: everything parallel, scoped QC, full QC once at the merge, few tokens; also speed hacks for the app code.

## Doing now
Full QC on GitHub for the last commit, then ready + label `auto-merge`.

## File status
Baseline: d0c7a5ac

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/lib/light_lane.py`, `qc/lib/runlock.py`, `qc/run_qc.py`, `qc/data/qc_speed.json` | light slots beside the machine lock; `--help` runs nothing | done | check_light_lane, check_run_lock pass; sabotage caught | this checkpoint |
| `qc/lib/scope.py`, `qc/data/scope.json` | `--changed` on a git branch | done | check_light_lane, check_scope pass; sabotage caught | this checkpoint |
| `tools/git_guard.py`, `tools/pc_assistant_ensure.py` | pre-push hook, installed at each task start | done, installed on the PC | check_git_guard pass; sabotage 2/2; a real push to main refused (dry run) | this checkpoint |
| `docs/ai_rules/workflow_plan_qc.md` + generated `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | rule "Fast AND by the rules" | done | build_ai_rules | this checkpoint |
| `.github/workflows/full-qc.yml`, `direct-push.yml`, `auto-merge.yml`, `.github/qc-requirements*.txt`, `qc/data/ci_durations.json`, `tools/ci_qc.py`, `config/batch_qc.json` | full QC in shards on GitHub, required for a merge, used by batches | done | run 47183354480 green (210 s); check_ci_shards, sabotage 5/5 | this checkpoint |
| `tools/gemini_guard.py`, `tools/installer/steps.py` | Antigravity hooks + rule files above the repo | done, installed on the PC | check_gemini_guard, replay of 10,568 commands, practice task | this checkpoint |
| `docs/experiments/experiment-records.md`, change-log entry, `docs/systems/*`, `docs/systems.json` | records, generated | done | check_changelog, check_systems | this checkpoint |

## Facts found
- Gemini's chat logs: `~/.gemini/antigravity/brain/<id>/.system_generated/logs/transcript_full.jsonl` (commands in `tool_calls[].args.CommandLine`).
- Its three pushes to main (78d251ec, 00b7db16, a3527467) used a detached worktree and `git push origin HEAD:main`, right after a QC run that said `QC FAIL` (Python 3.13 without numpy).
- GitHub `main` has no branch protection or ruleset: the local hook is the only stop, and `--no-verify` gets past it. Server-side protection needs the user's yes.
- A check whose text contains the words `import browser` counts as a browser check, even in a string.

## Done
- Audit, light lane, `--changed`, git guard, rule line, camera CPU measurement (GPU decode -36% CPU, not switched on).

## Next
1. NUC after the merge: `python tools/git_guard.py install`, `python tools/gemini_guard.py install`, `write_parent(create=True)` (asked through the coordinator).
2. Camera GPU decode: measure with a real network camera and on the NUC, with video memory, before switching it on.

## Blocked
- nothing
