# 4-language UI with a shared Hub default and per-app overrides across MICE apps

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 20:51 +0700
Branch: claude/lang-default-rollout-1213
Last commit: ca076a10
Plan: -

## Goal
Moved from handoff/tasks/prasan-project-context-1212.md (PR #463, done) so the follow-up is not lost when that file is deleted.
Bring the 4-language UI (th/en/zh/ja) to the remaining MICE and partner apps, with one shared Hub language default that each app can override. Split per app before work starts (one task / one PR = one app).

## Requirements and decisions
- 2026-12-12 (prasan-project-context-1212, Next): broader 4-language UI plus a shared Hub default with per-app overrides across remaining MICE/partner apps is separate follow-up work; leave Photobooth untouched while it is in use.
- 2026-12-12 (AI rules, user): one task / one PR = one app; run python tools/handoff.py split <task> for multi-app work.
- 2026-12-13 (user, project chat 08:36Z): handle the task-file cleanup fully; this file was split out so the follow-up stays open.
- 2026-12-13 (user, project chat 13:48Z): take this task on its own task/branch/PR per repo rules; check board, history, lease and finished work first; do not overwrite others' work; never touch Photobooth-APOE; Windows/camera/robot steps are listed as untested.
- 2026-12-13 (claude, audit): the "shared Hub default with per-app overrides" wording comes from an AI Next line in prasan-project-context-1212, not from a user message found in the repo. The user's own rule (2026-12-10, shared/web/MICE-lang.js, check_lang_shared) is ONE choice for every app.
- 2026-12-13 (user, project chat 13:54Z, answer "ข้อ 3"): add a Hub setting for the starting language AND a per-app language lock (e.g. TV pinned to Japanese for an event). This changes the 2026-12-10 rule: one shared pick still applies to every app that is not locked; a locked app always shows its locked language.
- 2026-12-13 (claude, assumption): Photobooth stays out (hold from 2026-12-12 not lifted in a user message found); only apps with an apps/<id>/lang/ folder can be locked, which leaves Photobooth out by data.
- 2026-12-13 (UI-pass thread): it owns apps/{tv,camera,gacha} lang/help/index and existing Hub/Help parts; this task adds only new part files plus one template line and one JS list entry.

## Doing now
Building the Hub language setting + per-app lock: new main_python/lang_settings.py, config/lang.json, /api/lang/settings (POST gated), /lang/index.json default + locked, MICE-lang.js honours a lock, new Hub card part + Help part, check_lang_lock, changelog.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 11d61cc6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | ca076a10 |
| `docs/changelog/entries/2026-12-13-handoff-cleanup-479.md` | - | added | not run | ca076a10 |
| `docs/experiments/experiment-records.md` | - | modified | not run | ca076a10 |
| `handoff/tasks/prasan-help-463-1213.md` | - | deleted | not run | 316f20ee |
| `handoff/tasks/prasan-plan-recovery-1213.md` | - | added | not run | ca076a10 |
| `handoff/tasks/prasan-project-context-1212.md` | - | deleted | not run | ca076a10 |

No edits yet.

## Facts found
- Prasan already has th/en/zh/ja via web/i18n.js and /api/language (Prasan PR #9, merged 8a4280be).
- Faces got en.json parity and a 4-language check in faces-lang-1212.
- Shared pick already exists: shared/web/MICE-lang.js:139 posts every pick to /api/lang (main_python/hub_api_peers.py:29, peers folder) and a loading page adopts a newer pick; links to partner apps get ?lang=. check_lang_shared 7/0 on 2026-12-13 (cloud, Linux).
- New-browser default = /lang/index.json "default" = env MICE_LANG or "th" (main_python/main.py:2385); no config file or Hub setting for it.
- Language packs (tools/lang.py, 2026-12-13): ai-status, all-jao, faces, gacha, lab-test, studio, tv, voice have th/en/zh/ja; camera has th/zh/ja (en is the source language; ui-pass-camera-1212 already covers en.json parity). photobooth, photobooth-apoe, help have no app pack (Help uses shared/web/lang/help/).
- Per-app 4-language work for Hub, TV, Camera, Gacha is already queued as ui-pass-hub/tv/camera/gacha-1212 (separate thread), so this task does not split those again.
- handoff.py check here prints UNSURE (GitHub GraphQL refused in the cloud), so claim fails closed; PRs and CI were read with gh api REST instead. No other PR or lease holds this task.

## Done
- 2026-12-13: board --all, REST PR/CI read, pack audit, check_lang_shared 7/0, questions recorded.

## Next
1. After the user answers: if a per-app fixed language or a Hub default setting is wanted, make it one narrow change in shared-web (MICE-lang.js + /lang/index.json + config file + Help + check), on this branch. If not, close this task as covered by the shared pick and the ui-pass-*-1212 tasks.
2. Not split per app: every non-Photobooth app already has the four packs; remaining text gaps are the ui-pass tasks' job.

## Blocked
- Nothing.
