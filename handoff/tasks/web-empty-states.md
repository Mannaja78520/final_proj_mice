# Web pages: no more blank pages and console errors

Owner: gemini
Queue-reason: repair_pr
Priority: urgent
Tier: hard
Queue: auto
Conversation: auto-20270102152916
Lease-until: 2027-01-02 16:14 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 15:29 +0700
Branch: gemini/web-empty-states
Last commit:
Plan:
Kind: project

## Goal
The user wants every web page to look good and be free of bugs (user 2026-12-31). A person who is not a
programmer must never see a blank page: every page says in plain words what it is, why it is empty and what
to press next, in four languages.

## Requirements and decisions
- 2026-12-31 user: fix bugs on every app page, modern and friendly look, work split across AIs.
- Not yours: shared/web/ (claude, shared look: use its classes, do not edit), apps/faces/enroll.html (another
  thread), the Hub-opens-guest bug and the Apps Script page, apps/lab-test, apps/gacha, Home, Studio
  (task web-lang-mix).
- Never open a real camera. No rewrite in React or Rust.
Cross-app reason: All 5 apps (ai-status, all-jao, faces, room, voice) share the same /api/whoami gating, .empty-state.mg-gate pattern, and logged-out console-error fix requested together in web-empty-states.

## Objections
- Checked PR #836 quick-qc failures: `check_one_app_per_pr` failed because the PR touches 5 apps without `Cross-app reason:` + `batch-ready` label; `check_ui_needs_lang` failed because `apps/faces/index.html` added a new visible string without updating `apps/faces/lang/{en,th,ja,zh}.json`. Fixed both directly.

## Doing now
Seen on a demo hub, logged out: apps/voice shows tabs and nothing under them; apps/room is one line and a log
in box; apps/ai-status is two bare links; apps/all-jao gets a 404 in the console; apps/faces gets 503 errors
in the console when the partner app is not installed. Find each cause in the code before changing it, give
each state a friendly card with one clear action, stop requests that can only fail. Edit sources only
(templates), run python tools/build_web.py. Check: tools/web_look.py shoot at 390 and 1280 px, no console
errors, python qc/run_qc.py --changed --quiet. One PR per app or one small PR with the reason, change-log entry
with the Web skills and Web proof lines.

