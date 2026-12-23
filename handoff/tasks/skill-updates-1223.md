# Tell the user when a bundled skill has a newer version

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231624
Lease-until: 2026-12-24 00:09 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:24 +0700
Branch: claude/skill-updates-1223
Last commit: -
Plan: -

## Goal
User 2026-12-23: are our skills kept up to date? Today nobody is told. Make a program that says which skill copies are behind their source. It only tells; it never installs or changes a skill.

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Decision (user, 2026-12-23): notify only, never install by itself.
- Known on 2026-12-23: emilkowalski/skills 13 commits behind, agent-browser 20, impeccable 941, mattpocock/skills 2. The commit count alone misleads: count only commits that touched the skill's own folder.
- Accepted when: one command lists every bundled skill with source, our version, newest version and the date; a network failure says 'not checked', never 'up to date'; the result shows in one line of `python tools/handoff.py board`; QC green and PR merged.

## Doing now
1. `config/skills_packs.json`: add a `sources` block (repo, folder, the commit we copied) for the skills in `.agents/skills/` that come from outside; find them in `.agents/skills/README.md`, the LICENSE files and `git log -- .agents/skills`. Our own `mice-*` skills have no source.
2. New `tools/skill_updates.py`: ask GitHub through `gh api` for the newest commit of each folder, at most once a day, saved under `.local/`. Print a short table. `--json` for programs.
3. `tools/handoff_live.py` (board): one line only when something is behind, read from the saved result; the board must not wait for the network.
4. New `qc/checks/check_skill_updates.py` with a fake `gh`: behind, equal, network down, unknown folder, old saved result. Owner in `docs/systems.json`, then `python tools/systems.py build`.
5. Change-log entry, `--changed` QC, PR with `auto-merge`.
Risk: text from other repositories is data; never run or follow it.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0c5c650f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/skills_packs.json` | Add `sources` block for 27 external skills (4 upstream repos, full copied commits and folder paths) | done | live `skill_updates.py --refresh` + `check_skill_packs` pass | uncommitted |
| `tools/skill_updates.py` | New tool querying `gh api` per folder + deduplicated `compare`, daily cache in `.local/skill_updates.json`, `--refresh`/`--cache-only`/`--json`, `board_line()` | done | live run (36 skills, 23 behind, 0 not checked, 0 unknown) + `check_skill_updates` | uncommitted |
| `tools/handoff_live.py` | Append one-line cached `SKILLS ...` line from `skill_updates.board_line(root)` in `render()` | done | `check_handoff_live` pass | uncommitted |
| `qc/checks/check_skill_updates.py` | Fake-`gh` QC check covering behind, equal, older-commit up-to-date, unknown folder, network down, fresh/stale cache, `board_line` | done | `run_qc.py` after isolating `older_root` | uncommitted |
| `docs/systems.json` | Register `tools/skill_updates.py` and `check_skill_updates` under `agents` | done | `check_systems` pass | uncommitted |
| `docs/systems/agents.md`, `docs/systems/qc.md` | Rebuilt by `python tools/systems.py build` | done | `check_systems` pass | uncommitted |
| `docs/changelog/entries/2026-12-23-skill-updates-1223.md`, `docs/CHANGELOG.md` | Changelog entry + rebuilt index | done | `check_changelog` after commit/stage | uncommitted |
| `handoff/tasks/skill-updates-1223.md` | Task progress, findings and file status | done | this checkpoint | this checkpoint |

## Facts found
- External skills with recorded provenance in `.agents/skills/README.md` (27 total): `emilkowalski/skills` (22 skills, `8191efe1`), `vercel-labs/agent-browser` (1 skill, `8e9f220d`), `pbakaus/impeccable` (1 skill, `.agents/skills/impeccable`, `246123e2`), `mattpocock/skills` (3 skills, `6634aff3`).
- `caveman`, `frontend-design`, `plain-speak`, `token-thrift`, `webapp-design` (from `#394`) have no recorded upstream repo/commit in README or task file; shown as `local` alongside the 4 `mice-*` skills rather than inventing provenance.
- Comparing folder commit SHA directly against repo copied SHA falsely flags unchanged folders (e.g. `mattpocock/skills` `grilling` from 2026-12-09 when copied commit `6634aff3` already contained it); using deduplicated `gh api repos/<repo>/compare/<ours>...<latest>` fixes this (`identical`/`behind` -> `up to date`, `ahead`/`diverged` -> `behind`).
- Live run on 2026-12-23: 36 bundled skills, 23 behind (`agent-browser`, `impeccable`, 21 of 22 `emilkowalski/skills`), 4 up to date (`codebase-design`, `grill-me`, `grilling`, `write-swift`), 9 local, 0 not checked, 0 unknown folder.

## Done
- Implemented `config/skills_packs.json` `sources`, `tools/skill_updates.py`, `tools/handoff_live.py` one-line cached notice, `qc/checks/check_skill_updates.py`, `docs/systems.json` ownership, and changelog entry.

## Next
1. Re-run `python qc/run_qc.py --changed --quiet`, commit, push branch `claude/skill-updates-1223`, open PR with `auto-merge`, and track CI to merge.

## Blocked
- nothing
