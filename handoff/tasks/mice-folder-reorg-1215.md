# Update MICE folder casing and reorganize MICE/VM/AI folders on E: and D:

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:neon
Conversation: c9616aec-d26b-4831-bdda-60ec8c1be409
Lease-until: 2026-12-15 04:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-15 03:49 +0700
Branch: gemini/mice-folder-reorg-1215
Last commit: 804964a2
Plan: -

## Goal
Keep folder name as `E:\final_proj\MICE` (renamed from lowercase `mice` by user), update all hardcoded `final_proj/mice` and reorganized `D:`/`E:` paths in repo and local configs, clean stale git worktrees, and organize MICE, VM, and AI folders on `E:` and `D:` cleanly under project/purpose folders.

## Requirements and decisions
- 2026-12-15 (user, chat): Keep `E:\final_proj\MICE` (user already renamed `mice` -> `MICE` to match project name); fix casing references across repo and local configs.
- 2026-12-15 (user, chat): Clean up stale/merged git worktrees (~100+); preserve any unpushed branch refs/commits safely.
- 2026-12-15 (user, chat): Explicitly authorized updating hardcoded paths in `mice_system` (including `docs/ai_rules/*` and rebuilding `AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) via normal PR, plus updating local junctions/shortcuts/configs.
- 2026-12-15 (user, chat): Scope folder reorganization to MICE + VM + AI only; do NOT touch university course folders, unrelated projects on `E:`, or game/program folders on `D:`.
- Protected data rule: never delete, cut down, or overwrite experiment records/results, RL data/checkpoints, benchmarks, or thesis files (same-drive atomic move or cross-drive checksum-verified move only).

## Doing now
Running final `python qc/run_qc.py --changed --quiet` after rebuilding changelog and committing path updates, then opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 47c8eb38

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/agents/qc-runner.md` | - | modified | not run | uncommitted |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `HANDOFF.md` | - | modified | not run | uncommitted |
| `README.md` | - | modified | not run | uncommitted |
| `config/cam_range_sim.json` | - | modified | not run | uncommitted |
| `config/perf_load.json` | - | modified | not run | uncommitted |
| `config/voice_providers.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/ai_rules/full/claude_full_rules.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/friend_and_public.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/qc_and_merge.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/safety_and_repos.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-15-mice-folder-reorg-1215.md` | - | added | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `tools/cam_range_sim.py` | - | modified | not run | uncommitted |
| `tools/codex_dispatch.py` | - | modified | not run | uncommitted |
| `tools/face_hires_test.py` | - | modified | not run | uncommitted |
| `tools/face_ov_pipeline_bench.py` | - | modified | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |
| `tools/gemini_guard.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- User already renamed `E:\final_proj\mice` -> `E:\final_proj\MICE`; 12 active repo files + generated rule files (`AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`), `~/.gemini/config/hooks.json`, `~/.claude/settings.json`, `~/.codex/config.toml`, Scheduled Task `MICE PC Assistant Watchdog`, and Desktop `MICE Hub.lnk` still had lowercase `mice` or old `D:`/`E:` paths.
- 225 stale `mice_system` worktrees and 12 stale `prasan` worktrees were removed (79 dirty worktrees had their diffs/untracked files salvaged to `D:\Projects\MICE\backups\worktree_salvage_2026-12-15\`).
- VirtualBox `tv-sim` VM was moved safely via `VBoxManage movevm "tv-sim" --folder "D:\VMs"`; `mice-win11-test` and `clean-win11` snapshot left untouched in `D:\VMs\`.
- Junctions `E:\final_proj\MICE\video` -> `D:\Projects\MICE\media\video` and `E:\cache` -> `D:\Projects\MICE\backups\moved_from_E\cache` updated and verified.

## Done
- Cleaned 225 stale `mice_system` worktrees + 12 `prasan` worktrees (all unmerged branches preserved; dirty diffs salvaged).
- Reorganized `E:\final_proj\MICE\` (`thesis/`, `hardware_cad/`, `archive/`, `worktrees/`, `README_LAYOUT.md`), `D:\Projects\MICE\` (`experiments/`, `media/`, `install_test/`, `backups/`), `D:\AI\`, and `D:\VMs\`.
- Updated `mice` -> `MICE` casing and reorganized `D:`/`E:` paths in repo (`docs/ai_rules/*`, `AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `HANDOFF.md`, `README.md`, `config/*`, `tools/*`, `.claude/agents/qc-runner.md`) and local configs (`hooks.json`, `.claude/settings.json`, `.codex/config.toml`, Scheduled Task, Desktop shortcut).

## Next
1. Verify `python qc/run_qc.py --changed --quiet` green, push branch, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
