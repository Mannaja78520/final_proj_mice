# Trial design skills on ai-status page, then theme builder + linked themes

Owner: claude-cloud:theme-builder-1214
Conversation: Claude Duet thread cmsg_01RsbDF9jYG35hdfAtqcvJDhY9qBjUKaGVDyH5fzqVk7Pm
Lease-until: 2026-12-14 16:00 +0700
Status: doing
Updated: 2026-12-14 12:25 +0700
Branch: claude/theme-builder-1214
Last commit: this checkpoint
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
2026-12-14: building the theme builder in `main_python/web/home/parts/themes.js` (new ThemeBuilder class beside ThemeGallery), its markup in `parts/settings.html`, styles in `home/style.css`, Thai/zh/ja texts, Help. Save goes through the existing `/api/themes/install` (bare theme.json, contrast checked by `theme_packs.py`), so no backend change.

## File status
Baseline: ab9b602f (origin/main 2026-12-14)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/web-design-skills-1210.md` | claim, decisions, plan | written | not run | this checkpoint |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">


## Plan notes (user 2026-12-10, paused until split-apps PR 388 lands)
Part 1 (done, this PR): frontend-design/Design/Playwright plugins NOT available in the session (only Canva); design pass done by hand on apps/ai-status, before/after shots in /tmp (desktop+phone, light+midnight), load within noise; rule added to docs/ai_rules/architecture_and_ui.md. Next: apply to other pages in later PRs.
Part 2 (own PR, after 388): theme builder + linked themes.
- Always `git pull --ff-only` every repo (ours + friends) before editing.
- Builder: admin picks colours/fonts in a simple screen, previews, saves a named theme (existing themes.css tokens; installable packs already exist: main_python/theme_packs.py, hub_api_themes.py, home/parts/themes.js).
- Two kinds: (a) default theme, (b) session/event theme that applies for one event session then reverts.
- Linking OPTIONAL per app: "follow hub theme" switch in each app's admin; ours default ON, friends (APOE, All-Jao) default OFF; each app's admin can still edit its own theme. Same mechanism as linked language (shared/web/mice-lang.js). Shared theme code lives in the shared package from 388.
- Language stays always linked.
- Evaluate: if linking is not good, drop it and keep per-app themes.
