# 4-language UI with a shared Hub default and per-app overrides across MICE apps

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-14 12:27 +0700
Branch: claude/lang-default-rollout-1213
Last commit: 64da40fe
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
CI green on PR #490; waiting for the user's go-ahead to mark it ready and auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 52c0c8a4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/help/en.html` | - | modified | not run | uncommitted |
| `apps/camera/help/ja.html` | - | modified | not run | uncommitted |
| `apps/camera/help/th.html` | - | modified | not run | uncommitted |
| `apps/camera/help/zh.html` | - | modified | not run | uncommitted |
| `apps/camera/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/camera/lang/th.json` | - | modified | not run | uncommitted |
| `apps/camera/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/camera/watch.html` | - | modified | not run | uncommitted |
| `apps/gacha/index.html` | - | modified | not run | uncommitted |
| `apps/gacha/lang/en.json` | - | modified | not run | uncommitted |
| `apps/gacha/lang/ja.json` | - | modified | not run | uncommitted |
| `apps/gacha/lang/th.json` | - | modified | not run | uncommitted |
| `apps/gacha/lang/zh.json` | - | modified | not run | uncommitted |
| `apps/gacha/motion.js` | - | modified | not run | uncommitted |
| `config/lang.json` | shipped starting language th, no app locked | added | check_lang_lock 25/0 | 3dcd1bcb |
| `docs/CHANGELOG.md` | rebuilt | modified | changelog check ok | uncommitted |
| `docs/HUB_API.md` | - | modified | not run | 81dffb04 |
| `docs/LANGUAGES.md` | starting language and locked apps section | modified | read | 3dcd1bcb |
| `docs/changelog/entries/2026-12-13-camera-ui-pass.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-gacha-ui-pass.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-hub-ui-pass.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-inkling-evaluation.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-lang-default-lock.md` | entry for this change | added | check_changelog pass | 3dcd1bcb |
| `docs/changelog/entries/2026-12-13-photobooth-apoe-pr2-checks.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | 2026-12-13 record for this change | modified | not run | uncommitted |
| `docs/systems.json` | lang_settings.py, config/lang.json, check_lang_lock under shared-web | modified | check_systems pass | 3dcd1bcb |
| `docs/systems/hub-auth.md` | regenerated | modified | check_systems pass | 3dcd1bcb |
| `docs/systems/hub-web.md` | regenerated | modified | check_systems pass | 3dcd1bcb |
| `docs/systems/qc.md` | regenerated | modified | check_systems pass | 3dcd1bcb |
| `docs/systems/shared-web.md` | regenerated | modified | check_systems pass | 3dcd1bcb |
| `handoff/tasks/inkling-local-1212.md` | - | added | not run | uncommitted |
| `handoff/tasks/photobooth-apoe-pr2-1213.md` | - | added | not run | uncommitted |
| `handoff/tasks/ui-pass-camera-1212.md` | - | modified | not run | uncommitted |
| `handoff/tasks/ui-pass-gacha-1212.md` | - | modified | not run | uncommitted |
| `handoff/tasks/ui-pass-hub-1212.md` | - | modified | not run | uncommitted |
| `main_python/api_index.json` | - | modified | not run | 81dffb04 |
| `main_python/hub_api_peers.py` | GET/POST /api/lang/settings | modified | check_lang_lock 25/0 | 3dcd1bcb |
| `main_python/hub_auth.py` | POST /api/lang/settings needs login | modified | check_lang_lock + check_hub_auth pass | 3dcd1bcb |
| `main_python/lang_settings.py` | read, check, save the starting language and app locks | added | check_lang_lock 25/0 | 3dcd1bcb |
| `main_python/main.py` | /lang/index.json default from settings, locked per page | modified | check_lang_lock + check_language pass | 3dcd1bcb |
| `main_python/web/help.html` | rebuilt | modified | build_web | 3dcd1bcb |
| `main_python/web/help/parts/hub.html` | one new Thai paragraph after the Language one | modified | check_app_help pass | 3dcd1bcb |
| `main_python/web/home/index.template.html` | one part line | modified | build_web | 3dcd1bcb |
| `main_python/web/home/parts/lang_settings.html` | Language card on the Settings tab | added | check_lang_lock (built page) | 3dcd1bcb |
| `main_python/web/home/parts/lang_settings.js` | loads and saves the card | added | browser not run here | 3dcd1bcb |
| `main_python/web/hub.html` | rebuilt | modified | build_web | 3dcd1bcb |
| `qc/checks/check_lang_lock.py` | new check | added | 25/0, sabotage caught | 3dcd1bcb |
| `qc/lib/qc.py` | start_hub uses a throwaway MICE_LANG_CONFIG | modified | check_test_isolation pass | 3dcd1bcb |
| `shared/web/MICE-lang.js` | honours a lock, greys out the picker | modified | check_lang_lock + check_lang_shared pass | 3dcd1bcb |
| `shared/web/lang/en.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/en.json` | 2 Help texts | modified | help_texts.py hub | 3dcd1bcb |
| `shared/web/lang/help/ja.json` | 2 Help texts | modified | help_texts.py hub | 3dcd1bcb |
| `shared/web/lang/help/zh.json` | 2 Help texts | modified | help_texts.py hub | 3dcd1bcb |
| `shared/web/lang/ja.json` | 9 card texts | modified | check_language pass | uncommitted |
| `shared/web/lang/th.json` | 9 card texts | modified | check_language pass | uncommitted |
| `shared/web/lang/zh.json` | 9 card texts | modified | check_language pass | uncommitted |
| `tools/web_build.json` | lang_settings.js in the home build | modified | build_web | 3dcd1bcb |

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
- 2026-12-13: user chose option 3. Built it: main_python/lang_settings.py + config/lang.json (shipped default th, saved per PC in DATA/.local/lang_settings.json), GET/POST /api/lang/settings (POST needs login), /lang/index.json?page= answers `locked`, MICE-lang.js honours a lock and greys out the picker, Hub Settings "Language" card (new parts lang_settings.html/js), th/zh/ja strings, Help paragraph in help/parts/hub.html + en/zh/ja Help, docs/LANGUAGES.md, check_lang_lock (25/0, sabotage caught), QC start_hub uses a throwaway MICE_LANG_CONFIG.
- 2026-12-13: merged origin/main 4ace240; CI found the new route missing from the API index (check_api_index), regenerated with tools/api_index.py. CI on 81dffb0: quick-qc, windows, linux 1-8 and full-qc all success.

## Next
1. CI is green on PR #490. Mark it ready and auto-merge per repo rules after the user's go-ahead; it also carries #486's commits (stacked), so #486 should merge first or together.
2. On a real PC: open Hub Settings > Language, lock the TV to English, open the TV page and see the picker greyed out; then unlock. Check the TV browser (Chrome 75) too.
3. The ui-pass-hub-1212 PR also edits help/parts/hub.html and the built hub.html/help.html: whichever lands second rebuilds with python tools/build_web.py.

## Blocked
- Nothing.
