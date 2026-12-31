# Shorter always-loaded AI rules, Ponytail text, compaction and model-choice rules

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation: e04f0e06-0a9c-4ad9-9af0-c8c76cb00316
Lease-until: 2027-01-01 01:51 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 01:06 +0700
Branch: claude/rules-slim-0101
Last commit: -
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
Split docs/ai_rules/start_here.md, workflow_plan_qc.md and vendor/claude.md into always-on rules and
docs/ai_rules/packs/task_work.md (rules that matter only while a task is being worked on). Each rule has one place.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7b92346d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/ai_rules/` | split always-on rules and task pack | pending | not run | uncommitted |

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
