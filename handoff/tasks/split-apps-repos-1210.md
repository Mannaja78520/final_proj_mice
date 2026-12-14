# Split apps into own repos

Owner:
Queue-reason:
Queue:
Conversation: auto-202612140536
Lease-until:
Status: blocked
Waiting-for: user (review Draft PR #498, approve ready/merge and laptop test before --update --apply)
Updated: 2026-12-14 12:41 +0700
Branch: claude/split-sync-safe-1214
Last commit: adeb862b
Plan: split-1210

## Goal
User 2026-12-10: Nong Studio and every other app (voice, gacha, hub, ...) standalone, separate from the main hub page; separate repos OK. Every repo gets everything: AI rules, per-app code map (PR 384, tools/systems.py), lang, help, lock file, tests/QC. Each app works alone AND through the hub (cameras opened once, shared). Keep the main repo working; hub installs/updates all apps (installer clones the new repos). New repos public unless secrets. Merge to main when QC green. Do NOT deploy to the NUC. Laptop test only. Do not touch Photobooth code. Build on PR 384 after it merges (still open 2026-12-10).

## Requirements and decisions
- 2026-12-10 user (thread "Split Nong Studio and apps into own repos"): goal above. Laptop test only, never the NUC, never Photobooth code.
- 2026-12-10 user (PR #1 in each of the 5 first split repos, requested by man): every split repo carries the FULL shared MICE rule set (CLAUDE.md/AGENTS.md/GEMINI.md = app rules on top + shared rules below, plus AI_RULES.md).
- 2026-12-14 user (Claude project chat, coordinator relay): send this task to the cloud; the final laptop test step is the user's. Draft PR, no auto-merge, ask before ready.

## Doing now
Waiting on user review of Draft PR #498 (`claude/split-sync-safe-1214`, no auto-merge, ask before ready) and user's laptop test / approval before running `--update --apply` on the 7 split repos.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 8828b53c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | change log (built) | modified | changelog build + changed QC | bf61824e |
| `docs/changelog/entries/2026-12-14-split-sync-safe.md` | change log entry | added | changelog build + changed QC | bf61824e |
| `qc/checks/check_split_app.py` | holds rule set + sync keeps repo-own work + CRLF checkout tolerance | modified | sabotage 3/3 caught; changed QC 247/247 (Win) | f25ff8aa |
| `tools/publish_split.py` | --update: plan_update keeps repo-own/edited files, draft PR on a branch, dry run prints plan | modified | check_split_app 34/34; 7-repo dry run (Win, 0 deletes) | bf61824e |
| `tools/split_app.py` | full shared rules + AI_RULES.md; `.mice-split.json`; normalize CRLF/LF in `sha()` | modified | check_split_app 34/34 + changed QC 247/247 (Win) | f25ff8aa |

## Facts found
- 2026-12-14: `tools/split_app.py:138` (`sha()`) previously hashed raw bytes, so Windows `core.autocrlf=true` clones hashed CRLF differently from Linux LF `.mice-split.json` (ai-status dry-run showed `first: 14` instead of `7`, and subsequent syncs would falsely mark untouched text files `keep_edited`). Fixed by normalizing `\r\n` -> `\n` for non-binary files (`b"\x00" not in data`).
- 2026-12-14: 7 repos exist: mice-app-ai-status/-tv/-camera/-lab-test/-gacha (public), mice-app-faces/-voice (private). Every one is behind main: apps/<id> changed 1-3 times on main since its last sync (REST commits?path=apps/<id>).
- 2026-12-14 DATA LOSS: in the 5 public repos, PR #1 (full shared rule set + AI_RULES.md, merged 2026-12-10 15:51Z) and the auto-merge workflow were wiped by the 2026-12-11 `publish_split.py --update` commit ("Update from final_proj_mice template", e.g. ai-status 0b40b0a: AGENTS.md -258, AI_RULES.md deleted, auto-merge.yml deleted). Cause: update() deletes every file of the repo and copies a fresh build; anything the repo owns that the build does not make is lost. faces/voice (split 2026-12-11) still have their own PR #1/#2 work.
- update() also pushes straight to the split repo's `main`, against rule 11 of the repo's own rules.
- Hub already loads external apps: `main_python/extensions.py` (`mice-app.json`, update = `git pull --ff-only`), `main_python/alone.py` (`--alone <id>`, `alonePort`, `caps`), `peers.py` (find neighbours by caps). So the split reuses these; no new loader.
- `apps/studio` is only app.json + help + lang. Nong Studio's UI is inside `main_python/web` hub.html (built from parts/) + `hub_api_studio.py`; it is the hub's UI, not an app folder.
- `apps/voice` and `apps/faces` use `sys.path.insert` into `main_python/` and `tools/` (voice/service.py:98-106, faces/look.py:31, rules.py:35, ov_session.py:39, service.py:112,184). Must be removed before they can leave.
- ai-status, gacha, tv, camera, lab-test, all-jao, photobooth-apoe have no such imports. photobooth/all-jao/faces partners are friend code: not ours to move.
- Camera sharing today: `main_python/cam_relay.py` (one board connection, many viewers).
- New GitHub repos can only be created PRIVATE from the cloud box (tool rule); the public flip is a one-click owner step.

## Design (advisor-reviewed, Opus 2026-12-10)
1. `mice-core` (small repo, pip-installable, pinned by tag in each app's `requirements.lock`): app.json/mice-app.json schema+loader, peers.py + caps protocol, cam-client, lang loader, shared/web assets as data. Rule: 2+ apps must use a thing before it enters core. Not a submodule, not a synced copy.
2. `mice-devkit` (separate repo, dev dependency, pinned): one CLI for qc, systems (code map), lang, changelog, rules build, help build + ONE reusable GitHub workflow every repo calls. Each app repo keeps only its data: `docs/systems.json`, `qc/checks/` app-specific, `docs/ai_rules/parts/local.md`. `check_rules_fresh` fails on stale generated rules. Secret/email/public-repo check comes from devkit.
3. Order: pilot ai-status (or gacha), then tv, camera, lab-test, then faces, voice last. Before each split remove sys.path hacks in the monorepo first. Split with `git filter-repo --path apps/<id>` (keeps history). Nong Studio stays in the hub for now (it is the hub UI); apps/studio stub becomes a launcher entry. Hub repo = remainder (main_python, firmware, installer).
4. Cameras: one `cam-client` interface in core. Under hub: ask peers for cap `camera`, read the hub relay stream. Standalone: open the device itself with an in-process relay, register cap `camera`; whoever holds the cap owns the device; alone apps hand off when the hub starts. QC check: no cv2/UVC open outside cam-client.
5. Risks: version skew (add `core`/`api_version` range in mice-app.json, extensions.py warns); installer cloning ~10 repos (pin tags in a hub manifest, rollback on fail); PyInstaller cannot import app code not in tree (apps stay separate processes); core growing into a monolith; cross-repo protocol changes need N PRs (version peers protocol, one-release compatibility).

## Design additions (user 2026-12-10, coordinator relay)
- Language: one choice. Done in PR 388: /api/lang + peers.py lang.json; every picker POSTs, a loading page adopts a newer pick (shared/web/mice-lang.js). Alone apps keep their own picker (same file).
- Camera: a separate small CAMERA SERVICE app (apps/camera, cap `camera`) owns the device/relay; hub and every app read from it directly. If it is not running, an app alone opens the camera itself and becomes the owner. Already half there: peers.py claim_camera / camera_owner / release_camera (one owner per device) and cam_relay.py. Advisor (Opus) said the same (whoever holds the cap owns the device); no real problem found. Work left: cam-client in core + QC check that nobody opens a device outside it.
- Help: every app has its own Help (4 langs + screenshots); split_app.py refuses an app without it. Done: ai-status, lab-test, photobooth-apoe, help. Present: camera, faces, gacha, tv, voice.

## Done
- 2026-12-14 gemini:ai-watch (branch claude/split-sync-safe-1214, PR #498): fixed cross-OS CRLF/LF hash mismatch in `tools/split_app.sha()` + added CRLF checkout regression test in `qc/checks/check_split_app.py` (sabotage 3/3 caught). Verified on real Windows: `qc/run_qc.py --changed --quiet` 247/247 pass; 7-repo `--update` dry-run on Windows (`ai-status` 7, `tv` 14, `camera` 15, `lab-test` 6, `gacha` 6, `faces` 7, `voice` 12 in `first`; 0 deletes). Kept PR #498 as Draft (no auto-merge, ask before ready).
- 2026-12-14 claude:split-sync-1214 (branch claude/split-sync-safe-1214): sync made safe, full rule set built in. Dry run (plan_update against fresh clones of the 7 repos): nothing of a repo's own would be deleted; every repo gets AI_RULES.md back, the 5 public ones get auto-merge.yml back; 6-15 files per repo replaced (first sync with a record).
- tools/split_app.py + tools/split_template/ + config/split_apps.json + qc/checks/check_split_app.py. Pilot ai-status: tree passes its own qc/run_qc.py and `python run_alone.py` serves it from the pinned core (cloud box only, not real laptop). Sabotage 1/1 caught; check_split_app green.
- Gap: ai-status has no Help of its own (it uses the hub section 'hub').

## Next
00. 2026-12-10 round 2: faces + voice trees built (wave 3, config note replaces the todo). faces cannot run alone by design (needs the friend's Reconize; run_alone says so). voice serves alone (tested in cloud). Laptop: `python tools/publish_split.py --apply --wave 3` creates mice-app-faces / mice-app-voice (private); then `--update --apply` for the other 5.
0. DONE 2026-12-10: 5 private repos exist (mice-app-ai-status/-tv/-camera/-lab-test/-gacha), CI workflow pushed, green. Cloud session has push access to them via add_repo (access=push).
0b. Installer: add an `ourApps` step (clone repo into <root>/apps-ext/<id>, register via tools/add_app.py). TRAP: a shipped app and an extension with the same id clash; keep the monorepo copy until the extension path is proven on the laptop, then drop it from apps/. Private repos need the installer's GitHub sign-in flow (FriendApps step does it) until the owner makes them public.
0. Create private repo mice-app-ai-status (re-run tools/split_app.py), add installer clone entry; then waves 2-4 per config/split_apps.json.
1. Build `mice-devkit` out of tools/ (systems, lang, changelog, rules, qc harness) inside the monorepo as `tools/devkit/` first, no behaviour change.
2. Build `mice-core` package folder in monorepo (`core/`), move peers/cam-client/schema there with tests.
3. Pilot: export ai-status via `tools/split_app.py` into a temp tree, run its QC alone, then create private repo, push, add installer clone entry in config/install.json + hub manifest.
4. Repeat per app in the order above. Laptop test only; never NUC.

## Blocked
- 2026-12-10: the cloud session cannot create GitHub repos (gh api user/repos refused). Run `python tools/publish_split.py --apply` on the laptop (gh signed in): creates 5 PRIVATE repos (ai-status, tv, camera, lab-test, gacha). Then add installer clone entries.
- PR 384 (code map) not merged yet.
- Creating repos needs the repo attached to this session (add_repo) after creation.
