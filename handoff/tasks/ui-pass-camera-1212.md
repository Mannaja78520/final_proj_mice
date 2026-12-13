# Camera UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:ai-watch
Tier: simple
Queue: auto
Conversation: codex dispatch
Lease-until: 2026-12-13 22:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 21:57 +0700
Branch: claude/ui-pass-camera-1213
Last commit: 11d61cc6
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + `en.json` parity + Help 4 languages) and `impeccable`/`animation-performance` design pass on `apps/camera/`.

## Requirements and decisions
- 2026-12-12 gemini (PR #472): queued this task: 4 languages static+dynamic, en.json parity, Help 4 languages, design/motion pass.
- 2026-12-13 user (Claude project chat): take the UI pass for Hub, TV, Camera, Gacha as separate task/branch/PR per repo rules; check board, GitHub, leases and finished work first; steps needing a real PC, camera or robot are reported untested.
- 2026-12-13 claude: lease from codex ended 2026-12-12 23:03 +0700 with no commit, branch or PR (checked by REST); taken. Header Branch was gemini/ui-queue-batch1-1212 (merged PR #472, only queued the task), reset so sync writes this branch.
- 2026-12-13 claude: no apps/camera/lang/en.json. Camera pages have no Thai text, so en.json would map English to itself, which MICE-lang.js ignores (shared/web/MICE-lang.js:30 returns null when a text translates to itself). apps/faces/lang/en.json is such a no-op file.
- 2026-12-13 claude: no change to app.json language fields or shared/web/MICE-lang.js (lang-default-rollout-1213 owns those).
- Open: browser for screenshots in the cloud session (asked the user 2026-12-13 20:55 +0700).

## Doing now
QC --changed, push, draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 11d61cc6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/help/en.html` | watch-window language sentence | modified | not run | uncommitted |
| `apps/camera/help/ja.html` | watch-window language sentence | modified | not run | uncommitted |
| `apps/camera/help/th.html` | watch-window language sentence | modified | not run | uncommitted |
| `apps/camera/help/zh.html` | watch-window language sentence | modified | not run | uncommitted |
| `apps/camera/lang/ja.json` | +5 texts | modified | not run | uncommitted |
| `apps/camera/lang/th.json` | +5 texts | modified | not run | uncommitted |
| `apps/camera/lang/zh.json` | +5 texts | modified | not run | uncommitted |
| `apps/camera/watch.html` | loads /MICE-lang.js | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-camera-ui-pass.md` | change log entry | added | not run | uncommitted |

## Facts found
- apps/camera/index.html is built from index.template.html + app.js (tools/build_web.py:69); edit those, not index.html.
- apps/camera/watch.html loads only /mice.css: no MICE-ui.js, so MICE-lang.js (added by MICE-ui.js:779) never ran there.
- main_python/main.py:2394 + lang_packs.merged: /lang/<code>.json?page=<path> lays the app's own pack over the shared pack.
- config/cameras.json kind labels and hints are already in shared/web/lang packs.
- No motion in Camera CSS; global prefers-reduced-motion rule is shared/web/MICE.css:284. watch.html black background is deliberate (video viewer).

## Done
- 2026-12-13: watch window language, 5 texts, Help sentence (see File status).

## Next
1. QC --changed, push, draft PR; browser check (4 langs, 1280x800 + 390x844, light/dark) if a browser is allowed.
2. Untested here: real camera board, USB webcam, old Android TV for watch.html.

## Blocked
- nothing
