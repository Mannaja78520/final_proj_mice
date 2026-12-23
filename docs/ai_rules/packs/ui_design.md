# Department rule pack: UI, web, Help, browser floor, and design pass

Read before editing any web screen (`hub-web`, `shared-web`, `app-*`, `prasan`, `friends`).

- No duplicate functions (user 2026-12-09): `rg` for existing helpers and reuse them; never write a second copy inside one app (each app runs standalone, so apps do not share files). Keep hot paths fast.
- Strict OOP & config-driven: reusable logic in small focused classes/modules; settings/lists/choices in `config/*.json` or registries.
- Never edit built web files (`hub.html`, `help.html`, `app.js`) directly; edit `parts/` (or `app_parts/`) and run `python tools/build_web.py`.
- Rule 11 Help parity: when visible functionality, workflow, user-facing text, UI or setting changes, update affected Help and four-language content together; internal-only changes need no Help update. Document legitimate cross-app and internal changes.
- Browser floor (user 2026-12-02): test everything from Chrome 93+ (`config/web_apps.json` `min_chrome=93`, `handoff/memory/browser-floor-chrome93.md`).
- Every screen is for a designer: read docs/web_style.md and shared web components; simple on top, full detail beneath, plain words and accessible controls. Any capable provider may design, implement and verify.
- Design pass (user 2026-12-10/12): load `web-ui` and `motion` profiles from `config/skills_packs.json` (`impeccable` + `frontend-design`, `animation-performance` / `fix-layout-shift` / `review-animations` for short `prefers-reduced-motion` motion, `agent-browser` or Playwright to verify; `hyperframes` for HTML video). `python tools/systems.py which <file>` prints the skills for a file. On a new PC, install missing packs/CLIs from `config/skills_packs.json`. Never override `themes.css` tokens, plain words, 4 languages + Help, Chrome 93+, no new library or font unless genuinely needed, page no slower.
- Web skills are mandatory, every time, without being asked (user 2026-12-18, all AIs). Call the skill (or read `~/.claude/skills/<name>/SKILL.md` / `.agents/skills/<name>/SKILL.md`) before the step, do not work from memory of it:
  1. Making or changing a screen: `webapp-design` + `impeccable` before the first edit.
  2. Making or changing motion: `animate` before writing it, `review-animations` before delivery.
  3. Checking, reviewing or QA of any web page (including "look at it", "ไล่เช็ค", "ตรวจเว็บ"): `agent-browser` to click through the real page, `break-ui` for worst-case data, `fix-layout-shift` for jumps.
  4. A branch that changes a screen (`.html`, `.css` or `.js`) writes two lines in its change-log entry; `check_web_skills` is red without them (user 2026-12-23):
     - `Web skills: <names>`: every skill of steps 1 and 3, plus step 2 when it adds motion. The list is `must_run` in `config/skills_packs.json`.
     - `Web proof: <page>, 390 and 1280 px, console errors <number>, <what was clicked>`: what a real browser showed.
     - `Web skills: none - <reason>` is only for a change nobody can see, such as a comment. Never name a skill that was not run.
  5. Look at it as a visitor would (user 2026-12-23, every AI; `check_web_look` is red without it). It can work and still look odd to a real customer. Run this after the last edit and after `python tools/build_web.py`:
     - `python tools/web_look.py shoot --page "/<page>"` takes real phone and desktop pictures of the new code. Use `--page "/x|click:#button"` to open the part that changed, and `--base <URL>` for a running app.
     - `python tools/web_look.py review --author <you> --about "<what the page is for, what changed>"` lets an AI of another vendor look as a first-time visitor.
     - Open the pictures yourself too. Fix what a customer would notice, and answer the rest with `web_look.py answer <n> "<reason>"`. An old flaw outside this change gets its own task and that is the reason. Stop after two rounds of fixing.
     - Commit the record in `docs/changelog/looks/`. Never write or edit it by hand.
     - Prasan and the friends' apps too (same user order): start that app with made-up data, then `python tools/web_look.py --repo <folder> shoot --base <URL> --page "/"`, and `review`, `answer` with the same `--repo`. A repo without `origin/main` also needs `--since <commit>`. For Prasan merge its main first, then shoot, and commit `tests/web_look.json` (its own test is red without it). For a friend's repo the record stays on this PC; write its result in the task before the push. Never send a picture with a real face, name or chat to another AI.
- Token-saving web checks: verify 4-language strings, `scrollWidth <= innerWidth` (1280/390), `prefers-reduced-motion`, and console errors first with `agent-browser eval` / `get text` / `errors`; take pictures only when the change is finished (step 5 above), not after every edit, and keep the change only if clearly better; record numbers in `docs/experiments/experiment-records.md`.
- Comments keep the WHY (~6 lines per block, 1 per line). Every formula has an entry in `docs/ref_data.js` (`check_ref`).
- Performance: run only one timing benchmark at a time through `.local/perf/BENCH_LOCK`; run nothing heavy while QC runs.
- Windows line endings: `write_text()` turns LF into CRLF; use `write_bytes()`, `open(..., newline="")`, or Edit tool to preserve line endings.
