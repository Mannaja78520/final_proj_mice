# hub-reopen-page-1202 — Clicking MICE Hub when already running opens the web page

Owner: gemini
Conversation: 15d5d571-034a-4d53-98c5-1d6aa2595d84
Lease-until:
Status: done
Updated: 2026-12-02 20:39 +0700
Branch: claude/hub-reopen-page-1202
Last commit: 8019e243
Plan: A61-1202

## Goal
When the user clicks the MICE Hub desktop shortcut (`supervisor.py --open-page`) while the hub/supervisor is already running, open `http://127.0.0.1:<hubPort>/` in the browser instead of silently exiting so users who closed the tab can reopen the Hub with one click.

## Doing now
Committing verified fix and opening Draft PR.

## File status
Baseline: 8019e243.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/supervisor.py` | Open hub URL when `--open-page` is passed and supervisor lock is already held | verified | check_supervisor; sabotage 1/1 caught | this checkpoint |
| `qc/checks/check_supervisor.py` | Assert `--open-page` opens URL when lock held and omits it without `--open-page` | verified | check_supervisor; sabotage 1/1 caught | this checkpoint |
| `docs/changelog/entries/2026-12-02-hub-reopen-page.md`, `docs/CHANGELOG.md` | Changelog entry + rebuilt index | verified | check_changelog 18/0 | this checkpoint |
| `handoff/tasks/hub-reopen-page-1202.md` | Handoff task file | verified | check_handoff | this checkpoint |

## Facts found
- `main_python/main.py:3352-3359` already opens the browser when a hub is running, but the desktop shortcut runs `main_python/supervisor.py --open-page`, which exited 0 at line 503 when `lock_socket(lock_port)` returned `None`.

## Done
- Updated `main_python/supervisor.py` to open `http://127.0.0.1:<hubPort>/` when `lock is None and a.open_page`.
- Added unit tests in `qc/checks/check_supervisor.py` (both with and without `--open-page`).
- Verified `check_supervisor` + 1/1 sabotage caught + `check_changelog` + `check_systems` (18/0).

## Next
1. Push `claude/hub-reopen-page-1202` and open PR.

## Blocked
- nothing
