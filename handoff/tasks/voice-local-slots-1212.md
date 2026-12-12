# Voice: cross-app local AI slot and memory queue

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Tier: normal
Queue-reason: failover
Queue: auto
Conversation: c5867b7b-dc38-4794-97a6-3686ff0e2bcc
Lease-until: 2026-12-12 20:54 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 20:09 +0700
Branch: gemini/voice-local-slots-1212
Last commit: -
Plan: -

## Goal
Coordinate Voice local AI calls with shared slot and memory guard (`localai_slots.json`).

## Doing now
Resolved `docs/CHANGELOG.md` conflict with `origin/main` and pushed to PR #464 for GitHub `quick-qc` + `full-qc` + `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ead2afdb

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/voice-local-slots-1212.md` | Task handoff | modified | updated | this checkpoint |
| `docs/changelog/entries/2026-12-12-voice-local-slots.md` | Change log entry | modified | check_changelog passed | this checkpoint |
| `docs/CHANGELOG.md` | Built change log | modified | check_changelog passed | this checkpoint |
| `apps/voice/local_ai.py` | Add shared localai_slots.json slot() and free_memory_gb() guard; unique temp file in _write_slots | modified | check_local_ai_on_demand + sabotage.py 2/2 passed | this checkpoint |
| `apps/voice/providers.py` | Wrap local openai_think with local_ai.slot() | modified | check_local_ai_on_demand + sabotage.py 2/2 passed | 7617a0b1 |
| `qc/checks/check_local_ai_on_demand.py` | Add slot(), min_free_gb, and openai_think slot tests | added tests | 27/0 + sabotage.py 2/2 passed | this checkpoint |
| `docs/systems/installer.md` | Rebuild system map (`check_local_ai_on_demand`) | modified | check_systems 20/0 passed | this checkpoint |

## Facts found
- `apps/voice/providers.py:290` (`openai_think`) calls local Ollama when `prov.get("autoStart")` is set.
- `qc/run_qc.py --changed --quiet` on this PC passed 1255 checks and failed 2 heavy voice checks (`MemoryError` / `RemoteDisconnected` on PC RAM).

## Done
- Added `slot()` + `free_memory_gb()` in `apps/voice/local_ai.py` (with per-process/uuid temp file in `_write_slots`) and wired into `apps/voice/providers.py`.
- Added `slot()` + `min_free_gb` + `openai_think` slot assertions in `qc/checks/check_local_ai_on_demand.py`.
- `python qc/run_qc.py --quiet check_local_ai_on_demand check_local_ai_warm check_changelog`: 27 passed, 0 failed.
- `python tools/sabotage.py --check check_local_ai_on_demand --spec -`: 2 of 2 sabotages caught (`memory guard disabled`, `openai_think skips local_ai.slot`).
- Fixed `quick-qc` failure on PR #464: rebuilt `docs/systems/installer.md` via `python tools/systems.py build` (normalized LF); `python qc/run_qc.py --quiet check_systems`: 20 passed, 0 failed.
- Merged `origin/main` (`596ed964`), rebuilt `docs/CHANGELOG.md` via `python tools/changelog.py build`; `python qc/run_qc.py --quiet check_changelog check_systems check_local_ai_on_demand check_local_ai_warm`: 47 passed, 0 failed.

## Next
1. Wait for GitHub `full-qc` + `auto-merge` on PR.

## Blocked
- None (heavy voice STT/helper checks deferred to GitHub `full-qc` due to PC RAM `MemoryError`).
