# Make the Claude availability ping load nothing but the word ok

Owner: claude
Lease-until:
Conversation:
Kind: project
Status: doing
Updated: 2026-12-26 00:17 +0700
Branch: claude/lean-ping
Last commit: 1ce995ee
Plan: -

## Goal
Cut unneeded token use without losing quality or follow-up ability (user, 2026-12-25). This part: the availability ping.

## Doing now
Add safe mode, no MCP, no tools and a one-line system prompt to the Claude ping argv in `config/ai_agents.json`.
Also the same flags on `claude_resolve` in `tools/check_models.py` (review round 1). Hooks: safe mode turns them off; checked by the prompt log not changing on a real ping.
Check: one test line in `qc/checks/check_ai_watch_lease.py`, one real ping, the model test, QC --changed.

## Plan review
- Round 1, gemini: CHANGES
  - `tools/check_models.py:85-88`: `claude_resolve()` is a missed caller that hardcodes `claude -p ... "Reply: ok"` (~15 calls per `--update`) without the lean flags; reuse the lean ping flags there too or explicitly scope it out.
  - `config/ai_agents.json:103-117` vs `tools/limitwatch/pinger.py:206`: pings run with `cwd=repo_root`, where `.claude/settings.json:45-73` hooks inject `PLAN.html` (`SessionStart`) and append `ok` to `promt.md` (`UserPromptSubmit`); unlike `usage` (`qc/checks/check_no_window.py:84`) and `claude_resolve`, `disableAllHooks` is omitted—either include `--settings '{"disableAllHooks": true}'` or verify in the real ping that hooks did not fire (`promt.md` untouched and token count low).
  - `qc/checks/check_ai_watch_lease.py:127`: the test claims `"no rules, memory, connectors or tools"` but never asserts `--strict-mcp-config`, `--no-session-persistence`, or `--system-prompt`, and `.index("--tools")` raises `ValueError` if missing; check all added flags safely.
  - `handoff/tasks/lean-ping.md`: missing `Last commit:` and `Plan:` fails `qc/checks/check_handoff_first.py:67-73` (`handoff.py sync` does not add `Plan:`); also commit the reviewed task file before `config/ai_agents.json` (`tools/plan_gate.py:163`) and add the changelog entry (`qc/checks/check_changelog.py:92`).
- Round 2, gemini: CHANGES
  - Round 1's four items are addressed (`claude_resolve()` flags added, safe-mode hook check stated, `check_ai_watch_lease.py` asserts all five flags safely, and `Last commit:`/`Plan:`/`Late plan:`/changelog are in place).
  - Missing test: `claude_resolve()` in `tools/check_models.py` now combines `--safe-mode`, `--strict-mcp-config`, `--tools ""`, and `--system-prompt` with `--output-format json` and silently returns `None` on `is_error` or missing `modelUsage`, yet nothing in `handoff/tasks/lean-ping.md` tests it.
  - `qc/checks/check_models_list.py` (`check_update`) only tests `"kind": "command"` and never calls `claude_resolve()` or checks its argv, and `test_model()` only runs `ping.argv` from `config/ai_agents.json`.
  - Fix: add a fake-`run_cli` test for `claude_resolve()` (lean flags + `modelUsage` parsing) in `qc/checks/check_models_list.py`, and run one real `claude_resolve("haiku")` check alongside the real ping.
Plan decision: claude - took the round 2 fix: a fake-CLI test of claude_resolve is added and one real claude_resolve call returned a model id.


## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 18310d45

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | - | modified | not run | 113cdd95 |
| `docs/CHANGELOG.md` | - | modified | not run | 113cdd95 |
| `docs/changelog/entries/2026-12-25-lean-ping.md` | - | added | not run | 1ce995ee |
| `docs/experiments/experiment-records.md` | - | modified | not run | 113cdd95 |
| `qc/checks/check_ai_watch_lease.py` | - | modified | not run | uncommitted |
| `tools/check_models.py` | - | modified | not run | uncommitted |

