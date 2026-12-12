# Faces: verify 4-language UI and add missing en.json pack

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 20:39 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 20:09 +0700
Branch: gemini/faces-lang-1212
Last commit: -
Plan: -

## Goal
Verify apps/faces 4-language UI across en/th/zh/ja with agent-browser and add missing apps/faces/lang/en.json parity.

## Doing now
Run `qc/run_qc.py --changed --quiet`, push branch, open PR with `auto-merge`, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b553385a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/lang/en.json` | Add English source pack for 4-language parity | added | agent-browser 4/4; pending changed QC | uncommitted |
| `docs/changelog/entries/2026-12-12-faces-lang.md` | Change log entry | added | pending changed QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending changed QC | uncommitted |
| `handoff/tasks/faces-lang-1212.md` | Task handoff | modified | pending changed QC | uncommitted |

## Facts found
- `apps/faces/index.html` loads `/mice.css` (with `prefers-reduced-motion:reduce`) and `/mice.js` (with `mice-lang.js`), and `apps/faces/lang/` previously had only `th.json`, `zh.json`, `ja.json`.

## Done
- Tested `apps/faces` live in `agent-browser` across `en`, `th`, `zh`, `ja` at `1280x800` and `390x844`: `h2` translated (`Open it` / `เปิด` / `打开` / `開く`) with `desk_ok=true`, `mob_ok=true` for all 4.
- `python qc/run_qc.py --quiet check_language check_lang_shared`: 42 passed, 0 failed in 6.8s.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
