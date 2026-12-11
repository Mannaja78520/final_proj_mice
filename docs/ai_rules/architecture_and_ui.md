## Code style, OOP, UI, Help, browser floor, and performance

- No duplicate functions (user 2026-12-09, all AIs): before writing a function, `rg` for an existing helper and reuse it; never write a second copy inside one app (a copy wastes tokens, review time and runtime). The same code in two different apps is fine: each app must run standalone, so apps do not share files. Two copies found: merge into one shared helper. Apps must be as fast as possible: no extra work on the hot path.
- Strict OOP & modularity (user 2026-10-24, all AIs): keep reusable logic in small, focused classes and modules (token-friendly). Never dump features into monolithic files (`main.py`). Reuse existing evaluators/interfaces; do not refactor unrelated code.
- Config-driven / nothing hardcoded (user 2026-10-21): settings, lists, and choices live in `config/*.json` or registries, one source with no copies. Test: can someone add the next one without opening code? Shallow beats clever; no layer that exists only to be a layer.
- Never edit built web files (`hub.html`, `help.html`, `app.js`) directly; edit their sources in `parts/` (or `app_parts/`) and run `python tools/build_web.py`.
- Rule 11 Mandatory Help Parity & Sync (user 2026-10-25, all AIs): whenever any feature, UI, workflow, or setting changes, update `help.html` and its sources in `main_python/web/help/parts/` in all 4 languages in the exact same step (internal-only changes need no Help update).
- Browser floor (user 2026-12-02): test everything from Chrome 93+ (`config/web_apps.json` `min_chrome=93`, `handoff/memory/browser-floor-chrome93.md`).
- Performance, quality, and real-time: run only one timing benchmark at a time through `.local/perf/BENCH_LOCK` in the main repo folder. Run nothing heavy (GPU models, big downloads) while a QC gate runs.
- Comments keep the WHY (~6 lines per block, 1 per line; long stories go in the QC check docstring). Every formula has an entry in `docs/ref_data.js` (`check_ref`).
- Windows line endings: `write_text()` turns LF into CRLF; use `write_bytes()`, `open(..., newline="")`, or the Edit tool to preserve line endings.

## Every screen is for a designer, not a programmer

Read `docs/web_style.md` first; build from `shared/web/mice-ui.js`. Anything settable is clickable; plain words on the surface; technical detail (addresses, ids, ports, errors, status codes) behind the technical switch; simple on top, complete underneath (Home / Modules). `check_designer_first` holds it (`qc/data/designer_words.json`). Gemini designs visible surfaces; Claude builds and verifies logic.
Design pass (user 2026-12-10, trial on `apps/ai-status`): for any new or restyled web screen, use the design skills when your session has them (`frontend-design` to compose, Design plugin for UX/accessibility review, Playwright to drive the page). They never replace the rules above: only theme tokens from `themes.css` (no raw colours), plain words, 4 languages and Help, Chrome 93+, no new library or font, page no slower. Shoot before and after (desktop 1280 and phone 390, light and dark) and keep the change only if clearly better; put the numbers in `docs/experiments/experiment-records.md`.
