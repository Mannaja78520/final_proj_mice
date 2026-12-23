# The same check failing twice asks a stronger AI, in a direct chat too

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231756
Lease-until: 2026-12-24 01:41 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:56 +0700
Branch: claude/stuck-asks-stronger-1223
Last commit: -
Plan: -

## Goal
AI Watch moves a stuck task to a stronger AI, but a chat that the user drives directly gets no such push. When the same QC check fails twice on one branch, `qc/run_qc.py` says so and gives the exact command that asks a stronger AI.

## Requirements and decisions
- 2026-12-23 (project thread, user): measure whether the AIs really follow the rules, close the gaps, and spread the work over all AIs.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Rule texts (`AI_RULES.md`, `CLAUDE.md`, `docs/ai_rules/`) are not changed here; this is a program for a rule that exists.
- Every gate needs a deliberate failure in its check: the check must go red when the gate is taken out.
- Rule (exists): "the same error twice triggers a change of approach or tier, not a blind third try".
- The user pointed out that an AI should ask a stronger one when QC keeps failing, not only at plan time.
- A direct chat cannot change its own model, so it asks an advisor of another vendor (`python tools/ai_advisor.py --provider <ai> --ask ...`), honoring the on/off switches and quota.
- Accepted when: the second failure of the same check after a code change prints the advice once with a ready command; a rerun without a code change does not count; a green run clears the count; GitHub runs never write or print it; QC green and PR merged.

## Doing now
1. New `tools/stuck.py`: `note(branch, failed, code_state)` keeps the failed check names per branch in the git folder of the worktree (never in the repo) and returns the names that failed twice with different code. `advice(names)` picks a provider that is on and has quota left (`tools/limitwatch/`), another vendor than the running AI first, and returns the command plus "write the wrong idea and the real error into the task file".
2. `qc/run_qc.py`: after a red run call it once and print at most 3 lines, also with `--quiet`.
3. `qc/checks/check_stuck.py`: first failure, second with new code, rerun with the same code, another check, green clears, all AIs off, CI. Owner in `docs/systems.json`.
4. Change-log entry, `python tools/systems.py build`, `--changed` QC, PR with label auto-merge.
Risk: `run_qc.py` is used by everything; an error in this helper must never change the result of a QC run.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4b326dd8

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/stuck.py` | New stuck-QC tracker & advisor helper (git dir state, code_state, CI skip, quota/on-off/vendor-aware pick_provider, <=3-line advice) | staged | `check_stuck` green; 9/9 sabotages caught | uncommitted |
| `qc/run_qc.py` | Track failing check stems + broken names; call `stuck.report()` in try/except after run; show stuck lines in `_Quiet` | staged | `check_stuck` + `check_qc_quiet` green; dogfooded live on `check_changelog` | uncommitted |
| `qc/checks/check_stuck.py` | New QC check covering first fail, same-code rerun, 2nd fail, 3rd fail, other check, green clear, CI skip, provider switches/quota/vendor, all-off, `--quiet` | staged | green; 9/9 sabotages caught via `tools/sabotage.py` | uncommitted |
| `docs/systems.json` | Add `tools/stuck.py` under `agents` | staged | `check_systems` green | uncommitted |
| `docs/systems/agents.md` | Rebuilt by `python tools/systems.py build` | staged | `check_systems` green | uncommitted |
| `docs/systems/ai-watch.md` | Rebuilt by `python tools/systems.py build` (`check_stuck` added) | staged | `check_systems` green | uncommitted |
| `docs/systems/qc.md` | Rebuilt by `python tools/systems.py build` (`check_stuck.py` added) | staged | `check_systems` green | uncommitted |
| `docs/changelog/entries/2026-12-24-stuck-asks-stronger.md` | Change-log entry (`new`, `tools`, `gemini`) | staged | `check_changelog` entry valid | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt by `python tools/changelog.py build` | staged | `check_changelog` entry valid | uncommitted |
| `handoff/tasks/stuck-asks-stronger-1223.md` | Checkpoint file status, findings, verification | edited | this checkpoint | this checkpoint |

## Facts found
- `qc/run_qc.py:570-615` - `report()` records per-check failures; tracking `failed_checks` stems there plus `[name for name, _ in broken]` avoids parsing title strings.
- `qc/run_qc.py:865` - `_Quiet.QUIET_SHOW` filters stdout under `--quiet`; adding `"STUCK:"`, `"Ask a stronger AI:"`, `"No AI advisor is enabled"`, `"First write the wrong idea"` keeps all <= 3 advice lines visible.
- `tools/sabotage.py` caught a real test gap in `check_stuck.py`: after `check_alpha` had `advised=True`, testing only 1 failure after green run did not detect a broken clear. Fixed by asserting 2nd post-green failure advises again and `check_beta` resets.
- `--changed` QC (950 passed, 11 failed): 3 pre-existing environment/branch-age failures unrelated to this change (`check_dev_tools` handover/land temp fixture, `check_full_test` `.local/ai-scratch` path, `check_gemini_guard` linked-worktree `main_root` & old rules notice). GitHub CI (`full-qc`) will verify on Linux/Windows runners.

## Done
- Implemented `tools/stuck.py`, wired into `qc/run_qc.py`, added `qc/checks/check_stuck.py`, registered in `docs/systems.json`, rebuilt `docs/systems/*.md` and `docs/CHANGELOG.md`.
- Verified `tools/sabotage.py --check stuck`: 9/9 sabotages caught (same-code rerun, 2nd-fail trigger, print-once guard, green clear, CI skip, exhausted quota skip, disabled provider skip, other-vendor preference, `--quiet` filter).
- Live dogfooding: `qc/run_qc.py --quiet` printed exact 3-line `STUCK:` advice with `python tools/ai_advisor.py --provider codex --ask ...` on the 2nd failure of `check_changelog`.
- Merged `origin/main` cleanly (resolved 4 generated files via rebuild); `check_stuck check_qc_quiet check_systems check_changelog` green (`66 passed, 0 failed`).
- Opened PR #645 with `auto-merge` label. GitHub Full QC passed on all 9 shards (`linux (1)-(8)`, `windows`) + `full-qc` summary. Added required `Not run:` line to PR body.

## Next
1. Push updated task file to re-trigger `quick-qc` with the updated PR body, then confirm auto-merge completes.

## Blocked
- nothing
