# Rules and config agree; real model and tokens are recorded

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation:
Lease-until: 2026-12-23 20:03 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 19:18 +0700
Branch: claude/rule-clarity-1223
Last commit: -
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
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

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
