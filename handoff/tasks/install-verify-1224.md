# Installer: wait for the face app and set up Photobooth from its own tag

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 09:43 +0700
Branch: claude/install-verify-1224
Last commit:
Plan:

## Goal
The full install in an empty Windows test PC must end green, or say exactly what is wrong (user 2026-12-24: run the heavy tests, finish everything).

## Requirements and decisions
- 2026-12-24, VM run 063942: all 15 install steps finished, step 16 `verify` failed with "connection refused" for the face app; Photobooth's own setup refused to run because their main has a new folder layout.
- Friend repos are read only for us: the fix is on our side.
- `verify` stays strict: a face app that never answers still fails the install.

## Plan
1. `config/install.json`: run Photobooth's setup from the tag it installs (`setupRef`); wait values for the face app.
2. `tools/installer/steps.py`: check out the tag, run their setup, go back to main; a copy whose main follows nothing gets its remote.
3. `tools/installer/verify.py`: read the answer of the start call, wait for the face app, report a dead one with its log.
4. `qc/checks/check_installer.py`: slow, dead, never-up and no-watcher starts; the tag and update path with real git.

Risk: the cause in the VM (slow or dead) is not proven, the VM was gone. The new message will name it in the next run.

## Doing now
PR, then the full VM run again from main.

## File status
Baseline: origin/main at branch start

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/install.json` | setup tag, wait values | done | check_installer 181/0 | this checkpoint |
| `tools/installer/steps.py` | setup from the tag, back to main, follow a remote | done | check_installer 181/0, real git | this checkpoint |
| `tools/installer/verify.py` | wait for the face app and say why it failed | done | check_installer 181/0, simulated hub | this checkpoint |
| `qc/checks/check_installer.py` | tests for the above | done | check_installer 181/0 | this checkpoint |

## Facts found
- Friend's Photobooth main moved to `Sandbox/app` on 2026-12-13 (their commit ea76faa); the newest tag still has `Dummy/app`.
- `/api/faces/start` starts the face app and our watcher; calling it again while a part loads does not start it twice.

## Next
1. After the merge: `python tools/deploy_qc.py run --level full --wait`, numbers to `docs/experiments/experiment-records.md`.

## Blocked
- nothing
