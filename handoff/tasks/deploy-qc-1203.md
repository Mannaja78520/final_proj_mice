# On-demand VM deploy test and one-command full uninstall

Owner: claude:8kdu4v
Conversation: 8kdu4v
Lease-until: 2026-12-03 14:36 +0700
Status: doing
Updated: 2026-12-03 11:36 +0700
Branch: claude/project-thread-8kdu4v
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
User 2026-12-03 (Thai): a QC that simulates the install in a VM, ONLY when asked (never in normal run_qc.py), with a choice of how to
test; and one command that removes everything by itself ("dynamic"), so leftovers never cause long QC hunts.

## Doing now
tools/deploy_qc.py + tools/deploy_vm/ (VirtualBox linked clone of Gemini's `mice-win11-test` snapshot `clean-win11`), then a real run.

## File status
Baseline: 78d251ec

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/installer/manifest.py` | the list of what the installer made | done | check_uninstall | this checkpoint |
| `tools/installer/{steps,runner,context,gitkey,fetch_speech}.py`, `tools/install_mice.py`, `config/install.json` | write to the list; caches inside our folder; Uninstall MICE.bat | done | check_uninstall | this checkpoint |
| `install.ps1` | writes the list for root, Git, Python, VC++, code | done | parses; VM not run | this checkpoint |
| `uninstall.ps1` | rewritten: list + live search, backup, refusals, look again | done | check_uninstall 27/1 (docs line missing) | this checkpoint |
| `qc/checks/check_uninstall.py` | new | done | itself | this checkpoint |
| `tools/deploy_qc.py`, `tools/deploy_vm/`, `config/deploy_qc.json`, `qc/checks/check_deploy_qc.py` | new | pending | not run | uncommitted |
| docs, Help, changelog, systems map, experiment record | | pending | not run | uncommitted |

## Facts found
- `python qc/run_qc.py --help` does NOT print help: it starts (queues) a full QC.
- VM `mice-win11-test` (D:\VMs) is Gemini's: never touch it; make a linked clone of snapshot `clean-win11`. Its login is in the `Unattended-*-autounattend.xml` beside it.
- The first uninstall.ps1 (78d251ec) removed the task "MICE Hub" by name and any MICE_ROOT folder, also a developer's copy.

## Done
- see File status

## Next
1. finish the deploy tool, run it for real (quick, then full), record numbers, docs + Help, full QC, PR.

## Blocked
- nothing
