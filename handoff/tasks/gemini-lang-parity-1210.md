# Gemini: language parity per app (th/en/zh/ja)

Owner: gemini:gemini-lang-parity-1210
Last commit: 7228711c
Branch: claude/gemini-lang-parity-1210
Updated: 2026-12-11 04:23 +0700
Status: doing
Lease-until: 2026-12-11 05:08 +0700
Conversation: gemini-lang-parity-1210
Plan: -
Queue:
Tier: simple

## Doing now
Done: fixed `Queue: manual` -> `Queue:` (`check_handoff_fields` 34/0), merged `origin/main`, rebuilt `docs/systems/agents.md`, and verified `--changed` QC (87/0); pushing, confirming PR #391 ready + `auto-merge`, and releasing lease.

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

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c97d1ee4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/all-jao/lang/ja.json` | Fill missing ja translations (draft) | modified | quick QC 87/0 | 80598b7f |
| `apps/all-jao/lang/zh.json` | Fill missing zh translations (draft) | modified | quick QC 87/0 | 80598b7f |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | check_changelog + quick QC 87/0 | ae1fdf7b |
| `docs/changelog/entries/2026-12-10-lang-parity-gaps.md` | Changelog entry | added | check_changelog + quick QC 87/0 | 80598b7f |
| `docs/systems/agents.md` | Rebuilt systems map | modified | check_systems + quick QC 87/0 | 7228711c |

## Done
- [x] Gaps filled (drafts listed: `apps/all-jao/lang/ja.json`, `apps/all-jao/lang/zh.json`)
- [x] Changelog entry
- [x] Merged `origin/main` and fixed `check_handoff_first` + `check_systems` (`313 passed, 0 failed`)
- [x] Scoped QC green

## Next
Push branch, update PR #391 body, mark ready, add `auto-merge`, and release lease.
