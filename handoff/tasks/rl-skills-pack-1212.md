# Skills: register mujoco-playground-rl and mujoco-audit in rl profile

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 21:56 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 21:36 +0700
Branch: gemini/rl-skills-pack-1212
Last commit: -
Plan: -

## Goal
Install `mujoco-playground-rl` and `mujoco-audit` across Claude, Codex, and Antigravity/Gemini, and register them in `config/skills_packs.json` under the `rl` profile.

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 2d1c2873

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/skills_packs.json` | Add mujoco-playground-rl and mujoco-audit to rl profile and packs | modified | pending QC | uncommitted |
| `docs/changelog/entries/2026-12-12-rl-skills-pack.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `handoff/tasks/rl-skills-pack-1212.md` | Task handoff | modified | pending QC | uncommitted |

## Facts found
- `mujoco-playground-rl` (Gen Safe, Socket 0 alerts, Snyk Low Risk) and `mujoco-audit` (Gen Safe, Socket 0 alerts, Snyk Critical Risk) installed to `~/.agents/skills/` and junctioned to `~/.claude/skills/` and `~/.codex/skills/`.

## Done
- Installed and synced `mujoco-playground-rl` and `mujoco-audit` across Claude (41), Codex (37), and Antigravity (37).
- Registered both in `config/skills_packs.json`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
