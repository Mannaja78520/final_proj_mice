# Trim embedded CSS whitespace so mice_nong fits 85% OTA margin

Owner: codex:prclean1210
Conversation: prclean1210
Lease-until: 2026-12-10 23:50 +0700
Status: doing
Updated: 2026-12-10 23:05 +0700
Branch: gemini/nong-ota-margin-1210
Last commit: this checkpoint
Plan: -

## Goal
Fix `mice_nong` firmware size exceeding the 85% OTA-slot margin (`1,671,168` bytes) by 128 bytes on `main` (`check_ota`).

## Doing now
Building changelog, running `check_ota` and `python qc/run_qc.py --changed --quiet`, pushing branch, opening PR with `auto-merge`.

## File status
Baseline: 806eb7ab

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `firmware/tools/gen_tables.py` | Add `_minify_css()` in `gen_micecss()` | done | `pio run` all 4 envs + `check_ota` pending | this checkpoint |
| `docs/changelog/entries/2026-12-10-nong-ota-margin-1210.md` + `docs/CHANGELOG.md` | Changelog entry + index | done | `run_qc --changed` pending | this checkpoint |
| `handoff/tasks/nong-ota-margin-1210.md` | Task handoff record | done | this checkpoint | this checkpoint |

## Facts found
- Before fix: `mice_nong/firmware.bin` = `1,671,296` bytes (`check_ota` FAIL, 128 bytes over `1,671,168`).
- After `_minify_css()`: `MiceCss.h` = 12.1 KB, `mice_nong/firmware.bin` = `1,652,720` bytes (18,448 bytes below 85% limit).

## Done
- Added `_minify_css()` to `firmware/tools/gen_tables.py` and built `mice_nong`.

## Next
1. Run `check_ota` + `run_qc --changed --quiet`, push branch, open PR with `auto-merge`.

## Blocked
- nothing
