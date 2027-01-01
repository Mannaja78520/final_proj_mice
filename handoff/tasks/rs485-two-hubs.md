# Two RS485 boards on two PCs stay two rows

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: normal
Kind: project
Conversation: 1be6f845-b64f-440f-9144-5d9e00748ee1
Lease-until: 2027-01-02 03:12 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 02:27 +0700
Branch: claude/rs485-two-hubs
Last commit: -
Plan: -

## Goal
Two RS485 boards on two PCs with the same id and type show as two rows (found by the plan review of adr-ai-reads; coordinator asked for the fix, 2027-01-01).

## Requirements and decisions
- 2027-01-01, coordinator: own PR, with a test that fails first. Done: the test was red (35 ok, 2 failed) before the code change.

## Objections
Checked `main_python/hub_modules.py` `board_key` and `main_python/main.py` `/api/mine`. Limits of this fix, real but accepted: (1) a PC on an older version sends no chip, so its bus board that is also on WiFi here stays two rows until it updates; (2) a board with old firmware (no chip) on WiFi here and on a cable elsewhere is two rows, because nothing proves it is one; (3) two chipless boards on direct USB cables with one id still merge, as on one PC today. Not run on real boards.

## Doing now
Why: one row must mean one board. Files and checks:
- `main_python/main.py` (`/api/mine`): send each board's chip.
- `main_python/hub_modules.py` (`remote_modules`, `modules_everywhere`): a chipless bus board from another PC is keyed by that PC and cable.
- `qc/checks/check_one_module_list.py`: two-PC test.
- `docs/CHANGELOG.md`, `docs/changelog/entries/2027-01-02-rs485-two-hubs.md`: entry.

## File status
Baseline: origin/main a64306ab3, then main merged again

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/main.py` | chip in /api/mine | done | check_one_module_list 37/0 | this checkpoint |
| `main_python/hub_modules.py` | cable of a far bus board is part of its key | done | check_one_module_list 37/0 | this checkpoint |
| `qc/checks/check_one_module_list.py` | two-PC test | done | red before, green after | this checkpoint |
| `docs/changelog/entries/2027-01-02-rs485-two-hubs.md` `docs/CHANGELOG.md` | entry | done | QC | this checkpoint |

## Facts found
- `main_python/hub_modules.py` `board_key`: chip first, else id + type + cable; remote rows had neither chip nor cable.

## Done
- Fix and test written; nothing merged yet.

## Next
1. QC --changed, PR with auto-merge, follow to merge. Then drop the "Known limit" lines about this in `docs/decisions/0004` (PR 802).

## Blocked
- nothing

## Checkpoint 2027-01-01 22:00 (PC reboot into Ubuntu, about 2 h)
Goal: two RS485 boards on two PCs with the same id and type stay two rows (coordinator ask, found by plan review of adr-ai-reads).
Done: failing test added in qc/checks/check_one_module_list.py (_two_pcs + /api/mine chip); its run was stopped, not yet seen red.
Next: 1) python qc/run_qc.py --only one_module_list (expect red). 2) main.py /api/mine: send chip for the direct module and each rs485 board. 3) hub_modules.remote_modules/modules_everywhere: for rows with dev usb:PORT:ID set _bus to hostIp/PORT and do not leak _bus into the row. 4) plan in ## Doing now, changelog, QC, PR.
Other work: PR 803 merged (release friend-notes --done). PR 802: merge commit 2dee9876e in .staging/adr-ai-reads is local only, QC not finished; run QC there, push.

## Status check
- 2027-01-02 02:47 +0700 (claude): Step: RS485 fix is coded and pushed, but QC (`--changed`) has not finished; the last run was stopped. Blocker: QC waits for the machine lock held by other runs. Last commit `be85b9e08` is pushed, branch in sync with origin.
- 2027-01-01 22:53 +0700 (claude): Pushed claude/rs485-two-hubs to origin (now 3a5c1a842), so nothing is left only on this PC. / The work is not finished, so I have not released the lease: the failing test still needs a run and the RS485 fix is not written yet.

## Checkpoint 2027-01-01 23:00 (paused: user put the grey-bar / USB fault first)
Test seen RED before the fix (35 ok, 2 failed): /api/mine sends no chip; two PCs' chipless RS485 boards merge (got 1, want 2). Step 1 done, code not changed yet.
Next: steps 2-4 of the checkpoint above. PR 802 still DIRTY: merge origin/main in .staging/adr-ai-reads again, QC, push (merge 2dee9876e is local only).
