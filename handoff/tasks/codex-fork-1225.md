# Codex helpers get a short brief, not the whole chat

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: project-thread-tokens
Lease-until: 2026-12-25 07:40 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 06:55 +0700
Branch: claude/codex-fork-1225
Last commit: -
Plan: -

## Goal
User 2026-12-25: find why AI token use spikes; fix real problems. This part: Codex copies the whole chat to its helpers.

## Requirements and decisions
- 2026-12-25 (user, via project thread): do not let Codex copy the whole chat to a helper; send a short brief with goal, files, must-not and done-when. Other token proposals wait for the user.

## Doing now
Rule in docs/ai_rules/vendor/agents.md, rebuild AGENTS.md, PR.

## File status
Baseline: origin/main at task start.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/vendor/agents.md` | own rule for spawn_agent | done | QC --changed | this checkpoint |
| `AGENTS.md` | generated | done | QC --changed | this checkpoint |
| `docs/CHANGELOG.md` | generated | done | QC --changed | this checkpoint |
| `docs/changelog/entries/2026-12-25-codex-no-history-copy.md` | entry | done | QC --changed | this checkpoint |

## Facts found
- ~/.codex/sessions, 2026-12-20: spawn_agent fork_turns "none" 1 call, not set 9 calls. Not set means a full copy.
- No documented config.toml key changes that default, so this is a text rule only.

## Next
1. After Codex is back (2026-12-27): count spawn_agent calls without fork_turns="none" and the first-call size of each helper.

## Blocked
- the real effect waits for Codex to be usable again
