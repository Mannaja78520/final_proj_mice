# Gemini: language parity per app (th/en/zh/ja)

Owner: gemini:gemini-lang-parity-1210
Updated: 2026-12-11 03:21 +0700
Status: doing
Lease-until: 2026-12-11 04:06 +0700
Conversation: gemini-lang-parity-1210
Queue: manual. Tier: simple.

## Doing now
Step 8: Pushing branch `claude/gemini-lang-parity-1210` and opening draft PR.

## Task
1. Run `python tools/lang.py list`. Find every app (not shared, not Photobooth) with missing texts in th/en/zh/ja.
2. Fill missing entries in `apps/<app>/lang/<code>.json` with draft translations. Keep existing entries unchanged. Keys are the English texts (th.json) or Thai texts (en.json).
3. Mark every new draft for human review: list the touched files in the PR body under "Drafts for review".
4. Skip Photobooth and any friend repo.
5. Help parity: if you add a visible text, add its Help entry in all 4 languages in `main_python/web/help/parts/`. Build with `python tools/build_web.py`. Never hand-edit built `help.html`.
6. Add one change-log entry: `python tools/changelog.py new lang-parity-gaps "Fill missing app language texts (draft)" --kind improved --area lang`, then `python tools/changelog.py build`.
7. Run `python qc/run_qc.py --changed --quiet` and fix any red before push.
8. Push branch `claude/gemini-lang-parity-1210`, open a draft PR. Add label `auto-merge` only when scoped QC is green. Never push to main. Never use --no-verify.

## Rules
Read `AI_RULES.md` first. Update `## Doing now` before each step and push a WIP commit each step.

## Done
- [x] Gaps filled (drafts listed: `apps/all-jao/lang/ja.json`, `apps/all-jao/lang/zh.json`)
- [x] Changelog entry
- [x] Scoped QC green
- [ ] PR opened

## Next
Report the PR link and what was not run.
