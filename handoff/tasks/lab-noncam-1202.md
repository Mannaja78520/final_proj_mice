# Press-and-go non-camera lab tests

Owner: claude (project thread ds151n)
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: doing
Updated: 2026-12-02 14:44 +0000
Branch: claude/project-thread-ds151n
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
User 2026-12-02: everything ready tonight; tomorrow in the lab press one button and test at once, no 2-3 h wait. Non-camera: OTA, RS485, ESP-NOW, gachapon, dance, Android TV, net-drop.

## Doing now
Built; open PR. Waiting: merge with camera menu, PC pre-flight (`python tools/lab_noncam.py --ready`).

## File status
Baseline: origin/main at 2026-12-02

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/lab_noncam.py`, `tools/lab_tests/*`, `config/lab_noncam.json`, `config/lab_tests.d/noncam.json` | new runner + 7 tests | done | quick: check_lab_noncam + sabotage, dry-run only | this checkpoint |
| `qc/checks/check_lab_noncam.py`, `docs/systems.json` | QC + ownership | done | green | this checkpoint |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Hub wifi route has `ip`; OTA via POST /api/ota?ip=&type=; dance ladder uses `PACE MUSIC n` + `MOVE f`; fake lab = tools/lab_tests/fake.py.
- Camera menu (tools/lab_menu.py) not landed yet; our entries are in config/lab_tests.d/noncam.json (id, names, command, needs).

## Done
- Runner + 7 tests, dry-run green (fake only).

## Next
1. PC: `python tools/lab_noncam.py --ready`; build firmware images (nong, gacha); put dance file on robot SD.

## Blocked
- Real boards (lab 2026-12-03).
