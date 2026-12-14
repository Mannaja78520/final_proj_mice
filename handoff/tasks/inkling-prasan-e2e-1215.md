# Test Inkling-2-Mini + Prasan end-to-end and full capability matrix

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: 245ad1af-df00-4a22-a61d-bfadb8bb1bee
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-15 00:46 +0700
Branch: gemini/inkling-prasan-e2e-1215
Last commit: ff2c7579
Plan: -

## Goal
Update `E:/final_proj/prasan` safely and run a comprehensive end-to-end Inkling-2-Mini + Prasan benchmark to measure speed, resources, and what roles Inkling can replace (user 2026-12-15).

## Requirements and decisions
- 2026-12-15 (user): update `E:/final_proj/prasan` first (preserving any uncommitted edits), then test Inkling + Prasan end-to-end and measure all capabilities to see what it can replace.

## Doing now
Recording raw results in `docs/experiments/experiment-records.md`, running changed QC, and opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ff2c7579

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-15-inkling-prasan-e2e.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Append 2026-12-15 Inkling + Prasan e2e benchmark | modified | pending | uncommitted |

## Facts found
- `E:/final_proj/prasan` uncommitted edits (`READONLY_DENY`, `skip_ais`, `orchestrator.md`) were already in `origin/main` (`9f986a0`); stashed as `pre-update-2026-12-15-already-in-origin-main` and fast-forwarded cleanly to `9f986a0`.
- Prasan `core/chat.py:112` sends only `[system, latest_user_message]` to local models (`keeps_history=False`, no tool execution loop), even with `provider="openai"` (`/v1/chat/completions`).
- Inkling-2-Mini IQ4_NL runs at 18–23.8 tok/s warm (8.8 GB VRAM, 9.5–17.7 GB RAM, 7.7 s warm load), passes Prasan e2e streaming, coding (`merge_intervals` 5/5), JSON task splitting, code review, and tool abstention, but hit a Thai repetition loop at temp 0.1 in multi-turn recall and picked `search_code` instead of `run_tests` in 3-tool selection.

## Done
- Safely stashed & fast-forwarded `E:/final_proj/prasan` to `9f986a0`.
- Ran 9-test comprehensive benchmark (`D:/local-ai/inkling-eval-1212/trial-20261215-05-prasan-e2e.jsonl`, `trial-20261215-05-server.log`) and recorded all raw numbers + replacement verdict in `docs/experiments/experiment-records.md`.

## Next
1. Verify `python qc/run_qc.py --changed --quiet`, push `gemini/inkling-prasan-e2e-1215`, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
