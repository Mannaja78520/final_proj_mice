# Camera UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: simple
Queue: auto
Conversation: user takeover 2026-12-13 (Codex out of tokens)
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-13 15:16 +0000
Branch: claude/ui-pass-camera-1213
Last commit: fc516ab3
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + `en.json` parity + Help 4 languages) and `impeccable`/`animation-performance` design pass on `apps/camera/`.

## Requirements and decisions
- 2026-12-12 gemini (PR #472): queued this task: 4 languages static+dynamic, en.json parity, Help 4 languages, design/motion pass.
- 2026-12-13 user (Claude project chat): take the UI pass for Hub, TV, Camera, Gacha as separate task/branch/PR per repo rules; check board, GitHub, leases and finished work first; steps needing a real PC, camera or robot are reported untested.
- 2026-12-13 claude: lease from codex ended 2026-12-12 23:03 +0700 with no commit, branch or PR (checked by REST); taken. Header Branch was gemini/ui-queue-batch1-1212 (merged PR #472, only queued the task), reset so sync writes this branch.
- 2026-12-13 claude: no apps/camera/lang/en.json. Camera pages have no Thai text, so en.json would map English to itself, which MICE-lang.js ignores (shared/web/MICE-lang.js:30 returns null when a text translates to itself). apps/faces/lang/en.json is such a no-op file.
- 2026-12-13 claude: no change to app.json language fields or shared/web/MICE-lang.js (lang-default-rollout-1213 owns those).
- 2026-12-13 user (Codex dispatch): resume unattended, commit and push each step, and close as done or blocked. Windows Edge is available for isolated checks.
- 2026-12-13 user (Claude project chat, main timeline, 22:04 +0700): Codex ran out of tokens; Claude takes this task over and finishes it. Codex's live lease (codex:ai-watch, to 22:47 +0700) is overridden on that word; Codex's commits on this branch changed only this file and are kept.
- 2026-12-13 user (same message): yes to installing a test browser in the cloud session. Result: this cloud session blocks browser downloads (PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1, download host set to an unreachable address, /opt/pw-browsers empty), so no browser was installed; the browser checks run only in GitHub CI (Chrome).
- 2026-12-14 user chat: finish all pending non-lab laptop tasks and verify 4-language UIs with real browser evidence.

## Doing now
Done — Windows Edge 4-language browser verification passed 32/32; PR #493 ready with auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/help/en.html` | watch-window language sentence | modified | not run | 9081d1e0 |
| `apps/camera/help/ja.html` | watch-window language sentence | modified | not run | 9081d1e0 |
| `apps/camera/help/th.html` | watch-window language sentence | modified | not run | 9081d1e0 |
| `apps/camera/help/zh.html` | watch-window language sentence | modified | not run | 9081d1e0 |
| `apps/camera/lang/ja.json` | +5 texts | modified | not run | 9081d1e0 |
| `apps/camera/lang/th.json` | +5 texts | modified | not run | 9081d1e0 |
| `apps/camera/lang/zh.json` | +5 texts | modified | not run | 9081d1e0 |
| `apps/camera/watch.html` | loads /MICE-lang.js | modified | not run | 9081d1e0 |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | 9081d1e0 |
| `docs/changelog/entries/2026-12-13-camera-ui-pass.md` | change log entry | added | not run | 9081d1e0 |

## Facts found
- apps/camera/index.html is built from index.template.html + app.js (tools/build_web.py:69); edit those, not index.html.
- apps/camera/watch.html loads only /mice.css: no MICE-ui.js, so MICE-lang.js (added by MICE-ui.js:779) never ran there.
- main_python/main.py:2394 + lang_packs.merged: /lang/<code>.json?page=<path> lays the app's own pack over the shared pack.
- config/cameras.json kind labels and hints are already in shared/web/lang packs.
- No motion in Camera CSS; global prefers-reduced-motion rule is shared/web/MICE.css:284. watch.html black background is deliberate (video viewer).

## Done
- 2026-12-13: Camera changes pushed in 9081d1e0 and draft PR #493 opened. Prior cloud QC reported 906 passes and two unavailable browser checks.
- 2026-12-13: watch window language, 5 texts, Help sentence (see File status).
- 2026-12-14: verified `apps/camera/index.html` and `apps/camera/watch.html` in Windows Edge (`msedge` headless via Playwright) across 4 languages (`en`/`th`/`zh`/`ja`) × 2 viewports (`1280x800`, `390x844`) × 2 themes (`light`, `dark`): 32/32 passed, 0 horizontal overflow, 0 console/page/HTTP errors.

## Next
- Wait for GitHub `full-qc` + `auto-merge` on PR #493.
- Untested here: real camera board, USB webcam, old Android TV for watch.html.

## Blocked
- None.
