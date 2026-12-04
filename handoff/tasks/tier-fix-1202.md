# tier fix: Codex simple tier model + default tier simple

Owner: gemini
Conversation: 5d9222be-fd97-4fcd-bcf3-1cddf8bba84e
Lease-until: 2026-12-02 22:21 +0700
Status: doing
Updated: 2026-12-02 21:36 +0700
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

Owner: (unclaimed: run python tools/handoff.py check tier-fix-1202 --agent gemini, then claim with your agy conversation id)

## Goal
Light tier job. Budget: quick QC only, no full-QC loops (Claude runs full QC once), stop at the stop rule. Branch claude/tier-fix-1202 already holds the fix commit (config/ai_model_tiers.json: Codex simple = gpt-6.1-terra because gpt-6.2-terra is refused by a ChatGPT account (tested: 'model is not supported'); default_tier = simple for codex and gemini per the user's order; qc/checks/check_ai_model_tiers.py + docs/ai_rules parts + regenerated CLAUDE/AGENTS/GEMINI.md updated; changelog entry tier-model-fix). Finish: (1) run python tools/sabotage.py --check check_ai_model_tiers with two sabotages (config model back to gpt-6.2-terra; default_tier back to hard) and record 2/2 caught in this file; (2) git fetch, merge origin/main if the branch conflicts (regenerate with python tools/build_ai_rules.py, tools/changelog.py build, tools/systems.py build, never hand-merge generated files); (3) open a DRAFT PR (gh pr create --draft, body: what/why, changelog line, checks); Claude runs full QC once and sets ready + auto-merge.

## Doing now
Opening draft PR.
## Done
- Fix commit pushed (check_ai_model_tiers + read_rules + changelog + systems: 57 passed).
- Sabotage proof: `python tools/sabotage.py --check check_ai_model_tiers` caught 2/2 (`gpt-6.1-terra` -> `gpt-6.2-terra`; `default_tier` `simple` -> `hard`).
- Merged `origin/main` (`067820d7`), regenerated `ai_rules`, `CHANGELOG.md`, `systems`, quick QC 57 passed, 0 failed.
## Next
Claude runs full QC once and sets ready + `auto-merge`.
## Last commit
067820d7
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `config/ai_model_tiers.json` | Codex simple=`gpt-6.1-terra`, default_tier=`simple` | committed | `check_ai_model_tiers` + sabotage 2/2 | 067820d7 |
| `docs/ai_rules/workflow_plan_qc.md` | Merged `origin/main` + tier rule | committed | `check_read_rules` 57/57 | 067820d7 |
| `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Regenerated via `build_ai_rules.py` | committed | `check_read_rules` 57/57 | 067820d7 |
| `docs/CHANGELOG.md` | Regenerated via `changelog.py build` | committed | `check_changelog` 57/57 | 067820d7 |
| `handoff/tasks/tier-fix-1202.md` | Recorded sabotage 2/2, merge, quick QC | uncommitted | - | - |
## Result
Ready for draft PR; quick QC 57/57 green, sabotage 2/2 caught.
