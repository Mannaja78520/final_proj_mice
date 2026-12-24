# Send the newest rules and skills to every repo by itself

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 14:50 +0700
Branch: claude/share-rules-1224
Last commit:
Plan:

## Goal
The user, 2026-12-24 14:41, about the friend repos having the 10 December rules: "use the latest; why was it not sent along?"
Nothing in MICE ever sent rules or skills to other repos. Make it happen by itself every time they change.

## Requirements and decisions
- 2026-12-24 (user): the friend repos, Prasan and the split apps get the newest rules and skills.
- 2026-12-24 (user, earlier the same day): skills must work for every AI (Claude, Codex, Gemini).
- Standing rules: a friend repo's own rules come first and are never overwritten; no secrets; land by pull request, never push to main.
- 2026-12-10 (user): a split app carries its app rules with the full MICE rule file below. Kept: the text still comes from tools/split_app.py.

## Plan
1. `tools/share_rules.py`: for each repo in `config/shared_rules.json`, build the wanted files from `origin/main`, compare them with the
   repo's main by git blob id, and open or renew ONE pull request (branch `mice-sync/rules`, label `auto-merge`) only when something differs.
   A record in the repo (`.agents/mice-shared.json`) says what we wrote. A file edited in the repo is kept and named in the pull request.
   An entry file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) of a friend repo is only added when missing. App code is never touched.
2. Texts for friend repos live in `tools/shared_rules/`. Split apps use the text `tools/split_app.py` already makes (moved into one function).
3. `tools/split_template/run_qc.py` must not read the copied skills as app code (they hold example emails and scripts).
4. Trigger: `tools/rc_watchdog.ps1` starts `share_rules.py run` when `.local/share_rules_next` is missing or in the past (once an hour).
   No GitHub Action: it would need a stored key that can write to 13 repos. The PC's own `gh` sign-in is used.
5. `qc/checks/check_share_rules.py`: decision table on throwaway git repos with no network, and a reminder: when `docs/ai_rules/` changes, QC
   fails until the short friend text was looked at again (`share_rules.py confirm`).
Files: `tools/share_rules.py`, `config/shared_rules.json`, `tools/shared_rules/*`, `tools/split_app.py`, `tools/split_template/run_qc.py`,
`tools/split_template/RULES.md`, `tools/rc_watchdog.ps1`, `qc/checks/check_share_rules.py`, `docs/systems.json`, `docs/changelog/`.
Risks: overwriting a repo's own text (record + blob compare, unknown = keep); many small pull requests (one branch per repo, renewed);
a private file leaking (only listed paths of the public MICE main are read).
Done when: QC is green, a real run opens the 7 split-app pull requests, and a second run says every repo is up to date.

## Doing now
The files in the plan.

## Next
1. Second AI reads the plan, then build, test, pull request.

## Blocked
- nothing
