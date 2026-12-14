# Trial design skills on ai-status page, then theme builder + linked themes

Owner: claude-cloud:theme-builder-1214
Conversation: Claude Duet thread cmsg_01RsbDF9jYG35hdfAtqcvJDhY9qBjUKaGVDyH5fzqVk7Pm
Lease-until: 2026-12-14 16:00 +0700
Status: doing
Updated: 2026-12-14 13:20 +0700
Branch: claude/theme-builder-1214
Last commit: af9a5dda
Plan: web-design-skills-1210

## Goal
User 2026-12-10 (plan notes below): part 1 design pass on ai-status (done, PR #390), part 2 theme builder + linked themes.
User 2026-12-14 (Thai, via coordinator): send this task to the cloud: improve the ai-status UI and the theme builder, then run the browser check on the laptop later.

## Requirements and decisions
- 2026-12-14, user (coordinator relay): cloud does the code; real browser check runs later on the laptop. Draft PR, no auto-merge label.
- 2026-12-14, coordinator note: avoid clashing with open UI-pass PRs #491/#493/#494/#495 and #490 (language). #493 merged; #490 (hub default language + per-app language lock) is still open.
- 2026-12-14, this session (Claude), scope decision: this PR = theme builder on the hub Settings page only (make, preview, save, change an own theme; copy a built-in). Reason: part 2's 'default/event theme' and 'follow hub theme' per app use the same mechanism as linked language, which open PR #490 is rewriting (hub_api_peers.py, lang_settings.py, MICE-lang.js). Building them now would conflict with #490 and duplicate it. They stay as Next, after #490 lands.
- 2026-12-14, this session: ai-status part 1 already landed in PR #390 (2026-12-10). ai-status is also being split into its own repo by split-apps-repos-1210 (running in another cloud session now), so this PR does not touch apps/ai-status.
- Open (user): should 'follow hub theme' for friend apps (APOE, All-Jao) default OFF as the plan notes say? Plan notes say yes; no change asked.

## Doing now
2026-12-14: draft PR #501 open. Full QC run 1 (dd7ce9ce): linux 2 apt 403 before tests; linux 3 found preview word Start untranslated, fixed in acc6c48c. Merged main af9a5dda (#490, #491, #482, #500). Full QC run 2: linux 2 check_keyboard_only flagged More colours (summary inside the closed theme maker); the check exempted every summary, fixed to exempt only the summary of its own details. Waiting for Full QC on the new head.

## File status
Baseline: ab9b602f (origin/main 2026-12-14)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/web-design-skills-1210.md` | claim, decisions, plan | written | not run | this checkpoint |
| `main_python/web/home/parts/themes.js` | ThemeBuilder class; gallery reads all colours, Change button, refreshCss waits for the new sheet | committed | check_theme_packs 23/0 + node logic test; no browser | 2a90e743 |
| `main_python/web/home/parts/settings.html` | Make your own theme markup | committed | no browser | 2a90e743 |
| `main_python/web/home/style.css` | maker and preview styles (tokens only) | committed | no browser | 2a90e743 |
| `main_python/web/hub.html` | built by tools/build_web.py | committed | build ok | 2a90e743 |
| `main_python/web/help/parts/hub.html`, `main_python/web/help.html` | Help card 1++ Theme maker (Thai) | committed | build ok | branch |
| `shared/web/lang/{th,zh,ja}.json`, `shared/web/lang/help/{en,zh,ja}.json` | 47 hub texts (Start added after CI), 3 Help texts | committed | lang.py: zh/ja 1173/1173 | branch |
| `qc/checks/check_theme_packs.py` | maker pack installs, Change replaces, floors match, node logic | committed | 23/0, sabotage 1/1 | branch |
| `docs/changelog/entries/2026-12-14-theme-maker.md`, `docs/CHANGELOG.md` | entry + build | committed | not run | branch |
| `docs/systems/hub-themes.md` | traps | committed | systems.py build | branch |
| `qc/checks/check_keyboard_only.py` | closed-details skip: only a summary's own details exempts it | committed | node fake-DOM test 7/7; browser run in CI | branch |
| `docs/experiments/experiment-records.md` | 2026-12-14 record | committed | - | 9a4a63dc |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Theme choice is per browser (localStorage `MICE_theme`, shared/web/MICE.js MICEThemeManager). There is no hub-wide default theme yet; that is what 'default/event theme' + linking needs (server state like #490's language lock).
- `/api/themes/install` takes a bare theme.json (not only a zip) and replaces an installed pack with the same id (theme_packs.py install). The maker uses that; no backend change.
- Built-in CSS themes (indigo, midnight, carnival, daylight) define all 16 colours in shared/web/themes.css, so the maker can start from any theme.
- Cloud box: no Edge/Playwright browser, so 9 browser checks crash here (environment, not this change).

## Done
- Part 1: ai-status design pass, PR #390 (2026-12-10).
- 2026-12-14: theme maker on branch claude/theme-builder-1214 (draft PR): four colours on top, all 16 under More colours, live preview with real parts, five readability lines with theme_packs.py floors, Save via /api/themes/install, Change on installed themes, Start again. Verified: check_theme_packs 23/0, node logic test 16/16, QC --changed 2835/9 (9 = no browser here).

## Next
1. Laptop (user): open Settings > Make your own theme in Chrome 93+ at 1280 and 390, light and dark: preview follows the colours, a ✗ line blocks Save, Save + Use it now switches every app, Change replaces, phone has no sideways scroll, page console clean. Then `python qc/run_qc.py --changed --quiet` on the PC (browser checks).
2. After #490 lands: hub default theme + event theme (applies for one event session, then reverts) + per-app 'follow hub theme' switch (ours ON, APOE/All-Jao OFF), same mechanism as linked language. Own task/PR (split per app if needed).
3. Optional: download a made theme as a .micetheme file to share it.

## Blocked
- Linked themes wait on PR #490 (language lock mechanism). Real browser check waits on the laptop.


## Plan notes (user 2026-12-10, paused until split-apps PR 388 lands)
Part 1 (done, this PR): frontend-design/Design/Playwright plugins NOT available in the session (only Canva); design pass done by hand on apps/ai-status, before/after shots in /tmp (desktop+phone, light+midnight), load within noise; rule added to docs/ai_rules/architecture_and_ui.md. Next: apply to other pages in later PRs.
Part 2 (own PR, after 388): theme builder + linked themes.
- Always `git pull --ff-only` every repo (ours + friends) before editing.
- Builder: admin picks colours/fonts in a simple screen, previews, saves a named theme (existing themes.css tokens; installable packs already exist: main_python/theme_packs.py, hub_api_themes.py, home/parts/themes.js).
- Two kinds: (a) default theme, (b) session/event theme that applies for one event session then reverts.
- Linking OPTIONAL per app: "follow hub theme" switch in each app's admin; ours default ON, friends (APOE, All-Jao) default OFF; each app's admin can still edit its own theme. Same mechanism as linked language (shared/web/mice-lang.js). Shared theme code lives in the shared package from 388.
- Language stays always linked.
- Evaluate: if linking is not good, drop it and keep per-app themes.
