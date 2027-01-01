# Web pages: stop Thai text showing when English is selected

Owner: gemini
Queue-reason: repair_pr
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-20270101133538
Lease-until: 2027-01-01 14:20 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 13:35 +0700
Branch: codex/web-lang-mix
Last commit:
Plan:
Kind: project

## Goal
The user wants every web page to look good and be free of bugs (user 2026-12-31). Found on a demo hub with
English selected: Thai text still shows on several pages. Every page must follow the selected language in all
four languages (th, en, zh, ja).

## Requirements and decisions
- 2026-12-31 user: fix bugs on every app page, modern look, work split across AIs.
- Not yours: shared/web/ (claude, shared look), apps/faces/enroll.html (another thread), the Hub-opens-guest
  bug and the Apps Script page (other threads), apps/voice, room, ai-status, all-jao, faces (task web-empty-states).
- Never open a real camera. No rewrite in React or Rust.

## Doing now
Seen: apps/lab-test (title status, "รีเฟรช", the whole test list), apps/gacha (quick event presets box),
Hub Home tools section (heading "เครื่องมือ", tool descriptions, "เปิดหน้ากิจกรรม"), Studio head button
"เปิดผลงานพร้อมเพลง". Find how other strings are translated (shared/web/MICE-lang.js and shared/web/lang),
use the same way, edit only sources (parts/, html_parts/, app_parts/), run python tools/build_web.py.
Check: screenshot each page on a demo hub (tools/web_look.py shoot) at 390 and 1280 px in en and th, then
python qc/run_qc.py --changed --quiet. One PR, change-log entry with the Web skills and Web proof lines.

Files in this fix (why and how checked):
- `apps/gacha/index.html`: route preset names/fields through `MICELang.say`; checked in en/zh/ja via Playwright preset click and `web_look`.
- `apps/gacha/lang/en.json`, `apps/gacha/lang/ja.json`, `apps/gacha/lang/zh.json`: preset translations; checked with `lang.py` and browser probe.
- `apps/lab-test/index.html`: route run messages through `MICELang.say`, change `#labOut` from `<pre>` to `<div role="log">` so `MICE-lang.js` translates its placeholder, and read `MICELang.current()` in `nameOf()`; checked in en/zh/ja via Playwright and `web_look`.
- `apps/lab-test/lang/en.json`, `apps/lab-test/lang/ja.json`, `apps/lab-test/lang/zh.json`: run message translations; checked with `lang.py` and browser probe.

Cross-app reason: Both apps/gacha and apps/lab-test share the same language-following fix from the demo hub audit (no Thai leftovers when en/zh/ja is selected).
UI impact: unchanged - Thai source copy stays the same; this fix only adds en/ja/zh translations and routes existing Thai strings through MICELang.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| apps/gacha/index.html | preset fields via MICELang.say | committed | en/zh/ja Playwright probe + web_look | a1bf45c7 |
| apps/gacha/lang/en.json | preset translations | committed | lang.py check | a1bf45c7 |
| apps/gacha/lang/ja.json | preset translations | committed | lang.py check | a1bf45c7 |
| apps/gacha/lang/zh.json | preset translations | committed | lang.py check | a1bf45c7 |
| apps/lab-test/index.html | run messages via say; #labOut div[role=log] so MICE-lang translates placeholder; nameOf uses MICELang.current() | uncommitted | en/zh/ja Playwright probe + web_look | uncommitted |
| apps/lab-test/lang/en.json | run message translations | committed | lang.py check | a1bf45c7 |
| apps/lab-test/lang/ja.json | run message translations | committed | lang.py check | a1bf45c7 |
| apps/lab-test/lang/zh.json | run message translations | committed | lang.py check | a1bf45c7 |
| docs/changelog/entries/2026-12-31-web-lang-mix.md | add Web skills and Web proof lines | uncommitted | pending QC | uncommitted |
| docs/changelog/looks/web-lang-mix.json | web_look en shots (4 pages, 390+1280) + cross-vendor review & answers | uncommitted | reviewed by codex/claude (0 language-mix notes; 8 pre-existing answered) | uncommitted |

## Facts found
- Before screenshots: taken by claude on 2026-12-31 on a demo hub (web_look.demo_hub).
- Earlier commit a1bf45c7 fixed Lab Test run messages and Gacha preset fields + en/ja/zh packs; PR #766 opened, conflicting on generated files docs/CHANGELOG.md, docs/PLAN.html, docs/plan_state.js.
- Remaining root cause found with Edge Playwright probe: `#labOut` in `apps/lab-test/index.html` was `<pre>`, which `shared/web/MICE-lang.js` skips (`SKIP.PRE = 1`), so `"เลือกการทดสอบด้านบนเพื่อดูผลลัพธ์"` stayed Thai in English mode.
- Also `nameOf(item)` read `localStorage` directly instead of `MICELang.current()`, missing Hub default and locked-app language.
- Hub Home (`/?hubTab=tools`), Studio (`/studio/`), and Gacha (`/app/gacha/`) already show 0 Thai UI leftovers in `en`, `zh`, and `ja` (remaining Thai strings in `.texts.json` are hidden multilingual voice-keyword input values).
- Clicking Gacha preset `giveaway` sets `evName='Souvenir giveaway'` (en), `'纪念品赠送'` (zh), `'記念品プレゼント'` (ja) with 0 Thai in `#presetNotice`.
- Visual check of `web_look` English screenshots (`p1-desk.png`–`p4-desk.png`): all 4 pages render cleanly in English, 0 overflow, 0 console errors.

## Done
- Audited all 4 target pages (`/`, `/?hubTab=tools`, `/studio/`, `/app/lab-test/`, `/app/gacha/`) in `en`, `zh`, `ja` at 390 and 1280 px via Edge Playwright.
- Fixed `apps/lab-test/index.html`: changed `#labOut` from `<pre>` to `<div class="lab-log" role="log">` and updated `nameOf()` to use `MICELang.current()`.
- Re-shot `web_look` in English (8 shots, 0 overflow, 0 console errors) and visually verified `p1-desk.png`–`p4-desk.png`.
- Added mandatory `Web skills:` and `Web proof:` lines to `docs/changelog/entries/2026-12-31-web-lang-mix.md`.
- Merged `origin/main` cleanly, rebuilt `docs/CHANGELOG.md`, fixed CI gates (`check_plan_first`, `check_ui_needs_lang`, `check_one_app_per_pr`), added `Not run:` to PR #766 body, and passed GitHub `full-qc` (`linux 1-8` + `windows`) on `c9cfd40e`.

## Next
1. Re-run fresh GitHub CI with the updated PR body (`Not run:` line), then label `auto-merge` on PR #766 once green and verify merge.

## Blocked
- nothing

## Status check
- 2027-01-01 14:02 +0700 (gemini): error: conversation "auto-20270101133538" not found
- 2026-12-31 19:05 +0700 (claude_agy): error: conversation "auto-20261231184407" not found
