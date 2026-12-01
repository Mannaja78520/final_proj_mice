# Open friend's deployed web apps (APOE) from the hub

Owner: claude (thread "Open friend's deployed web apps from hub")
Updated: 2026-12-01 18:15 +0000
Branch: claude/project-thread-rwrido
Last commit: this checkpoint
Plan: web-apps (added on this branch)

## Goal
User 2026-12-01: friend's newest site github.com/Kittifirst/APOE (deployed,
updates itself on push). NEVER touch their repo. Open it from our hub and
support this kind of app in general. With no internet say "no internet" in
plain words (not just an error); apps that need no internet open as usual;
it must be checkable.

## Doing now
Open draft PR; send full QC + real-site look (APOE in hub) to the PC.

## File status
Baseline: 852fc5a (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/web_apps.py` | new: WebApps list + check (ready/local/no-internet/site-down/not-running) | done | check_web_apps quick PASS 27/27 (cloud) | this checkpoint |
| `config/web_apps.json` | new: APOE entry | done | check_web_apps | this checkpoint |
| `main_python/main.py` | import web_apps, WEB_APPS, hub_apps adds cards (3 small hunks, far from PR #299's hunk) | done | check_web_apps | this checkpoint |
| `main_python/hub_api_apps.py` | /api/web-apps, /api/web-apps/check; /api/apps passes web + needs_internet | done | check_web_apps | this checkpoint |
| `main_python/web/webapp/index.html` | new: the one page every online app opens through | done | browser pass: no-internet, site-down, open (framed), drop mid-use banner, LAN not-running, phone 390 (cloud, stand-in site) | this checkpoint |
| `qc/checks/check_web_apps.py` | new check | done | PASS 27/27; sabotage 5/5 caught | this checkpoint |
| `main_python/web/home/parts/tools.js` | tile shows live state (ready / no internet / site down) | done | browser pass th/zh/ja (cloud, stand-in site) | this checkpoint |
| `main_python/web/hub.html`, `main_python/web/help.html` | rebuilt by tools/build_web.py | done | build ok | this checkpoint |
| `main_python/web/help/parts/hub.html` | Help card #web-apps | done | check_help_links/topics PASS | this checkpoint |
| `shared/web/lang/{th,en,zh,ja}.json`, `shared/web/lang/help/{en,zh,ja}.json` | page + Help texts in 4 langs | done | check_language PASS, browser th/zh/ja | this checkpoint |
| `docs/changelog/entries/2026-12-01-web-apps.md`, `docs/CHANGELOG.md` | entry | done | check_changelog | this checkpoint |
| `docs/systems.json`, `docs/systems/*.md` | hub-apps owns new files + check | done | check_systems PASS | this checkpoint |
| `docs/PLAN.html`, `docs/plan_state.js` | plan row web-apps doing | done | - | this checkpoint |

## Facts found
- APOE: GitHub Pages via .github/workflows/pages.yml; URL https://kittifirst.github.io/APOE/ (UPDATE-GOOGLE-SHEETS.md:45). No X-Frame-Options (framable). `?previewTheme=` only on localhost (app/themes.js:114). Uses Object.hasOwn (app/themes.js, app/site-design.js): breaks Chrome 75 TV -> friend list.
- tools/registry.py:91 apps(): `url` overrides path; main.py hub_apps() = registry + EXT.extra_apps() (+ WEB_APPS.cards() now).
- main.py /app/<id>/ serving uses app["dir"] + app["entry"]: web cards point dir at main_python/web/webapp so /app/apoe/ serves the shared page.
- Lang: page text in English is translated by shared/web/mice-lang.js (MutationObserver); keys in shared/web/lang/*.json.

## Done
- User 2026-12-02: browser floor Chrome 93. min_chrome in config (default 93); page shows 'browser too old' + 'Try to open anyway' (tested UA Chrome 75 in cloud). Shared memory browser-floor-chrome93.
- Core, page, tile chip, Help, 4 langs, changelog, check (+sabotage 5/5). check_extensions 'folder paths compare equal' fails on Linux on main too (pre-existing).
- Friend note: /mnt/project-files/friend_api/apoe_notes_2026-12-01.md (APOE uses ?. and Object.hasOwn: blank on Chrome 75 TV).

## Next
1. PC: git pull branch, full QC (`python qc/run_qc.py --quiet`), open hub /app/apoe/ against the real site, rebuild exe after merge.
2. Mark PR ready + label auto-merge when PC full QC green.

## Blocked
- nothing
