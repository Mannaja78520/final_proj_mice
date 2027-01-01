# Two RS485 boards on two PCs stay two rows

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: normal
Kind: project
Conversation: 1be6f845-b64f-440f-9144-5d9e00748ee1
Lease-until: 2027-01-01 23:38 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 22:53 +0700
Branch: claude/rs485-two-hubs
Last commit: -
Plan: -

## Goal
<the user's ask, in their words if possible>

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">


## Checkpoint 2027-01-01 22:00 (PC reboot into Ubuntu, about 2 h)
Goal: two RS485 boards on two PCs with the same id and type stay two rows (coordinator ask, found by plan review of adr-ai-reads).
Done: failing test added in qc/checks/check_one_module_list.py (_two_pcs + /api/mine chip); its run was stopped, not yet seen red.
Next: 1) python qc/run_qc.py --only one_module_list (expect red). 2) main.py /api/mine: send chip for the direct module and each rs485 board. 3) hub_modules.remote_modules/modules_everywhere: for rows with dev usb:PORT:ID set _bus to hostIp/PORT and do not leak _bus into the row. 4) plan in ## Doing now, changelog, QC, PR.
Other work: PR 803 merged (release friend-notes --done). PR 802: merge commit 2dee9876e in .staging/adr-ai-reads is local only, QC not finished; run QC there, push.

## Status check
- 2027-01-01 22:53 +0700 (claude): Pushed claude/rs485-two-hubs to origin (now 3a5c1a842), so nothing is left only on this PC. / The work is not finished, so I have not released the lease: the failing test still needs a run and the RS485 fix is not written yet.

## Checkpoint 2027-01-01 23:00 (paused: user put the grey-bar / USB fault first)
Test seen RED before the fix (35 ok, 2 failed): /api/mine sends no chip; two PCs' chipless RS485 boards merge (got 1, want 2). Step 1 done, code not changed yet.
Next: steps 2-4 of the checkpoint above. PR 802 still DIRTY: merge origin/main in .staging/adr-ai-reads again, QC, push (merge 2dee9876e is local only).
