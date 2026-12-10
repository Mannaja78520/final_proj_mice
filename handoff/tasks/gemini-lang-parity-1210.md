# Gemini: language parity per app (th/en/zh/ja)

Owner: claude-dispatch (dispatches Gemini, light tier)
Queue: manual. Tier: simple.

## Doing now
Gemini job: fill missing language texts for each app, then open one PR.

## Task
1. Run `python tools/lang.py list`. Find every app (not shared, not Photobooth) with missing texts in th/en/zh/ja.
2. Fill missing entries in `apps/<app>/lang/<code>.json` with draft translations. Keep existing entries unchanged. Keys are the English texts (th.json) or Thai texts (en.json).
3. Mark every new draft for human review: add the word `draft` to the file name list in the PR body. Do not touch `shared/web/lang/` unless a shared key is missing.
4. Skip Photobooth and any friend repo.
5. Help parity: if you add a visible text, add its Help entry in all 4 languages in `main_python/web/help/parts/` (rule 11). Build with `python tools/build_web.py`. Never hand-edit built `help.html`.
6. Add one change-log entry: `python tools/changelog.py new lang-parity-gaps "Fill missing app language texts (draft)" --kind improved --area lang`, then `python tools/changelog.py build`.
7. Run `python qc/run_qc.py --changed --quiet` and fix any red before push.
8. Push branch `claude/gemini-lang-parity-1210`, open a draft PR, add label `auto-merge` only when your scoped QC is green. Never push to main. Never use --no-verify.

## Rules (CLAUDE.md / AI_RULES.md)
Read `AI_RULES.md` first. Keep your file in `## File status`. Update `## Doing now` before each step and push a WIP commit each step.

## Done
- [ ] Gaps filled (drafts marked)
- [ ] Changelog entry
- [ ] Scoped QC green
- [ ] PR opened

## Next
Report the PR link and what was not run.
