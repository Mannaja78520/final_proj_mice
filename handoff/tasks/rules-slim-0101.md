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
