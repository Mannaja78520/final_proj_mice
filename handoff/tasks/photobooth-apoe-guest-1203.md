# Photobooth APOE separation + selectable Hub/TV guest launcher

Owner: gemini:60aa2e60
Conversation: 60aa2e60-9c50-4ebe-85c2-6affa4cc6003
Updated: 2026-12-03 20:52 +0700
Status: doing
Branch: gemini/photobooth-apoe-guest-1203
Last commit: 28f8f2ac
Plan: -

## Goal
1. Properly separate Photobooth APOE on `main` (separate Hub card `apps/photobooth-apoe/`, separate partner `config/partners.json["photobooth-apoe"]`, separate ports 8131/8133 via `tools/installer/apoe.py`, plus NUC migration for PCs that already ran `00b7db16`).
2. Allow selecting which tools show in the Hub (including web apps like APOE games) and which tools show on a dedicated touchscreen TV guest launcher (`/guest/`).

## Done
- Ported & hardened Photobooth APOE separation onto `origin/main` (`a3527467`): `apps/photobooth-apoe/{app.json,index.html}`, `config/partners.json`, `config/install.json`, `tools/installer/apoe.py` (auto-migrates stock 8121/8123 `photobooth.env` on existing NUCs to 8131/8133), `tools/installer/steps.py`.
- Enabled hiding/restoring online web apps (`apoe`) in `main_python/main.py` (`EXT` includes `WEB_APPS.cards()`).
- Added per-tool touchscreen TV guest selection (`main_python/extensions.py`, `hub_api_apps.py`, `hub_api_extensions.py`), Hub Tools UI toggles (`apps_manage.html`, `apps_manage.js`), and full-screen touch-friendly `/guest/` launcher (`main_python/web/guest/index.html`).
- Synced 4-language Help (`main_python/web/help/parts/hub.html`, `apps/photobooth/help/*.html`, `docs/friend/photobooth_help_package/help/*.html`), rebuilt `hub.html`/`help.html`, updated `docs/systems.json`, `docs/CHANGELOG.md`, and `docs/experiments/experiment-records.md`.
- Scoped QC (`installer extensions systems changelog designer_first app_help`): 359 passed, 0 failed (91.1 s). Sabotage: `extensions` 2/2 caught, `installer` 1/1 caught.

- 2026-12-14 (claude, header repair only): the separation and `/guest/` work is on main via PR #354 (28f8f2ac); its own PR #353 closed unmerged. Status `qc` and `Last commit: this checkpoint` were not valid header values, so they now read `doing` and `28f8f2ac`. The NUC step below is still open and untested.

## File status
Baseline: a3527467 (origin/main).

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-apoe-guest-1203.md | Handoff | done | reviewed | this checkpoint |
| config/install.json | Pin APOE revision, adapter, doneFile | done | installer QC 359/0 | this checkpoint |
| config/partners.json | Separate photobooth-apoe partner (8131/8133) | done | extensions QC 359/0 | this checkpoint |
| tools/installer/apoe.py | Port/manifest/password adapter + 8121->8131 env migration | done | installer QC + sabotage 1/1 | this checkpoint |
| tools/installer/steps.py | Revision checkout + adapter before doneFile | done | installer QC 359/0 | this checkpoint |
| apps/photobooth-apoe/app.json | Separate Hub card | done | extensions + designer_first QC | this checkpoint |
| apps/photobooth-apoe/index.html | Separate launcher page | done | designer_first QC | this checkpoint |
| main_python/extensions.py | Guest selection state + filtering | done | extensions QC + sabotage 2/2 | this checkpoint |
| main_python/main.py | Web apps in EXT + serve `/guest/` | done | extensions QC + sabotage 2/2 | this checkpoint |
| main_python/hub_api_apps.py | `/api/apps?view=guest` | done | extensions QC | this checkpoint |
| main_python/hub_api_extensions.py | `POST /api/extensions/guest` + listing | done | extensions QC | this checkpoint |
| main_python/web/guest/index.html | Touchscreen TV guest launcher | done | extensions + designer_first QC | this checkpoint |
| main_python/web/home/parts/apps_manage.html | TV guest button + copy | done | build_web + designer_first QC | this checkpoint |
| main_python/web/home/parts/apps_manage.js | Per-tool Hub & TV guest toggles | done | build_web + designer_first QC | this checkpoint |
| main_python/web/hub.html | Rebuilt Hub HTML | done | build_web | this checkpoint |
| main_python/web/help/parts/hub.html | Help parity | done | build_web + designer_first | this checkpoint |
| main_python/web/help.html | Rebuilt Help HTML | done | build_web | this checkpoint |
| apps/photobooth/help/{th,en,zh,ja}.html | Photobooth APOE link in 4 langs | done | app_help QC | this checkpoint |
| docs/friend/photobooth_help_package/help/{th,en,zh,ja}.html | Drop-in Help parity | done | app_help QC | this checkpoint |
| docs/systems.json + docs/systems/*.md | Register new files + face_ov_autotest.py | done | systems QC | this checkpoint |
| docs/changelog/entries/2026-12-03-photobooth-apoe-guest.md + docs/CHANGELOG.md | Changelog | done | changelog QC | this checkpoint |
| qc/checks/check_installer.py + qc/checks/check_extensions.py | New assertions | done | 359/0 + sabotage 3/3 | this checkpoint |
| docs/experiments/experiment-records.md | Recorded raw QC + sabotage results | done | reviewed | this checkpoint |

## Next
1. Batch full QC (`batch-ready` PR) merges to `main`.
2. On the NUC: run `git pull` (or re-run one-command installer) so `Photobooth-APOE` migrates to ports 8131/8133, gets `mice-app.json`, shows as a separate `Photobooth APOE` card in Hub, and `/guest/` is ready for the touchscreen TV.
