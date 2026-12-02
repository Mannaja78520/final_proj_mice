# tier fix: Codex simple tier model + default tier simple

Owner:
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: <doing | done (done counts only when the Last commit is on origin)>
Updated: 2026-12-02 21:30 +0700
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

Owner: (unclaimed: run python tools/handoff.py check tier-fix-1202 --agent gemini, then claim with your agy conversation id)

## Goal
Light tier job. Budget: quick QC only, no full-QC loops (Claude runs full QC once), stop at the stop rule. Branch claude/tier-fix-1202 already holds the fix commit (config/ai_model_tiers.json: Codex simple = gpt-6.1-terra because gpt-6.2-terra is refused by a ChatGPT account (tested: 'model is not supported'); default_tier = simple for codex and gemini per the user's order; qc/checks/check_ai_model_tiers.py + docs/ai_rules parts + regenerated CLAUDE/AGENTS/GEMINI.md updated; changelog entry tier-model-fix). Finish: (1) run python tools/sabotage.py --check check_ai_model_tiers with two sabotages (config model back to gpt-6.2-terra; default_tier back to hard) and record 2/2 caught in this file; (2) git fetch, merge origin/main if the branch conflicts (regenerate with python tools/build_ai_rules.py, tools/changelog.py build, tools/systems.py build, never hand-merge generated files); (3) open a DRAFT PR (gh pr create --draft, body: what/why, changelog line, checks); Claude runs full QC once and sets ready + auto-merge.

## Doing now
(not started)
## Done
- Fix commit pushed (check_ai_model_tiers + read_rules + changelog + systems: 57 passed).
## Next
1. Sabotage proof, 2. merge main if needed, 3. draft PR.
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
