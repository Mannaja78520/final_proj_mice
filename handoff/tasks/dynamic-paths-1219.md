# No hardcoded machine paths: dynamic resolution + QC check

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-19 13:44 +0700
Branch: claude/dynamic-paths-1219
Last commit: 4ae14b68
Plan: -

## Goal
<the user's ask, in their words if possible>

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4ae14b68

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/cam_range_sim.json` | - | modified | not run | uncommitted |
| `config/local_ai.json` | - | modified | not run | uncommitted |
| `config/perf_load.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-19-dynamic-paths.md` | - | added | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-extensions.md` | - | modified | not run | uncommitted |
| `docs/systems/installer.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `main_python/mdns.py` | - | modified | not run | uncommitted |
| `qc/checks/check_machine_paths.py` | - | added | not run | uncommitted |
| `qc/data/machine_paths.json` | - | added | not run | uncommitted |
| `tools/bench_lock.py` | - | modified | not run | uncommitted |
| `tools/cam_range_sim.py` | - | modified | not run | uncommitted |
| `tools/check_models_install.ps1` | - | modified | not run | uncommitted |
| `tools/codex_dispatch.py` | - | modified | not run | uncommitted |
| `tools/face_hires_test.py` | - | modified | not run | uncommitted |
| `tools/face_ov_pipeline_bench.py` | - | modified | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |
| `tools/perf_load.py` | - | modified | not run | uncommitted |
| `tools/rc_watchdog_install.ps1` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
