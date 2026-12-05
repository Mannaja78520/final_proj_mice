# Resume Hub cold-start font work without changing partner apps

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-05 13:38 +0700
Status: doing
Updated: 2026-12-05 12:53 +0700
Branch: codex/hub-cold-font-1205
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Fix the intermittent cold-browser stall on Hub Home by using bundled fonts. Preserve partner apps and the original PR #359.

## Doing now
PR #375 is blocked by repeat Ubuntu Mesa package HTTP 404 in Linux shard 2. Bring over the previously tested APT refresh and dependency guard from 7cf687f8. RL and Voice wait until laptop work is complete.

## File status
Baseline: 5e9d436e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/changelog/entries/2026-12-05-hub-cold-font.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/experiments/2026-12-05_hub-cold-font.json` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/experiments/experiment-records.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/systems.json` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/systems/agents.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/systems/hub-web.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/systems/qc.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `docs/systems/shared-web.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `handoff/tasks/hub-cold-font-1205.md` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `main_python/web/help.html` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `main_python/web/help/parts/hub.html` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `main_python/web/home/index.template.html` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `main_python/web/home/style.css` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `main_python/web/hub.html` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `qc/checks/check_hub_font.py` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/mozilla-twemoji-colr.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/noto-cjk.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/notosansmath.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/notosanssymbols.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/notosanssymbols2.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/notosansthailooped.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/font_notices/twemoji-graphics.txt` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/lang/help/ja.json` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/lang/help/th.json` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/lang/help/zh.json` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `shared/web/mice-font.js` | Hub font patch | done | changed QC or evidence record | this checkpoint |
| `tools/build_page_font.py` | Hub font patch | done | changed QC or evidence record | this checkpoint |

## Done
- Added the bundled font only to Hub Home. Help is updated in four languages.
- Windows changed QC 2347/0. Font registration sabotage caught 1/1.
- 250 Edge cold starts, 125 each. Median 188 to 141 ms; both groups zero over 3 s. The intermittent stall was not reproduced.

## Next
- After GitHub QC, confirm the installed package and keep the original PR as historical WIP.
