# Adapt our side to friend's Dec-1 update

Owner: claude
Updated: 2026-12-01 16:10 +0000
Branch: claude/project-thread-haaykk
Last commit: (this checkpoint)
Plan: A59-1

## Goal
User 2026-12-01: "เพื่อน update git แล้ว pull มาแล้ว ดูแล้วแก้หน่อย". Make mice_system work with the friend's new Face_Regonize (46e958b), check which items of our friend list got done, list what is still theirs as .md. Never edit friend repos.

## Doing now
Reading done. Building: (1) partner_launch `env` support + Reconize env (MICE_HUB_URL, GPU lease, hybrid), (2) partners.json testedWith, (3) robot-hub account notice (/health account role + clearer refusal), (4) friend list 2026-12-01 .md. Full QC on PC waits for the NUC benchmark thread (CPU-only timing, do not disturb).

## File status
Baseline: origin/main 852fc5a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/friend-update-1201.md` | this file | done | n/a | this checkpoint |

## Facts found
- Only Face_Regonize changed (26129fa..46e958b: 16 commits). All-Jao-Games (863255f) and Photobooth (d11cffa) are only our Help commits.
- Friend reads Hub at /api/cameras (rows dev,name,kind,live) + /api/dev/cam.stream; GPU lease /api/scheduler/acquire|release: both match our hub (hub_api_cameras.py, hub_api_scheduler.py).
- All three Hub features are OFF in Face unless env MICE_HUB_URL, MICE_HUB_GPU_LEASE=1, RECONIZE_HYBRID_EMBED=1 (friend backend/app/config.py load_dotenv no override, so process env wins).
- partners.json reconize testedWith was f27a9d5 (2026-09-29): screen said "updated since MICE was tested".
- Machine account robot-hub allows every route we use (docs/robot-integration-api.md:35-50). Friend says "hub still logs in as admin: switch".
- Friend left open for us: webhook receiver (P3-13a) - not needed, our watcher already gets events by ws + history.

## Done
- nothing yet

## Next
1. Build items above, quick QC (`python qc/run_qc.py --quiet check_partner_launch check_partner_version check_faces_login`), changelog, sabotage-prove.
2. PC: after NUC benchmark ends, full QC, real friend backend on port 8010 (scratch DB) against our hub, then mark ready + label auto-merge.

## Blocked
- Full QC on PC waits for the "Estimate speed on Intel NUC without GPU" thread (about 2 h from 15:30 UTC).
