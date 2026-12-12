# Voice: cross-app local AI slot and memory queue

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Tier: normal
Queue-reason: PC OpenBLAS MemoryError on heavy voice QC checks; slot test passed
Queue: auto
Conversation: 0f7d29e4-b824-447e-b3a5-40865b28a1f5
Lease-until: 2026-12-12 20:30 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 19:45 +0700
Branch: gemini/voice-local-slots-1212
Last commit: -
Plan: -

## Goal
Coordinate Voice local AI calls with shared slot and memory guard (`localai_slots.json`).

## Doing now
Yielding after 2 local QC runs hit PC-level `OpenBLAS MemoryError` / `real helper came up` on heavy voice TTS/STT checks.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ead2afdb

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/voice-local-slots-1212.md` | Task handoff | modified | WIP | this checkpoint |
| `docs/changelog/entries/2026-12-12-voice-local-slots.md` | Change log entry | added | check_changelog passed | this checkpoint |
| `docs/CHANGELOG.md` | Built change log | modified | check_changelog passed | this checkpoint |
| `apps/voice/local_ai.py` | Add shared localai_slots.json slot() and free_memory_gb() guard | modified | slot() inline test passed; changed QC 1278/5 (PC OOM) | this checkpoint |
| `apps/voice/providers.py` | Wrap local openai_think with local_ai.slot() | modified | changed QC 1278/5 (PC OOM) | this checkpoint |

## Facts found
- `apps/voice/providers.py:290` (`openai_think`) calls local Ollama when `prov.get("autoStart")` is set.

## Done
- Added `slot()` + `free_memory_gb()` in `apps/voice/local_ai.py` and wired into `apps/voice/providers.py`.
- Inline `local_ai.slot()` acquire/release test passed (`slot test ok`).
- `python qc/run_qc.py --changed --quiet`: 1265/3 (run 1) and 1278/5 (run 2), both failing on `OpenBLAS MemoryError` / `real helper came up` in heavy TTS/STT checks on this PC.

## Next
1. Re-run `python qc/run_qc.py --changed --quiet` when PC RAM is free (or run GitHub `full-qc`), then open PR with `auto-merge`.

## Blocked
- PC RAM/OpenBLAS `MemoryError` during heavy local voice TTS/STT QC checks.
