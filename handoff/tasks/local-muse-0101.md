# Local Muse model takes small coding jobs while the PC is idle

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:ai-watch
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20270101145031
Lease-until: 2027-01-01 15:50 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 15:05 +0700
Branch: claude/local-muse-0101
Last commit: 2e74c859
Plan: -

## Goal
Use Muse Glimmer 1.5 through Magnitude on the laptop GPU to help write code while the PC is left on, without waiting for
the cloud quota ("ปล่อยเครื่องนานๆ เราก็จะได้ทำได้ไม่ต้องรอ cloud reset ตลอด").

## Requirements and decisions
- User 2027-01-01 (project thread): really try it, compare with the AIs we have, each in the setting that suits it; if good, use it.
- Decision (this task): `tools/local_ai.py` keeps a list of small jobs. The local model edits, the script itself runs the named
  check and gives the verdict, a cloud AI reads the diff. It never commits, pushes or works on main.
- PAUSED 2027-01-01 01:39 by the user ("pause ทุกงานก่อน", a priority item). Resumed 2027-01-01 14:24 (`c5a2d3fb`) and claimed by `gemini:ai-watch` (`2e74c859`).

## Doing now
Finishing verification, experiment record, changelog, QC, and PR for `tools/local_ai.py`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 3edf79f5

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | rebuilt from entry | modified | rebuilt | uncommitted |
| `docs/changelog/entries/2027-01-01-local-muse-0101.md` | added 4/4 local_ai.py and 6/6 bench numbers | modified | rebuilt | uncommitted |
| `docs/experiments/experiment-records.md` | added raw Muse vs Haiku/Sonnet and local_ai.py results | modified | uncommitted | uncommitted |
| `docs/systems.json` | owns the new file | modified | systems.py build | d3a96654 |
| `docs/systems/agents.md` | - | modified | not run | d3a96654 |
| `docs/systems/app-voice.md` | - | modified | not run | d3a96654 |
| `docs/systems/bench.md` | - | modified | not run | d3a96654 |
| `docs/systems/motion-smooth.md` | - | modified | not run | d3a96654 |
| `docs/systems/qc.md` | - | modified | not run | d3a96654 |
| `handoff/tasks/rules-slim-0101.md` | closed after #786 | deleted | not run | c5a2d3fb |
| `qc/checks/check_local_ai.py` | check of the runner, no model needed | added | run_qc running | b9d6be94 |
| `tools/local_ai.py` | list and runner of small local jobs | added | 4/4 real jobs passed (gface 134s, ext 187s, cam 468s, booth 239s) | b9d6be94 |

## Facts found
Raw results for the experiment record (not written yet). Laptop RTX 5070 Ti 12 GB, Magnitude 0.3.60, Muse EQ2 8.67 GB, context 64K:
- Speed: 26.9 tokens/s, 0.49 s to the first token; 13,361-token prompt 13.12 s; three streams 55.9 tokens/s together; 9.3-9.9 GB
  of video memory while the Voice service ran. The neural drafter is dropped when memory is short.
- Own test sets: agent 6/6, coding 10/10, hard 11/11, Thai 11/12 (says 76 provinces). Older 4B models: coding 6, 9, 10; hard 9/11.
- Four real past bugs, judged by the check of the real fix (without a fix all fail, with the real fix all pass):

| Model | gacha face name | extension update | systems map | voice camera wait |
| --- | --- | --- | --- | --- |
| Haiku | pass 25 s $0.010 | pass 35 s $0.012 | pass 57 s $0.013 | pass 92 s $0.023 |
| Sonnet | pass 33 s $0.079 | pass 23 s $0.055 | pass 74 s $0.085 | pass 44 s $0.149 |
| Muse (two at once) | pass 77 s | pass 122 s | pass 288 s | stopped by the pause after about 5 min, no result |

- First systems runs of Haiku and Sonnet (19/1) do not count: my permission list blocked `systems.py build`. The first Muse
  systems run (207 s) was stopped by me for the same reason.
- Use it through Claude Code with `--bare`, a short system prompt and `ANTHROPIC_BASE_URL=http://127.0.0.1:10100/inference/anthropic`.
- Not tested: Muse as a reviewer of code (small local models were bad at it on 2026-08-20), speed with Voice closed.
- Models are in `D:/local-ai/magnitude_models`, trials in `D:/local-ai/repo_bench` (results.txt). The old 4.4 GB copy in
  `E:/final_proj/MICE/.scratch/magnitude/models_store` is untouched; ask the user before removing it.

## Done
- `tools/local_ai.py` and `qc/checks/check_local_ai.py` implemented (`b9d6be94`) and registered in `docs/systems.json` (`d3a96654`).
- `D:/local-ai/repo_bench/results.txt`: Muse EQ2 passed 6/6 real repo bugs (gface 77s, ext 122s, systems 288s, voice 587s, cam 86s, booth 233s); Muse17 passed 6/6 (249-1388s).
- `python tools/local_ai.py run`: 4/4 passed end-to-end (gface 134s, ext 187s, cam 468s, booth 239s); Magnitude stopped and GPU freed (16 MiB / 12227 MiB, 0%).
- Recorded raw results in `docs/experiments/experiment-records.md`; updated and rebuilt `docs/CHANGELOG.md`.

## Next
1. Finish `python qc/run_qc.py --changed --quiet` (`task-73`).
2. Commit, push `claude/local-muse-0101`, open PR with `auto-merge` (note: `Not run:` line in PR body).
3. Track GitHub CI to squash-merge, then release lease.
4. Separate user-ordered rule edit (not done here): line in `docs/ai_rules/packs/task_work.md` saying which jobs go to the local model.

## Blocked
- none (rule edit in `docs/ai_rules/packs/task_work.md` requires explicit user order)

## Status check
- 2027-01-01 14:07 +0700 (claude): I pushed `claude/local-muse-0101` to origin (7708957c..fabf84ca), so the local-only commits are gone. The work isn't finished, so I'm keeping the lease. /  / Still open: confirm the `ext` and `gface` small-Muse results, commit the task-file
- 2027-01-01 13:35 +0700 (claude): status query failed: Command '['claude', '--resume', 'e04f0e06-0a9c-4ad9-9af0-c8c76cb00316', '-p', '--model', 'haiku', 'Status check on local-muse-0101: what step are you on, any blocker, and is your last commit pushed? Reply in 2 short lin
- 2027-01-01 13:18 +0700 (claude): status query failed: Command '['claude', '--resume', 'e04f0e06-0a9c-4ad9-9af0-c8c76cb00316', '-p', '--model', 'haiku', 'Status check on local-muse-0101: what step are you on, any blocker, and is your last commit pushed? Reply in 2 short lin
- 2027-01-01 12:58 +0700 (claude): status query failed: Command '['claude', '--resume', 'e04f0e06-0a9c-4ad9-9af0-c8c76cb00316', '-p', '--model', 'haiku', 'Status check on local-muse-0101: what step are you on, any blocker, and is your last commit pushed? Reply in 2 short lin
- 2027-01-01 12:35 +0700 (claude): status query failed: Command '['claude', '--resume', 'e04f0e06-0a9c-4ad9-9af0-c8c76cb00316', '-p', '--model', 'haiku', 'Status check on local-muse-0101: what step are you on, any blocker, and is your last commit pushed? Reply in 2 short lin
