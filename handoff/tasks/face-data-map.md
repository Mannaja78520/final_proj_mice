# Read-only: map how apps get face-recognition data

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Priority: urgent
Queue-reason: waiting for provider capacity
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612212318
Lease-until: 2026-12-22 07:03 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 06:18 +0700
Branch: claude/face-data-map
Last commit: -
Plan: -

## Goal
READ-ONLY. User asked (2026-12-22, project chat): "do the other apps get face data through our MICE Hub (the face part)?"
Map how every app (voice, tv, camera, gacha, game, faces, Photobooth) gets face-recognition data: through the Hub
(cam_relay, proxy, /api/look, config/partners.json) or directly from apps/faces (port 8769) / Face_Regonize.

## Requirements and decisions
- 2026-12-22, project chat, supersedes the wait: PR 593 is on main, so continue to the end. Check the gacha name/who finding; do not fix it in this task.
- 2026-12-22, project chat: Gemini does this work because Claude quota is nearly used up.
- No code edits. No push to friend repos. Do not start, stop or change running apps.
- Deliverable: a Thai report in docs/ (file name face_data_flow.md) with a Mermaid or text who-talks-to-whom diagram,
  file:line for each edge, each edge marked verified-in-code or inferred, and a first-line yes/no/partly answer.
  Normal PR from this branch.

## Doing now
Changelog entry added (`docs/changelog/entries/2026-12-22-face-data-map.md`); re-checking `check_changelog`, then committing, pushing, and opening PR with `auto-merge`.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/face-data-map.md` | task file | done | pending commit | uncommitted |
| `docs/face_data_flow.md` | new Thai report mapping face data flows + mock `face_now()` verification | done | QC `changed` passed 105/107 (2 fails: missing changelog fixed; `check_drive_root_guard` env quirk because runner sets `TEMP` to `.local/ai-scratch`) | uncommitted |
| `docs/changelog/entries/2026-12-22-face-data-map.md` | changelog entry for docs report | done | pending `check_changelog` | uncommitted |
| `docs/CHANGELOG.md` | rebuilt by `tools/changelog.py build` | done | pending `check_changelog` | uncommitted |

## Facts found
- Partly: web UIs (`faces`, `camera`, `gacha`, `all-jao`) go through MICE Hub (`:8642`). `apps/voice/face_link.py` and `apps/faces/service.py` (`:8769`) talk directly to `Face_Regonize` (`:8000`); Voice also talks directly to `:8769`.
- `apps/tv/` and `apps/photobooth/` have no face-data calls in this repo. No `apps/game/` folder exists; the game partner is `apps/all-jao/`.
- Bug confirmed (read-only, not edited): `main_python/hub_api_gacha.py:196` reads `people[0].get("name")` from `/present?seconds=10`, while `apps/faces/friend_api.py:92` and `apps/faces/service.py:546` return key `"who"`. Mock test: `with who: ''`, `with name: 'Alice'`.

## Done
- Mapped all apps and endpoints with `file:line` evidence and `verified-in-code` / `inferred` tags.
- Created `docs/face_data_flow.md` in Thai with Mermaid diagram and summary tables.
- Confirmed `hub_api_gacha.face_now()` returns `''` for `{'who': 'Alice', 'known': True}` and `'Alice'` for `{'name': 'Alice', 'known': True}`; command and result added to `docs/face_data_flow.md`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`.
2. Commit, push, open PR, label `auto-merge`, follow to merge.

## Blocked
nothing
