# Installer one-shot E2E: auto Reconize robot-hub, real post-install verify, local watchdog override

Owner: gemini:54271033
Conversation: 54271033-4224-4a30-b4b1-76a1690e570e
Lease-until: 2026-12-03 20:08 +0700
Status: doing
Updated: 2026-12-03 19:32 +0700
Branch: fix/installer-e2e-1203
Last commit: this checkpoint
Plan: installer-e2e-1203

## Goal
User 2026-12-03: "แก้ตัวติดตั้งให้ผ่านทุกตัวเลยนะและทำให้สามารถใช้งานได้ให้ได้แบบนี้ทุกตัวนะไม่เอามั่วๆบอกว่าได้แล้วต้องมาแก้แบบนี้นะจะเอาแบบติดตั้งทีเดียวได้เลยใช้ได้หมดอะ"
Make the one-command installer truly one-shot and end-to-end verified:
1. Auto-create Reconize `robot-hub` machine user and write gitignored `main_python/faces_login.json` so Reconize -> MICE (8769) never 401s after install.
2. Add a real, non-optional `verify` step (`tools/installer/verify.py` + `VerifyStep`) that proves Hub pages (200), Python voice/STT runtime (`av`, `faster_whisper`, `edge_tts`), `ffmpeg`, and Reconize -> MICE face watcher (`loggedIn: true`, no 401) all pass before declaring install done.
3. Support gitignored `.local/rc_watchdog.local.json` override in `tools/rc_watchdog.ps1` so machines like NUC can run asking-permission mode (`permissionMode: "default"`) without dirtying tracked `config/rc_watchdog.json`.

## Doing now
Committing verified changes, running live `verify` against NUC (`C:\Mice`), and pushing `fix/installer-e2e-1203`.

## File status
Baseline: 97b0dc5

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/installer-e2e-1203.md` | Task handoff file | done | n/a | this checkpoint |
| `config/install.json` | Add `reconize.machineUser`, `verify` step + config | done | `check_installer` + sabotage 2/2 | this checkpoint |
| `config/install_text.json` | Add Thai + English messages for `machineUser` and `verify` | done | `check_installer` | this checkpoint |
| `tools/installer/steps.py` | Add `FriendApps.ensure_machine_user` and `VerifyStep` | done | `check_installer` + sabotage 2/2 | this checkpoint |
| `tools/installer/verify.py` | Modular `PostInstallVerifier` for Hub/Python/ffmpeg/Reconize | done | `check_installer` + sabotage 2/2 | this checkpoint |
| `tools/rc_watchdog.ps1` | Merge optional `.local/rc_watchdog.local.json` + `-PrintConfig` | done | `check_rc_watchdog` + sabotage 1/1 | this checkpoint |
| `qc/checks/check_installer.py` | Add tests for `machineUser` auto-setup and `verify` fail/pass (401, 500) | done | `check_installer` pass | this checkpoint |
| `qc/checks/check_rc_watchdog.py` | Add test for `.local/rc_watchdog.local.json` override | done | `check_rc_watchdog` pass | this checkpoint |
| `docs/systems/installer.md` | Rebuilt via `tools/systems.py build` | done | `check_systems` pass | this checkpoint |
| `docs/changelog/entries/2026-12-03-installer-e2e-verify.md` | Changelog entry | done | `check_changelog` | this checkpoint |
| `docs/CHANGELOG.md` | Rebuilt via `tools/changelog.py build` | done | `check_changelog` | this checkpoint |

## Facts found
- `tools/installer/steps.py:554-610` (`FriendApps.one`): clones Reconize and runs `scripts/setup-windows.ps1`, never ran `backend/scripts/manage_machine_user.py` or wrote `main_python/faces_login.json`, leaving 8769 at 401.
- `tools/installer/steps.py:811-843` (`FirstStart.run`): only checked `GET /api/version` and called `add_app.py`; never verified Hub pages, `av`/STT imports, `ffmpeg`, or Reconize->MICE `loggedIn: true`.
- `tools/rc_watchdog.ps1:33-38` (`Read-Config`): read only tracked `config/rc_watchdog.json`, so per-PC permission mode (`default`) dirtied git on NUC.

## Done
- Implemented `machineUser` auto-setup, `tools/installer/verify.py` + `VerifyStep`, and `.local/rc_watchdog.local.json` override.
- Sabotage proof: `tools/sabotage.py --check installer` 2/2 caught; `tools/sabotage.py --check rc_watchdog` 1/1 caught.

## Next
1. Open PR from `fix/installer-e2e-1203` to `main`, run batch full QC (`batch-ready`) and merge.
2. After merge, run `Update MICE.bat` on NUC to pull onto `C:\Mice\mice_system`.

## Blocked
- nothing
