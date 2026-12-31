# Shorter always-loaded AI rules, Ponytail text, compaction and model-choice rules

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation: e04f0e06-0a9c-4ad9-9af0-c8c76cb00316
Lease-until: 2027-01-01 02:00 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 01:15 +0700
Branch: claude/rules-slim-0101
Last commit: f5b49127
Plan: -

## Goal
Take the good ideas from the reel and make our own rule files better than theirs, without losing a rule
("งั้นแก้เอาข้อดีเค้ามาแล้วทำของเราให้ดีขึ้น"). Adopt the full Ponytail text, set the compaction point from
measurements, and give every AI a rule for choosing the model by difficulty.

## Requirements and decisions
- User 2027-01-01 (project thread "เลือกของใหม่มาทํา AI เร็วและป…"): shrink the rule files using the reel's ideas; use Ponytail
  if it is better, also in the cloud; check whether compacting at 200k is too early; make model switching work if possible;
  use Opus at high effort and really test, do not claim. A rule must not get lost.
- Decision (this task): one place per rule, no short copy plus long copy, because two copies drift apart.
- Decision (this task): Ponytail goes into the repo rules, not a plugin: plugins on a PC do not reach cloud sessions, committed files do.

## Doing now
Plan (one PR, rules + the checks that hold them):
1. Every chat loads CLAUDE.md (23,814 bytes) in each call. Rules that matter only while a task is worked on (leases,
   dispatch, merging, plan commands, model tiers, tests and locks) move word for word to `docs/ai_rules/packs/task_work.md`.
   Rules for every answer stay. Now CLAUDE.md 15,893, AGENTS.md 18,584, GEMINI.md 16,631, AI_RULES.md 16,394 bytes.
2. Risk: an AI never opens the pack, so a rule is lost in practice. Against it: a gate line in the first lines of every
   entry file (read the pack BEFORE changing a file, taking, resuming, dispatching, merging or ending a task, and again after
   a compaction), `handoff.py check` and `claim` and Claude's start hook print the same line (`tools/start_note.py`), and the
   git/shell guards still block pushes to main and the like without any reading.
3. `qc/checks/check_read_rules.py` holds it: pointer in each entry file, every moved rule present in the pack, a byte limit
   per entry file, and the pack is sent to the split app repos (`config/shared_rules.json`, `tools/split_app.py`).
4. Lean code: the short rule is replaced by the full Ponytail text (MIT) in `docs/ai_rules/lean_code.md`, in the entry files so
   it also works in cloud sessions. "Never cut" keeps the user's tests, error handling, input checks, security, accessibility, UX.
5. Compaction point from 50 to 66 percent of the 400k window (about 190k to 250k tokens): replay of 157 real chats.
6. New rule: which model for which work (Opus plans and reviews, Sonnet does, Haiku small jobs), and what a chat can switch itself.
Files: `docs/ai_rules/start_here.md`, `docs/ai_rules/subsystem_and_reading.md`, `docs/ai_rules/workflow_plan_qc.md`,
`docs/ai_rules/lean_code.md`, `docs/ai_rules/manifest.json`, `docs/ai_rules/packs/task_work.md`, `docs/ai_rules/vendor/agents.md`,
`docs/ai_rules/vendor/claude.md`, `docs/ai_rules/vendor/gemini.md` and the entry files built from it (`CLAUDE.md`, `AGENTS.md`,
`GEMINI.md`, `AI_RULES.md`); `.claude/settings.json` (point 5; the user's own `~/.claude/settings.json` got the same number by hand on
2027-01-01, so chats opened in the parent folder have it too); `config/shared_rules.json`, `tools/split_app.py`, `tools/start_note.py`,
`tools/shared_rules/checked.txt` (written by `share_rules.py confirm` after reading the friend rules again); `docs/systems/` (built);
checks that looked for a moved rule in CLAUDE.md now read the pack: `check_memory.py`, `check_onefile.py`, `check_plan_updates.py`,
`check_split_app.py`; `check_start_note.py` and `check_read_rules.py` hold the new pointer.
Way back: revert the PR; nothing outside the rule files, the checks and one setting changes.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7b92346d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `config/shared_rules.json` | - | modified | not run | uncommitted |
| `docs/ai_rules/lean_code.md` | - | added | not run | uncommitted |
| `docs/ai_rules/manifest.json` | - | modified | not run | uncommitted |
| `docs/ai_rules/packs/task_work.md` | - | added | not run | uncommitted |
| `docs/ai_rules/start_here.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/subsystem_and_reading.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/vendor/agents.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/vendor/claude.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/vendor/gemini.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/workflow_plan_qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_onefile.py` | - | modified | not run | uncommitted |
| `qc/checks/check_read_rules.py` | - | modified | not run | uncommitted |
| `qc/checks/check_split_app.py` | - | modified | not run | uncommitted |
| `tools/split_app.py` | - | modified | not run | uncommitted |
| `tools/start_note.py` | - | modified | not run | uncommitted |

