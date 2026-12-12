# Department rule pack: UI, web, Help, browser floor, and design pass

Read before editing any web screen (`hub-web`, `shared-web`, `app-*`, `prasan`, `friends`).

- No duplicate functions (user 2026-12-09): `rg` for existing helpers and reuse them; never write a second copy inside one app (each app runs standalone, so apps do not share files). Keep hot paths fast.
- Strict OOP & config-driven: reusable logic in small focused classes/modules; settings/lists/choices in `config/*.json` or registries.
- Never edit built web files (`hub.html`, `help.html`, `app.js`) directly; edit `parts/` (or `app_parts/`) and run `python tools/build_web.py`.
- Rule 11 Mandatory Help Parity & Sync (user 2026-10-25): whenever any feature, UI, workflow, or setting changes, update `help.html` and `main_python/web/help/parts/` in all 4 languages in the same step (internal-only changes need no Help update).
- Browser floor (user 2026-12-02): test everything from Chrome 93+ (`config/web_apps.json` `min_chrome=93`, `handoff/memory/browser-floor-chrome93.md`).
- Every screen is for a designer, not a programmer: read `docs/web_style.md` first; build from `shared/web/mice-ui.js`. Anything settable is clickable; plain words on the surface; technical detail behind the technical switch; simple on top, complete underneath (`check_designer_first`, `qc/data/designer_words.json`). Gemini designs visible surfaces; Claude builds and verifies logic.
- Design pass (user 2026-12-10/12): load `web-ui` and `motion` profiles from `config/skills_packs.json` (`impeccable` + `frontend-design`, `animation-performance` / `fix-layout-shift` / `review-animations` for short `prefers-reduced-motion` motion, `agent-browser` or Playwright to verify; `hyperframes` for HTML video). On a new PC, install missing packs/CLIs from `config/skills_packs.json`. Never override `themes.css` tokens, plain words, 4 languages + Help, Chrome 93+, no new library or font unless genuinely needed, page no slower.
- Token-saving web checks: verify 4-language strings, `scrollWidth <= innerWidth` (1280/390), `prefers-reduced-motion`, and console errors first with `agent-browser eval` / `get text` / `errors`; only capture/inspect screenshots for final before-and-after (desktop 1280 and phone 390, light and dark) and keep the change only if clearly better; record numbers in `docs/experiments/experiment-records.md`.
- Comments keep the WHY (~6 lines per block, 1 per line). Every formula has an entry in `docs/ref_data.js` (`check_ref`).
- Performance: run only one timing benchmark at a time through `.local/perf/BENCH_LOCK`; run nothing heavy while QC runs.
- Windows line endings: `write_text()` turns LF into CRLF; use `write_bytes()`, `open(..., newline="")`, or Edit tool to preserve line endings.
