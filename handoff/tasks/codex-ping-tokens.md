# Make the Codex availability check load as little as possible

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Kind: project
Conversation: direct-202612261541
Lease-until: 2026-12-26 16:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-26 15:41 +0700
Branch: claude/codex-ping-tokens
Tier: normal
Last commit: -
Plan: -

## Goal
The user (2026-12-26, project chat): "GPT has reset; whatever you said you would do with it, go ahead". Open item from the token thread: the Codex "is it usable" check still loads far more than the one word it needs (Claude's was fixed in PR 730).

## Requirements and decisions
- 2026-12-26, user (project chat): hand the open Codex items to Codex.
- 2026-12-26, plan: do not touch face boxes, Hub camera, voice, or local summary/model trials; other threads own them.

## Plan and ownership
1. Measure the current check from the same working folder AI Watch uses: input, cached and output tokens from the rollout token_count, not the CLI "tokens used" line.
2. Try smaller argv (empty working folder, --ephemeral, --ignore-rules, --ignore-user-config, --disable <feature>), at most 3 rounds, stop if gain < 2%.
3. Keep the smallest one that still logs in and still shows the usage-limit text when out of quota.
- Owns: config/ai_agents.json (codex ping only), tools/limitwatch/ if the folder must change, the matching check under qc/checks/, the change-log entry, docs/experiments/experiment-records.md.

## Acceptance
- Before and after token numbers recorded with setup and date.
- The new argv answers once for real; limit detection still covered by a check.
- QC --changed green, PR with label auto-merge merged.

## Doing now
Measure the current Codex check, then try smaller argv. Files: config/ai_agents.json (codex ping), its check under qc/checks. Checked by before/after token_count and QC --changed.

## File status
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/codex-ping-tokens.md` | task | done | not run | this checkpoint |

## Facts found
- 2026-12-26 15:37 +0700: baseline repo-folder ping (`gpt-6-luna`, prompt `ok`) followed repo instructions and launched a board command; stopped before completion. No rollout token_count was recorded. Do not repeat with unrestricted tools. Git worktree remained clean.
- 2026-12-26 15:38 +0700: empty temporary folder, `--ignore-user-config --ignore-rules --sandbox read-only`, same model and prompt: answered once; rollout token_count input 12274, cached 6272, output 15. This is not a completed repo-folder baseline.
- config/ai_agents.json codex "ping": codex exec --skip-git-repo-check -m {cheap_model} -c model_reasoning_effort=low {prompt}.
- 2026-12-26 one call from an empty scratch folder, gpt-6-luna: input 15150 (cached 11520), output 5. Not yet measured from the repo folder.

## Done
- nothing yet

## Next
1. Find a safe way to measure the repo-folder baseline without letting the ping execute project work; then test and implement isolated ping cwd, verify limit detection and deliver.

## Blocked
- nothing
