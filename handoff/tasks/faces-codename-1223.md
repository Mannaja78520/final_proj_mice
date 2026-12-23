# Games can show a visitor codename

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: b81afb55-4da0-453e-b32f-38097509c915
Lease-until: 2026-12-24 01:17 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:32 +0700
Branch: claude/faces-codename-1223
Last commit: 15ec2fa6
Plan: -

## Goal
Games (APOE) can show a codename for a player who is not registered, without locking that player out.

## Requirements and decisions
- 2026-12-23, user, project thread: tag unregistered people with a codename and use codename or name in game results.
- 2026-12-23, user, project thread: unregistered people can still play.

## Doing now
Run local QC, commit, push, open the PR with auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 15ec2fa6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/friend_api.py` | identify() ask | modified | check_faces_codename | uncommitted |
| `apps/faces/look.py` | keep last good frame | modified | check_faces_codename | uncommitted |
| `apps/faces/service.py` | present?codename=1 adds visitors | modified | check_faces_codename | uncommitted |
| `config/partners.json` | asks.identify | modified | check_friend_api | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-24-faces-codename.md` | - | added | not run | uncommitted |
| `docs/systems/app-faces.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_faces_codename.py` | new check | added | run by QC | uncommitted |
| `qc/lib/fake_friend.py` | fake identify endpoint | modified | check_faces_codename | uncommitted |

## Facts found
- Nothing is sent unless Face_Regonize's /openapi.json lists /api/visitors/identify (branch feature/visitor-codename, not on their main).
- main_python/hub_api_faces.py forwards /present without CORS headers, so a game on another origin can only use direct :8769. Not changed here.

## Done
- APOE shows the codename: Kittifirst/APOE PR 5.

## Next
1. Follow this PR to merge.

## Blocked
- nothing
