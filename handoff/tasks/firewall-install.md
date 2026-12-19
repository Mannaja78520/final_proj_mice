# Auto firewall rules at install (UAC)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-19 02:37 +0000
Branch: main
Last commit: -
Plan: -

## Goal
Every machine gets the inbound Windows Firewall rule for all MICE ports at install time, with one UAC Allow popup, no hand-typed New-NetFirewallRule (user 2026-12-19, thread Wd2iPe9m).

## Requirements and decisions
- 2026-12-19 user thread: auto at install + UAC Allow; idempotent; Profile Any; port-based; repair entry; uninstall removes; no stray windows; help + langs; changelog. NUC untouched (user reruns installer).

## Doing now
Writing tools/installer/firewall.py + Firewall step + tools/fix_network.py + install.ps1 pre-elevation + uninstall rule removal + QC check.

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
