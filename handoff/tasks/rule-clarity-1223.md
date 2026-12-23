# Rules and config agree; real model and tokens are recorded

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation:
Lease-until: 2026-12-23 20:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 19:28 +0700
Branch: claude/rule-clarity-1223
Last commit: 4ec41779
Plan: -

## Goal
Point 10 of the approved AI teamwork plan: record the model and tokens each CLI really used, make the tier effort match the rules, and remove rule texts that contradict each other.

## Requirements and decisions
- 2026-12-23, project thread, user approved all 10 points of the plan and asked to finish them.
- Hard and architect work starts at high effort. This replaces medium for hard work (user 2026-12-02 and 2026-12-11). Simple and normal keep low and medium.
- A value the CLI did not report is written as `unreported`, never guessed.
- `promote.py` and `tools/land.py` stay in the repo with their guards; the rules say they belong to the old copied tree `.staging/main` only.

## Doing now
Merge main, changed QC, independent review by Gemini, then the PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4f4ee0e3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.agents/skills/mice-verification/SKILL.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `.claude/agents/qc-runner.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `AGENTS.md` | generated | modified | --changed QC, GitHub QC | 5f3002a5 |
| `AI_RULES.md` | generated | modified | --changed QC, GitHub QC | 5f3002a5 |
| `CLAUDE.md` | generated | modified | --changed QC, GitHub QC | 5f3002a5 |
| `GEMINI.md` | generated | modified | --changed QC, GitHub QC | 5f3002a5 |
| `HANDOFF.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `config/ai_agents.json` | claude hard effort high | modified | --changed QC, GitHub QC | 5f3002a5 |
| `config/ai_model_tiers.json` | hard and architect start at high | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/CHANGELOG.md` | generated | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/COORDINATION.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/LAYOUT.md` | generated | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/ai_rules/packs/qc_and_merge.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/ai_rules/vendor/agents.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/ai_rules/vendor/claude.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/ai_rules/workflow_plan_qc.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `docs/changelog/entries/2026-12-23-ai-real-usage.md` | entry | added | --changed QC, GitHub QC | 5f3002a5 |
| `docs/changelog/entries/2026-12-23-ai-rule-clarity.md` | entry | added | --changed QC, GitHub QC | 5f3002a5 |
| `docs/systems/agents.md` | generated | modified | --changed QC, GitHub QC | 4ec41779 |
| `handoff/memory/codex-dispatch-visible.md` | text agrees with the rules | modified | --changed QC, GitHub QC | 5f3002a5 |
| `qc/checks/check_ai_dispatch.py` | tests | modified | --changed QC, GitHub QC | 4ec41779 |
| `qc/checks/check_ai_model_tiers.py` | tests | modified | --changed QC, GitHub QC | 5f3002a5 |
| `qc/checks/check_run_usage.py` | tests | modified | --changed QC, GitHub QC | 4ec41779 |
| `tools/gemini_dispatch.py` | event stream to plain log and usage file | modified | --changed QC, GitHub QC | 4ec41779 |
| `tools/layout.py` | worktree and PR text | modified | --changed QC, GitHub QC | 4ec41779 |
| `tools/limitwatch/completion.py` | passes the round start | modified | --changed QC, GitHub QC | 5f3002a5 |
| `tools/limitwatch/jobs.py` | real model, effort and tokens | modified | --changed QC, GitHub QC | 4ec41779 |


## Facts found
- Codex prints `session id:` in its log; the session file under `~/.codex/sessions` holds the model, effort and running token totals (totals cover the whole session, so a resumed run subtracts the earlier part).
- agy reports the model and tokens only with `--output-format stream-json`; plain text gives none.
- `main_python/` does not read `config/ai_model_tiers.json` or `config/ai_agents.json`, so MiceHub.exe needs no rebuild.

## Done
- Code, config, rules and tests written. Real runs: a Codex log gave gpt-6-luna, low, 1410597/1366239/7980 tokens; a Gemini run gave gemini-helium-low, 28804/23 tokens.

## Next
1. Follow the PR to merge, then `python tools/handoff.py tidy`.

## Blocked
- nothing
