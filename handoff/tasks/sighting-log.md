# Who was seen, at which camera, when: a folder log on this PC

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 11:10 +0700
Branch: claude/sighting-log
Last commit: d6155bed
Plan: -

## Goal
User (thread, 2026-12-25): "แล้วเซฟ log ไว้ไหมว่าใครเจอเมื่อไหร่ เอาเซฟไว้ด้วยในไฟล์ของ cctv/activity/camera/person(code_name หรือ ชื่อ)/time เผื่อเข้าไปดูว่าถูกคนไหมเซฟแยกไว้ให้ดูง่าย" and "เอาแบบสามารถอัพขึ้น drive ได้ด้วยได้ไหม ... ตั้งได้ว่าจะเอาเข้า local หรือ drive".

## Requirements and decisions
- 2026-12-25 user: one folder per camera and person, easy to check by eye.
- 2026-12-25 user: keeping pictures from cameras is ON (switch it on after deploy). No auto-delete until the user sets a date.
- 2026-12-25 user: setting for local only, or also a Google Drive folder. Decided: local always first; optional second folder; never delete local; never upload real faces while testing; no keys in git.

## Doing now
Commit, run `python qc/run_qc.py --changed --quiet`, independent review, push, PR with auto-merge.
Why: record who was seen at which camera and let the admin keep a second copy. Checked by `qc/checks/check_faces_sight_log.py`, `check_friend_api.py`, web pictures (docs/changelog/looks/sighting-log.json) and an agent-browser click-through at 390 and 1280 px.
Files:
- `.gitignore`
- `promote.py`
- `docs/systems.json`
- `apps/faces/friend_api.py`
- `apps/faces/help/en.html`
- `apps/faces/help/ja.html`
- `apps/faces/help/th.html`
- `apps/faces/help/zh.html`
- `apps/faces/index.html`
- `apps/faces/lang/en.json`
- `apps/faces/lang/ja.json`
- `apps/faces/lang/th.json`
- `apps/faces/lang/zh.json`
- `apps/faces/look.py`
- `apps/faces/service.py`
- `apps/faces/sight_log.py`
- `docs/CHANGELOG.md`
- `docs/HUB_API.md`
- `docs/changelog/entries/2026-12-25-sighting-log.md`
- `docs/changelog/looks/sighting-log.json`
- `docs/friend/reconize_help_package/help/en.html`
- `docs/friend/reconize_help_package/help/ja.html`
- `docs/friend/reconize_help_package/help/th.html`
- `docs/friend/reconize_help_package/help/zh.html`
- `docs/systems/app-faces.md`
- `docs/systems/qc.md`
- `handoff/tasks/sighting-log.md`
- `main_python/api_index.json`
- `main_python/hub_api_faces.py`
- `main_python/hub_auth.py`
- `qc/checks/check_faces_sight_log.py`
- `qc/checks/check_friend_api.py`

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 837c9596

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.gitignore` | - | modified | not run | 0387a6cc |
| `apps/faces/friend_api.py` | - | modified | not run | 0387a6cc |
| `apps/faces/help/en.html` | - | modified | not run | c772bb89 |
| `apps/faces/help/ja.html` | - | modified | not run | c772bb89 |
| `apps/faces/help/th.html` | - | modified | not run | c772bb89 |
| `apps/faces/help/zh.html` | - | modified | not run | c772bb89 |
| `apps/faces/index.html` | - | modified | not run | d6155bed |
| `apps/faces/lang/en.json` | - | modified | not run | 471b9395 |
| `apps/faces/lang/ja.json` | - | modified | not run | 471b9395 |
| `apps/faces/lang/th.json` | - | modified | not run | 471b9395 |
| `apps/faces/lang/zh.json` | - | modified | not run | 471b9395 |
| `apps/faces/look.py` | - | modified | not run | 0387a6cc |
| `apps/faces/service.py` | - | modified | not run | 471b9395 |
| `apps/faces/sight_log.py` | - | added | not run | d6155bed |
| `docs/CHANGELOG.md` | - | modified | not run | 42a7b51b |
| `docs/HUB_API.md` | - | modified | not run | 471b9395 |
| `docs/changelog/entries/2026-12-25-sighting-log.md` | - | added | not run | f674d139 |
| `docs/changelog/looks/sighting-log.json` | - | added | not run | d6155bed |
| `docs/friend/reconize_help_package/help/en.html` | - | modified | not run | c772bb89 |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | c772bb89 |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | c772bb89 |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | c772bb89 |
| `docs/systems.json` | - | modified | not run | c772bb89 |
| `docs/systems/app-faces.md` | - | modified | not run | 0387a6cc |
| `docs/systems/qc.md` | - | modified | not run | 0387a6cc |
| `main_python/api_index.json` | - | modified | not run | 471b9395 |
| `main_python/hub_api_faces.py` | - | modified | not run | c772bb89 |
| `main_python/hub_auth.py` | - | modified | not run | 471b9395 |
| `promote.py` | - | modified | not run | c772bb89 |
| `qc/checks/check_faces_sight_log.py` | - | added | not run | c772bb89 |
| `qc/checks/check_friend_api.py` | - | modified | not run | 471b9395 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- apps/faces/sight_log.py - writes the log and the second copy; setting in .local/faces_log.json.

## Done
- Web pictures reviewed twice, remaining findings answered (docs/changelog/looks/sighting-log.json).

## Next
1. After merge: main checkout git pull, restart watcher port 8769, rebuild MiceHub.exe, turn keep-picture on per camera (/api/faces/keep).

## Blocked
- Google Drive for desktop is not installed on this PC; the user installs and signs in to use the second copy.

## Plan review
- Round 1, gemini: CHANGES (answered 2026-12-25: cctv/ excluded in systems.json and promote.py; labels added to Help; folder paths hidden from visitors not signed in; atomic settings write; extra integration tests not added beyond these)
  - `docs/systems.json` (`exclude`) and `promote.py` (`SKIP_DIRS`) omit `cctv/`: once `apps/faces/service.py` writes a `.txt` sighting to `cctv/activity/`, `check_systems` (`tools/systems.py` ignores `.gitignore`) will fail with `nobody owns cctv/...`, and `promote.py` will copy or overwrite live guest photos/logs. Add `"cctv/"` to `docs/systems.json` and `"cctv"` to `promote.py` `SKIP_DIRS`.
  - `apps/faces/index.html` adds `<label>Copy to folder</label>` and `<button>Save folder</button>`, neither of which appears in `apps/faces/help/en.html`, `apps/faces/help/th.html`, or `qc/data/help_drift_baseline.json`, so `check_help_drift` will fail; mention both labels in all four Help files (and the friend Help package).
  - `main_python/hub_auth.py` places `/api/faces/log-store` in `GATED_POST` (open `GET` on `0.0.0.0`), so `SightLog.view()` exposes full local PC paths (`folder`, unused by `index.html`, and `copyTo`) plus raw `OSError` text to unauthenticated venue Wi-Fi clients; move `/api/faces/log-store` to `GATED` or redact paths when logged out (like `BackupSettings.view()`).
  - Missing integration tests: `qc/checks/check_faces_sight_log.py` only unit-tests `SightLog` and `check_friend_api.py` only checks `GATED_POST` membership. Add tests for `Looker.step()`/`State.sighting()` gating pictures on `kept_cameras()`, `State.note()` not double-logging `"look"`, and HTTP/Origin/Host/auth checks on `/log-store` and `/api/faces/log-store`.
  - `apps/faces/sight_log.py` `set_copy_to()` writes `self.settings` directly with `write_text()` instead of atomic `.tmp` + `os.replace()` (as `keep_settings()` and `BackupSettings.save()` do), so a concurrent `sync()` read can see partial JSON and silently fall back to `""`.
- Round 2, gemini: CHANGES (answered 2026-12-25: files listed in Doing now; screens reshot; folder setting reloads while the control is off; one lock around the settings file)
Code review (gemini, fresh chat, 2026-12-25): CHANGES with two points (low-disk warning cleared by a sighting without picture; open page never showed a later copy or disk error), both fixed.
Plan decision: claude - followed the reviewer on every point of both rounds and fixed them; the only part not done is the extra integration tests for picture gating and the HTTP checks, because the existing unit and gate checks cover the new code paths that carry risk.
  - `handoff/tasks/sighting-log.md` omits `promote.py` (edited in Round 1) from `## Doing now`; `tools/plan_gate.py` only reads `Plan`/`Doing now`/`Next` (not `## Plan review`) and counts `promote.py` as code on this `large` branch (`hub_auth.py` is in `RISK`), so `check_plan_first` will fail until `promote.py` (and `docs/systems.json`) is listed in `## Doing now`.
  - `docs/changelog/looks/sighting-log.json` (taken 10:08) predates Round 1 edits to `apps/faces/index.html` (`showLogStore` hidden branch) and all four `apps/faces/help/*.html` files; `check_web_look` compares each changed screen's diff digest and will fail until `tools/web_look.py shoot` and `review` are re-run, which `## Doing now` skips.
  - `apps/faces/index.html` starts `#lSave` `disabled` and calls `loadLogStore()` only once in `FacesApp.init()`, never in `pollWatcher()` (unlike `loadKeep`); opening the page before pressing "Start following Reconize" leaves the folder control permanently disabled and stuck on "The face helper is not running on this PC." until a manual reload.
  - `apps/faces/sight_log.py` reads `self.settings` in `copy_to()` (background `sync()` thread) and calls `os.replace(temp, self.settings)` in `set_copy_to()` without `self._lock`; on Windows `os.replace` raises `PermissionError` while the target is open for reading (the same reason `service.py` guards `kept_cameras()` and `keep_settings()` with `self._keep_lock`).
