# Adapt our side to friend's Dec-1 update

Owner: claude
Updated: 2026-12-01 16:30 +0000
Branch: claude/project-thread-haaykk
Last commit: see git log
Plan: A59-1

## Goal
User 2026-12-01: "เพื่อน update git แล้ว pull มาแล้ว ดูแล้วแก้หน่อย". Make mice_system work with the friend's new Face_Regonize (46e958b), check which items of our friend list got done, list what is still theirs as .md. Never edit friend repos.

## Doing now
Code + docs built and quick-checked in the cloud. Waiting: full QC + real friend backend run on the PC after the NUC benchmark thread finishes.

## File status
Baseline: origin/main 852fc5a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/friend-update-1201.md` | this file | done | n/a | this checkpoint |
| `main_python/partner_launch.py`, `main_python/main.py` | `env` in a partner entry reaches the child (`child_env`, `{hub}`, Windows var wins) | done | check_partner_launch 23 ok, 2 sabotages caught (quick, cloud) | see git log |
| `config/partners.json` | reconize `env` (MICE_HUB_URL, GPU lease, hybrid) + testedWith 46e958b | done | check_partner_launch/version/partners (quick) | see git log |
| `apps/faces/service.py` | role from /api/auth/me in /health `accountRole`; factory-login refusal says make robot-hub | done | check_faces_login 26 ok, 3 sabotages caught (quick) | see git log |
| `qc/checks/check_partner_launch.py`, `qc/checks/check_faces_login.py` | new asserts | done | sabotage-proven | see git log |
| `docs/changelog/entries/2026-12-01-faces-friend-update.md`, `docs/CHANGELOG.md` | entry | done | changelog check ok | see git log |
| `docs/friend/friend_update_status_2026-12-01.md` | status of friend list + what is left for friend | done | read vs friend code | see git log |

## Facts found
- Only Face_Regonize changed (26129fa..46e958b: 16 commits). All-Jao-Games (863255f) and Photobooth (d11cffa) are only our Help commits.
- Friend reads Hub at /api/cameras (rows dev,name,kind,live) + /api/dev/cam.stream; GPU lease /api/scheduler/acquire|release: both match our hub (hub_api_cameras.py, hub_api_scheduler.py).
- All three Hub features are OFF in Face unless env MICE_HUB_URL, MICE_HUB_GPU_LEASE=1, RECONIZE_HYBRID_EMBED=1 (friend backend/app/config.py load_dotenv no override, so process env wins).
- partners.json reconize testedWith was f27a9d5 (2026-09-29): screen said "updated since MICE was tested".
- Machine account robot-hub allows every route we use (docs/robot-integration-api.md:35-50). Friend says "hub still logs in as admin: switch".
- Friend left open for us: webhook receiver (P3-13a) - not needed, our watcher already gets events by ws + history.

## Done
- Built + quick checks (above). Not run: full QC, real Reconize (PC).

## Next
1. PC (after the NUC thread frees it, it will message): push ONLY local branch mice-hub-fields (9bae253) of All-Jao-Games; full QC on this branch; real Face_Regonize on a scratch port with hub env (check watcher /health loggedIn + accountRole); mark PR #299 ready + label auto-merge.
2. Photobooth (user 2026-12-01 18:50: "edit it if it makes things work together"): code read only, nothing edited. Findings: /api/health already answers with no login (hub uses port 8121; the old 404 was port 8123). Pairing/admin cookies+CSRF are its core: do NOT add Bearer. Real collision = camera: the hub holds `pc:` while our watcher scans it (config/faces.json look), so the booth page's getUserMedia (frontend/src/shared/camera/camera.ts) can find it busy; Photobooth's own opencv reader releases after 20 s idle (modules/screen/opencv.py). Candidate additive change: opt-in camera-from-link (hub /api/dev/cam.stream) in camera.ts + tests, built + e2e on PC, released through their install-main flow (tagged release needed for C:\Photobooth\Main). First measure on the PC whether the collision is real.

## Blocked
- Full QC on PC waits for the "Estimate speed on Intel NUC without GPU" thread (about 2 h from 15:30 UTC).
