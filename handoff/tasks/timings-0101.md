# Measure speed and errors of every app, fix them when idle, always report gaps

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2027-01-01 23:39 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 22:54 +0700
Branch: claude/timings-0101
Last commit: 39f898d0
Plan: -

## Goal
Measure speed and errors of every app, list gaps every time, fix them when idle, a daily digest in chat; every new feature or fix ships with its test (user 2027-01-01).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
QC `--changed`, then push and PR. Left after it: old merged work without tests (PR 766), browser-side errors, app startup and board connect times.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7de574c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | 39f898d0 |
| `AI_RULES.md` | - | modified | not run | 39f898d0 |
| `CLAUDE.md` | - | modified | not run | 39f898d0 |
| `GEMINI.md` | - | modified | not run | 39f898d0 |
| `apps/faces/service.py` | - | modified | not run | 39f898d0 |
| `apps/voice/service.py` | - | modified | not run | 39f898d0 |
| `docs/CHANGELOG.md` | - | modified | not run | 39f898d0 |
| `docs/ai_rules/start_here.md` | - | modified | not run | 39f898d0 |
| `docs/changelog/entries/2027-01-01-timings.md` | - | added | not run | 39f898d0 |
| `docs/systems.json` | - | modified | not run | 39f898d0 |
| `docs/systems/ai-watch.md` | - | modified | not run | 39f898d0 |
| `docs/systems/app-camera.md` | - | modified | not run | 39f898d0 |
| `docs/systems/app-voice.md` | - | modified | not run | 39f898d0 |
| `docs/systems/hub-net.md` | - | modified | not run | 39f898d0 |
| `docs/systems/hub-show.md` | - | modified | not run | 39f898d0 |
| `docs/systems/hub-support.md` | - | modified | not run | 39f898d0 |
| `docs/systems/hub-web.md` | - | modified | not run | 39f898d0 |
| `docs/systems/motion-smooth.md` | - | modified | not run | 39f898d0 |
| `docs/systems/qc.md` | - | modified | not run | 39f898d0 |
| `docs/systems/studio.md` | - | modified | not run | 39f898d0 |
| `main_python/main.py` | - | modified | not run | 39f898d0 |
| `main_python/route_latency.py` | - | modified | not run | 39f898d0 |
| `main_python/timelog.py` | - | added | not run | 39f898d0 |
| `qc/checks/check_changelog.py` | - | modified | not run | 39f898d0 |
| `qc/checks/check_timings.py` | - | added | not run | 39f898d0 |
| `qc/checks/check_ui_0101.py` | - | added | not run | 39f898d0 |
| `qc/run_qc.py` | - | modified | not run | 39f898d0 |
| `tools/idle_improve.py` | - | modified | not run | 39f898d0 |
| `tools/shared_rules/checked.txt` | - | modified | not run | 39f898d0 |
| `tools/shared_rules/friend_rules.md` | - | modified | not run | 39f898d0 |
| `tools/shared_rules/prasan_AGENTS.md` | - | modified | not run | 39f898d0 |
| `tools/timings.py` | - | added | not run | 39f898d0 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. `python qc/run_qc.py --changed --quiet`, then push, PR, auto-merge label.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Paused for a reboot (2027-01-01 about 22:00)

Main is merged in (02211a93e); check_ui_0101, check_timings and check_changelog pass (35/0). Full `--changed` QC was stopped unfinished: NOT run on the merged head. Next: run `python qc/run_qc.py --changed --quiet`, fix any red, push, open the PR (Not run: line, auto-merge label), follow to merge.

Paused again 2027-01-01 22:55 (user: grey bars / USB first). Newest main (#804) merged. Full `--changed` QC still NOT run to the end. Same next step, after the coordinator says to go on.