## Facts found
- qc checks that hold the shape of the rule files: check_handoff_first, check_ai_model_tiers, check_read_rules,
  check_gemini_guard (AI_RULES.md < 23,000 bytes), check_designer_first, check_onefile, check_share_rules, check_split_app.
- config/shared_rules.json decides which files the split app repos get.

## Done
- nothing landed yet

## Next
1. Write the split, `python tools/build_ai_rules.py`, `python tools/share_rules.py confirm`, changelog, QC, PR.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - `qc/checks/check_plan_updates.py:15-19` still asserts `"goes into the STATE block the moment it is"` is in `CLAUDE.md`, but the split moved it to `docs/ai_rules/packs/task_work.md:25`; the plan misses this check and QC will fail until it reads the pack like `check_onefile.py` and `check_memory.py`.
  - `tools/plan_gate.py:62,109,180` requires the reviewed plan (`## Doing now`/`## Next`) to name every changed code/rule file or a 2-deep `folder/`; the plan omits `docs/ai_rules/` (`manifest.json`, `start_here.md`, `subsystem_and_reading.md`, `workflow_plan_qc.md`, `vendor/*.md`), `.claude/settings.json`, and `tools/shared_rules/checked.txt`, so `check_plan_first` will fail.
  - `.claude/settings.json`, `qc/checks/check_memory.py`, `qc/checks/check_start_note.py`, and `docs/systems/agents.md` are already edited for this task in the worktree but missing from both the plan and `## File status` (and `tools/systems.py build` is missing from `## Next`).
  - Plan item 5 sets `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=66` only in `.claude/settings.json`, while `tools/gemini_guard.py:21-24,444-452` notes Claude also opens the parent folder (`<above>/.claude/settings.json`) and `install_book()` only syncs `hooks`, not `env`; parent-folder Claude chats will miss the 66% override unless `env` is synced or set globally.
  - `qc/checks/check_read_rules.py:25-27` (`MOVED`) omits the moved `How work is run here` and `Working beside other AIs` sections in `task_work.md`, and no test guards the new Ponytail (`Never cut:`), `.claude/settings.json` (`66`/`400000`), or model-choice rules.
  - `docs/ai_rules/workflow_plan_qc.md:4` tells all AIs to classify with `config/ai_model_tiers.json`, which defines only `codex`, `gemini`, and `claude_agy`; Claude's `haiku`/`sonnet`/`opus` tiers live in `config/ai_agents.json:183-194` (name both files, matching `task_work.md:26`).
- Answers to round 1, claude: all six points were right and are done. check_plan_updates reads the pack; the plan names every
  file; the 66 percent is also in the user's `~/.claude/settings.json` (parent-folder chats), so nothing has to sync `env`;
  check_read_rules now also holds the two missing pack sections and nine rules that must stay in every entry file (Never cut and
  Model for the work are two of them); the model rule names both config files.