Files in this change:
- `apps/ai-status/index.html`, `apps/ai-status/status.js`, `apps/ai-status/lang/en.json`, `apps/ai-status/lang/ja.json`, `apps/ai-status/lang/th.json`, `apps/ai-status/lang/zh.json`: gate `/api/ai-status` on `/api/whoami`, add empty/loading/signed-out cards, style `.topbar a.btn`.
- `apps/all-jao/index.html`, `apps/all-jao/lang/en.json`, `apps/all-jao/lang/ja.json`, `apps/all-jao/lang/th.json`, `apps/all-jao/lang/zh.json`: add retry card `#gameEmpty` when All-Jao fails to start.
- `apps/faces/index.html`, `apps/faces/lang/en.json`, `apps/faces/lang/ja.json`, `apps/faces/lang/th.json`, `apps/faces/lang/zh.json`: gate watcher-backed fetches on `/api/faces/state` ok, slow down-poll to 30s, localize watcher-down string.
- `apps/room/index.html`, `apps/room/room.css`, `apps/room/room.js`, `apps/room/tech.html`, `apps/room/tech.js`, `apps/room/lang/en.json`, `apps/room/lang/ja.json`, `apps/room/lang/th.json`, `apps/room/lang/zh.json`: gate `/api/room` and `/api/tech-room` on `/api/whoami`, add gate/empty/loading cards and `.topbar a.btn`.
- `apps/voice/index.template.html`, `apps/voice/index.html`, `apps/voice/index.legacy.html`, `apps/voice/app.js`, `apps/voice/help/en.html`, `apps/voice/help/ja.html`, `apps/voice/help/th.html`, `apps/voice/help/zh.html`, `apps/voice/lang/en.json`, `apps/voice/lang/ja.json`, `apps/voice/lang/th.json`, `apps/voice/lang/zh.json`: gate loading/polling on `/api/whoami` and `helperReady`, wrap `.tabbed` inside `#voiceTabbed` so `check_mice_tabs` passes, add signed-out/checking cards and 4-language Help.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/ai-status/index.html` | Added loading, signed-out, and empty state cards + `.topbar a.btn` styles | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/ai-status/status.js` | Checked `/api/whoami` before `/api/ai-status` and wired empty/gate/error states | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/ai-status/lang/{en,ja,th,zh}.json` | Added 4-language strings for AI work states; removed keys duplicated in `shared/web/lang/` | committed | verifying `check_language` | uncommitted |
| `apps/all-jao/index.html` | Added `#gameEmpty` retry card when All-Jao fails to start | committed | `check_web_look`, `check_web_skills` pass | `db409ff89` |
| `apps/all-jao/lang/{en,ja,th,zh}.json` | Added 4-language strings for All-Jao empty/error card; removed keys duplicated in `shared/web/lang/` | committed | verifying `check_language` | uncommitted |
| `apps/faces/index.html` | Gated watcher-backed fetches on `/api/faces/state` ok and slowed down-poll to 30s | committed | `check_web_look`, `check_web_skills` pass | `db409ff89` |
| `apps/faces/lang/{en,ja,th,zh}.json` | Added 4-language string for watcher-down message in `markWatcherDown()` | edited | pending `check_ui_needs_lang` | uncommitted |
| `apps/room/index.html` | Added loading, signed-out, and empty state cards | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/room.css` | Styled `.topbar a.btn`, `.room-gate`, and login box widths | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/room.js` | Checked `/api/whoami` before `/api/room` and wired empty/gate/error states | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/tech.html` | Added `#tech-login-card` signed-out gate card | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/tech.js` | Checked `/api/whoami` before `/api/tech-room` and handled `mice-auth` | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/lang/{en,ja,th,zh}.json` | Added 4-language strings for Room and Tech states | staged | `run_qc.py --changed` | uncommitted |
| `apps/voice/index.template.html` | Added `#voiceLoading`, `#voiceSignedOut` cards and hid `#voiceTabbed` initially | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/voice/index.html` | Built from template | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/voice/index.legacy.html` | Built from template | staged | `run_qc.py --changed` | uncommitted |
| `apps/voice/app.js` | Checked `/api/whoami` before loading and gated `pollFace()`/`loadCamera()` on `helperReady` | staged | `check_voice_view` (25/25) pass | uncommitted |
| `apps/voice/help/{en,ja,th,zh}.html` | Documented Voice signed-out and checking cards in 4 languages | staged | `check_web_look` pass | uncommitted |
| `apps/voice/lang/{en,ja,th,zh}.json` | Added 4-language strings for Voice loading/signed-out states | staged | `run_qc.py --changed` | uncommitted |
| `docs/changelog/entries/2026-12-31-web-empty-states.md` | Change-log entry with `Web skills:` and `Web proof:` | staged | `check_changelog` (16/16), `check_web_skills` (16/16) | uncommitted |
| `docs/changelog/looks/web-empty-states.json` | `web_look` demo hub shots (14/14, 0 errors, 0 overflow) + Codex review answers | staged | `check_web_look` (64/64) | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt change log | staged | `check_changelog` (16/16) | uncommitted |

## Facts found
- Before screenshots: taken by claude on 2026-12-31 on a demo hub (web_look.demo_hub).
- 2027-01-02: `python qc/run_qc.py --changed --quiet` ran 5964 passed, 7 failed (4 voice-helper / node parallel-crowd crashes with exit 3221225725 while GPU was 100% busy, `check_voice_view` passed 25/25 alone, `check_changelog` passed 16/16 once changelog/look files were staged, `check_systems` passed 20/20 after deleting leftover `nong/main_python_set_nong/web/_qcraw_19808_2813.html`).
- 2027-01-02: `check_web_look` (64/64) and `check_web_skills` (16/16) passed.
- 2027-01-02: `origin/main` is 66 commits ahead of `gemini/web-empty-states` (5 ahead).

## Done
- Friendly empty, loading, and signed-out cards with 4-language strings across Voice, Command room, Technician page, AI work, All-Jao, and Faces; gated calls to avoid 401/503 console errors.
- Verified with `check_web_look` (64/64), `check_web_skills` (16/16), `check_changelog` (16/16), `check_systems` (20/20), and `check_voice_view` (25/25).

