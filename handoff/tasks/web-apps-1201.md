# Open friend's deployed web apps (APOE) from the hub

Owner: claude (thread "Open friend's deployed web apps from hub")
Updated: 2026-12-01 17:50 +0000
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
Help pages (4 langs), lang keys, hub tile status chip, changelog, systems.json.

## File status
Baseline: 852fc5a (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/web_apps.py` | new: WebApps list + check (ready/local/no-internet/site-down/not-running) | done | check_web_apps quick PASS 27/27 (cloud) | this checkpoint |
| `config/web_apps.json` | new: APOE entry | done | check_web_apps | this checkpoint |
| `main_python/main.py` | import web_apps, WEB_APPS, hub_apps adds cards (3 small hunks, far from PR #299's hunk) | done | check_web_apps | this checkpoint |
| `main_python/hub_api_apps.py` | /api/web-apps, /api/web-apps/check; /api/apps passes web + needs_internet | done | check_web_apps | this checkpoint |
| `main_python/web/webapp/index.html` | new: the one page every online app opens through | done | check_web_apps (static); browser not run | this checkpoint |
| `qc/checks/check_web_apps.py` | new check | done | PASS | this checkpoint |

## Facts found
- APOE: GitHub Pages via .github/workflows/pages.yml; URL https://kittifirst.github.io/APOE/ (UPDATE-GOOGLE-SHEETS.md:45). No X-Frame-Options (framable). `?previewTheme=` only on localhost (app/themes.js:114). Uses Object.hasOwn (app/themes.js, app/site-design.js): breaks Chrome 75 TV -> friend list.
- tools/registry.py:91 apps(): `url` overrides path; main.py hub_apps() = registry + EXT.extra_apps() (+ WEB_APPS.cards() now).
- main.py /app/<id>/ serving uses app["dir"] + app["entry"]: web cards point dir at main_python/web/webapp so /app/apoe/ serves the shared page.
- Lang: page text in English is translated by shared/web/mice-lang.js (MutationObserver); keys in shared/web/lang/*.json.

## Done
- Core + check (above).

## Next
1. Help 4 langs, lang keys, tile chip, changelog, systems.json, browser look, full QC on PC, PR + auto-merge.

## Blocked
- nothing
