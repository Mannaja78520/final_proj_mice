# Implement review-routing parts 2-4 (minimal context, token log, PC check)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 15:08 +0700
Branch: gemini/review-routing-parts-1214
Last commit: 0525c881
Plan: -

## Goal
Implement `review-routing` parts 2-4 (from `review-routing-1213` plan in PR #482 `816a9ccb` and PR #500 `1f074921`): minimal reviewer context builder, per-round token usage recording, PC check of `codex` / `agy` token reporting, and QC checks.

## Requirements and decisions
- 2026-12-14, parent agent / `review-routing-1213`: Part 2 builds a bounded minimal reviewer brief (diff + task/rules pointers + changed files only, no full chat/logs); Part 3 records per-round token usage from `claude`/`codex`/`gemini`/`agy` when available or `"unreported"` when not; Part 4 verifies `codex`/`agy` CLI output on this PC and adds QC checks for parts 2 & 3.

## Doing now
Finishing verification (`python qc/run_qc.py --changed --quiet`), syncing task file, committing, pushing, and opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0525c881

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt by `changelog.py build` | modified | `qc/run_qc.py --changed` | uncommitted |
| `docs/changelog/entries/2026-12-14-review-routing-parts-1214.md` | Changelog entry | added | `changelog.py build` | uncommitted |
| `docs/systems.json` | Register `check_review_brief` and `check_run_usage` under `ai-watch` | modified | `systems.py build` | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | Rebuilt by `systems.py build` | modified | `qc/run_qc.py --changed` | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_review_brief.py` | QC check for minimal bounded reviewer brief | added | `qc/run_qc.py --changed` | uncommitted |
| `qc/checks/check_run_usage.py` | QC check for token usage parser & JSONL recorder | added | `qc/run_qc.py --changed` | uncommitted |
| `tools/limitwatch/brief.py` | Add `build_review_brief` bounded reviewer context builder | modified | `check_review_brief` | uncommitted |
| `tools/limitwatch/completion.py` | Record per-round token usage on ended jobs | modified | `check_run_usage` | uncommitted |
| `tools/limitwatch/jobs.py` | Add `parse_token_usage` & `record_run_usage` (JSONL) | modified | `check_run_usage` | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | Attach minimal review brief & log size for `Role: reviewer` | modified | `check_review_brief` | uncommitted |

## Facts found
- `agy --model gemini-4-hydrogen-low --effort low --output-format json -p "Reply with just: ok"` (checked on PC 2026-12-14): **YES, reports per-round tokens** in `usage`: `{"input_tokens":16733,"output_tokens":13,"thinking_tokens":11,"cache_read_tokens":0,"total_tokens":16746}`. Plain `agy -p` without `--output-format json` (as in `tools/gemini_dispatch.py`) does not emit tokens.
- `codex exec --skip-git-repo-check -m gpt-6-luna -c model_reasoning_effort=low --json "Reply with just: ok"` (checked on PC 2026-12-14): **YES, reports per-round tokens** in `turn.completed` event: `{"input_tokens":19075,"cached_input_tokens":11264,"cache_write_input_tokens":0,"output_tokens":5,"reasoning_output_tokens":0}`. Also `~/.codex/sessions/**/*.jsonl` rollouts emit `event_msg` `token_count` with `info.total_token_usage`.
- `tools/limitwatch/brief.py:86+`: `build_review_brief` enforces `max_chars` via line-boundary truncation and excludes unrelated logs/chat.
- `tools/limitwatch/jobs.py:92+`: `parse_token_usage` handles `claude` stream-json, `codex` `--json` and rollout jsonl, `agy` `--output-format json`, and returns `"unreported"` when CLI output has no token counts.

## Done
- 2026-12-14: Implemented Parts 2, 3, and 4 (`brief.py`, `lease_dispatch.py`, `jobs.py`, `completion.py`, `check_review_brief.py`, `check_run_usage.py`), verified `codex` & `agy` per-round token flags on this PC, rebuilt `systems.py` & `CHANGELOG.md`.

## Next
1. Open PR and add `auto-merge` label when `qc/run_qc.py --changed --quiet` is green.

## Blocked
- nothing