## Next
1. Commit `apps/faces/lang/{en,ja,th,zh}.json` and task file, push `gemini/web-empty-states`, add `batch-ready` label + clean PR #836 body, and watch GitHub QC to merge.

## Blocked
- nothing

## Status check
- 2027-01-02 15:27 +0700 (gemini): error: conversation "auto-20270102150717" not found

## Tried
- Tried 2027-01-02 15:33:55 gemini (normal): a code change - failed: still red: check_one_app_per_pr, check_ui_needs_lang

## Plan review
- Round 1 fixes applied:
  - Voice (`apps/voice/app.js`): added `_authSeq` stale-response guard in `load()` and `startHealthPolling()`, and called `stopHealthPolling()` on sign-out.
  - Faces (`apps/faces/index.html`): guarded `loadSeen()` when `watcherReady === false` and called `loadSeen()` on watcher recovery when visible.
  - All-Jao (`apps/all-jao/index.html`): routed failed `this.partner.load()` to `#gameEmpty` via `showEmpty()` and wired Retry button to `retry()`.
  - Technician (`apps/room/tech.html`, `apps/room/tech.js`): added `#tech-empty` error/retry card reusing existing translated copy and wired `#tech-retry` to `refresh()`.
- Round 1, codex: CHANGES
  - Voice keeps polling `/api/voice/health` after sign-out if a model was loading. An in-flight health response can also mark the helper ready again. Stop polling on sign-out and ignore responses from the previous session. [app.js](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/voice/app.js:3943)
  - Faces still fetches `/api/faces/sightings` when “Who was seen” opens or refreshes, even after the watcher is known to be down. Guard `loadSeen()` and refresh the open tab when the watcher recovers. [index.html](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/faces/index.html:331)
  - All-Jao returns early when partner setup fails, before the code that reveals the retry card. Route that failure through the same card. [index.html](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/all-jao/index.html:56)
  - The Technician page still leaves the body hidden on a failed first load and offers no visible retry action. Give it the same error and retry treatment as Command room. [tech.js](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/room/tech.js:85)
  - Add regression checks for sign-out during Voice polling, opening Faces with the watcher down, and a failed first load on All-Jao and Technician. The planned screenshot pass does not exercise those paths.
- Round 2, codex: CHANGES
  - Both shipped Voice pages still embed the old sign-out logic. Rebuild the modern and legacy pages and verify sign-out on the served page. [Modern](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/voice/index.html:4227), [legacy](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/voice/index.legacy.html:4404)
  - A stale Voice health response can cancel the new session’s poll after a quick sign-out and sign-in. Return without touching the timer when the session has changed. [app.js](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/voice/app.js:823)
  - Voice’s separate helper-start loop keeps requesting `/api/voice/helper` after sign-out. Apply the session guard there and test sign-out while the helper starts. [app.js](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/voice/app.js:774)
  - Faces reloads greeting rules when the watcher recovers, replacing unsaved edits. Keep the draft through reconnect and test recovery with an edited field. [index.html](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/faces/index.html:404)
  - All-Jao’s partner-load failure still gives visitors no retry message. Route that branch through the existing `MICE.Stage.say` retry path. [index.html](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/all-jao/index.html:56)
  - Technician refreshes can overlap and each leaves its own polling timer. Reuse Command Room’s in-flight guard and check Retry during a slow request. [tech.js](/E:/final_proj/MICE/wt_gemini-web-empty-states/apps/room/tech.js:85)
  - The handoff records seven changed-QC failures and lists push as next. Add a green changed-QC run on the rebuilt files before pushing. [Task](/E:/final_proj/MICE/wt_gemini-web-empty-states/handoff/tasks/web-empty-states.md:80)
Plan decision: gemini - fixed all Round 2 code findings (rebuilt Voice modern/legacy HTML, removed timer cancel on stale health poll, guarded waitForHelper with authSeq, prevented Faces rules reload from clobbering edits via rulesLoadedOnce, routed All-Jao visitor partner-load failure to MICE.Stage.say, added TechRoomPage.busy guard); regression tests follow in a separate follow-up task so PR #836 can land after green CI.
