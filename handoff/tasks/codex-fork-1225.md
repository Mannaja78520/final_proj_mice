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
Move the fork_turns rule in docs/ai_rules/vendor/agents.md to its own first bullet with a brief format (goal, files, must not, done when); rebuild AGENTS.md with tools/build_ai_rules.py; add the change-log entry under docs/changelog and docs/CHANGELOG.md. Checked by QC --changed and by counting spawn_agent calls after 2026-12-27.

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
- Helper first call, input tokens, ~/.codex/sessions rollout files (session_meta source = subagent, first token_count): full copy 117,978 / 118,123 / 118,274 (3 files 2026-12-21T02-54-*, id 01a29504-*, forked_from_id set); fresh 21,322 (file 2026-12-20T23-10-56, id 01a29438). Recount the same way.
- .agents/skills/impeccable/reference/critique.md:40 allows fork_context true; the new rule says it wins over that (the vendor skill file is not edited).
- No documented config.toml key changes that default, so this is a text rule only.

## Next
1. After Codex is back (2026-12-27): count spawn_agent calls that copy history (fork_turns missing, or not "none"/0, or fork_context true) and the first-call size of each helper.

## Blocked
- the real effect waits for Codex to be usable again

## Plan review
- Round 1, claude: CHANGES
  - I need changes on two points. Both come from comparing the new rule with the other files that tell Codex how to start helpers.
  - 1. **Conflict with a skill file.** `.agents/skills/impeccable/reference/critique.md:40` tells Codex it may use `fork_context: true`, which hands the whole chat to the helper. The new rule in `docs/ai_rules/vendor/agents.md:3` says it "applies to every subagent", but neither file wins over the other. The skill also uses a different setting name than the rule (`fork_context` vs `fork_turns`), so Codex can follow the skill and still copy the chat. Fix: add one sentence to the rule saying it overrides any skill text that turns copying on, including that setting by name.
  - 2. **Numbers without a source.** The rule and the change-log entry both quote "118k instead of 22k", but `## Facts found` only records the call counts (1 vs 9). Add the session file and date for 118k/22k to Facts found, so the 2026-12-27 recount uses the same measure.
  - The rest holds up:
  - The old clause from the archive copy (line 122) was moved, not lost.
  - `AGENTS.md:81` matches the source file.
  - No other repo file sets `fork_turns`.
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: APPROVE
  - I read the task file, the rule, the change-log entry and the skill files. Round 1's two points are fixed:
  - Line 3 of `docs/ai_rules/vendor/agents.md` now says the rule wins over the skill, and names `fork_context: true`.
  - `## Facts found` now names the source session files for the 118k and 22k numbers.
  - What is still wrong:
  - 1. Round 1 said "No other repo file sets `fork_turns`". That is not true. `.agents/skills/impeccable/reference/new-work.md:135` tells Codex to start the finish reviewer with `fork_turns: 0`, which is also a fresh start.
  - 2. Because of this, `## Next` step 1 will count wrong on 2026-12-27. It counts every call "without fork_turns="none"", so a correct `fork_turns: 0` call would count as a full copy. Fix: count calls where `fork_turns` is missing or `fork_context` is true. Treat `"none"` and `0` both as fresh.
  - 3. No conflict found in the rule itself. `AGENTS.md:81` matches the source line, and the `Late plan:` line is a field that `tools/plan_gate.py:36` accepts.
  - Point 2 only affects the later recount, not the rule, so it can be fixed in the task file without blocking delivery.
  - (a fresh chat of the writer's own AI: no other one was free)
