# Installer and deploy test: tell the truth after a failed or repeated install

Owner: claude:ai-rules
Conversation: claude
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 01:15 +0700
Branch: claude/install-resume-1224
Last commit:
Plan:
Tier: normal

## Goal
The clean-Windows test of 2026-12-24 showed three faults. Fix them so a second try works and the test's answer can be believed.

## Requirements and decisions
- 2026-12-24 (user, project thread): finish the unfinished work, test everything, find every way.
- Never judge an install by "the window closed": the installer itself says how it ended.

## Doing now
Short plan (7 files, one change):
1. `config/install.json`, `tools/installer/steps.py`: the disk check takes off what an earlier run already put on the disk. A part never counts for more than its own size; at least 3 GB is always wanted.
2. `tools/installer/runner.py`: every run writes one last line, "=== install ended, code N | step: reason ===".
3. `tools/deploy_vm/guest.ps1`: the install phase reads that line. Code not 0, or no line, is a failed phase.
4. `tools/deploy_vm/guest.py`: a Windows restart in the middle of a phase is noticed at the next look, with the event log text.
5. `qc/checks/check_installer.py`, `qc/checks/check_deploy_qc.py`: one failing case for each fault.
Risk: folder sizes are walked once per install; the walk stops at the size of the part. PR 638 touches the same files elsewhere, so edits stay small.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/install.json` | smallest free space for a repeated run | done | check_installer | this branch |
| `tools/installer/steps.py` | disk need minus what is there | done | check_installer | this branch |
| `tools/installer/runner.py` | last line of the log | done | check_installer | this branch |
| `tools/deploy_vm/guest.ps1` | reads the last line | done | check_deploy_qc (real PowerShell) | this branch |
| `tools/deploy_vm/guest.py` | notices a restart | done | check_deploy_qc (pretend VirtualBox) | this branch |
| `qc/checks/check_installer.py` | new cases | done | 166 ok | this branch |
| `qc/checks/check_deploy_qc.py` | new cases | done | 41 ok | this branch |

## Facts found
- The second run in the test PC stopped with "needs about 26 GB but only 15.6 GB is free" although the first run had already put about 11 GB there, and its phase answer still said ok.
- At 00:07 the test Windows had a blue screen (bugcheck 0x0A) during the install. The cause is not proven. The host waited 40 minutes without noticing.

## Done
- Code and checks on this branch.

## Next
1. After the merge: a fresh full run, `python tools/deploy_qc.py run --level full --now`.

## Blocked
- nothing
