# Pass selected rules to Prasan local AI

Owner: gemini
Tier: normal
Queue-reason: Codex quota low; review and deliver Prasan PR 6
Queue: auto
Updated: 2026-12-12 10:32 +0700
Conversation: auto-202612120328
Lease-until: 2026-12-12 11:17 +0700
Status: doing
Branch: codex/prasan-local-rules-handoff
Last commit: 9a9b0081
Plan: -

## Goal
User: ensure local AI receives selected and project rules; use fake Ollama to verify actual payload.

## Doing now
Resolved merge conflicts with `origin/main` in MICE PR #451 after Prasan PR #6 merged.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/handoff_fields.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | Merge resolution | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-local-rules.md` | - | added | not run | 7f178f82 |
| `docs/changelog/entries/2026-12-12-stop-blocked-handoffs.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Merge resolution | modified | not run | uncommitted |
| `handoff/TEMPLATE.md` | - | modified | not run | uncommitted |
| `handoff/tasks/prasan-repeat-1212.md` | - | added | not run | uncommitted |
| `qc/checks/check_ai_watch.py` | - | modified | not run | uncommitted |
| `qc/checks/check_handoff_first.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_lease.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/brief.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |

Prasan branch files: README.md, config/localai.json, core/chat.py, core/rules.py, tests/test_app.py merged into Prasan main via PR #6; 41/41 unit tests passed, browser not run.

## Facts found
- Prasan core/chat.py returns early for local provider and drops block; local has no CLI to autoload project rules.
- Prasan main checkout contains uncommitted work: do not edit.
- Verified commit 87e6862: `core/rules.py` `local_project_rules` reads first existing `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` + `HANDOFF.md` under `cwd`, enforces symlink containment and `rules_limit_bytes` (131072, covering MICE `AGENTS.md` + `HANDOFF.md` = 34,604 bytes), and `core/chat.py` prepends project + selected rules as `system` message.

## Done
- Prasan commit 87e6862 pushed. Fake Ollama 41 tests passed in 22.973s; mutation dropping system block caught, restored focused test passed 1/1 in 1.648s. No real model quality benchmark.
- Created isolated Prasan and MICE worktrees from origin/main.
- Re-verified all 41 Prasan unit tests (`python -m unittest discover -s tests -v`, 22.286s, OK), marked https://github.com/Mannaja78520/prasan/pull/6 ready, and added `auto-merge`.
- Prasan PR #6 (`tests` + `merge`) passed and merged on GitHub.
- Merged `origin/main` (`1fe38538`) into `codex/prasan-local-rules-handoff` and resolved conflicts in `docs/CHANGELOG.md` and `docs/experiments/experiment-records.md`.

## Next
- Wait for GitHub Actions `full-qc` + `auto-merge` on MICE PR #451 (`https://github.com/Mannaja78520/final_proj_mice/pull/451`).

## Blocked
- Nothing.
