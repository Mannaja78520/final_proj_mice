# ai-watch-lease-1202 — limit watcher: lease-aware reassign, cheap ping, return after reset

Owner: gemini
Branch: claude/ai-watch-lease-1202
Plan: A53
Last commit: 780c1d35
Updated: 2026-12-03 03:08 +0700
Status: done
Lease-until:
Conversation: ed6a5f69-515e-4cab-b329-09acaef4170d

## Notes (header lines moved here by the 2026-12-11 sweep)
Context: tools/ai_watch.py + tools/limitwatch/ + config/ai_watch.json already exist (2026-10-29): they read usage-limit messages from the AIs' logs, resume the worker after the reset, and when the reset is far (handoff_if_reset_over_hours) hand open handoff/tasks to the next AI in handoff_order. PR #309 (merged) added leases: tools/handoff_lease.py (Task, claim, release, board, verdicts), tools/handoff.py check|claim|renew|release|board, QC check_handoff_lease, and ai_watch.refresh_board() writing .local/handoff_board.md and logging LOST tasks. Read tools/handoff_lease.py first (its docstring is the rule).
User asks (2026-12-02): make the watcher the single dispatcher, config-driven (config/ai_watch.json, config/ai_agents.json if you need a registry of agents: id, vendor, cli, models incl. a cheap tier per vendor from 'codex' model list / 'agy models' / Claude Haiku), OOP small classes:
1. PING each AI periodically (every few minutes, low priority, tiny cheap call: codex exec with the lightest model, agy -p one-word prompt with the lightest Gemini, claude -p with Haiku) to learn: limited or not, reset time (parse with the existing reset_time.py patterns), back yet; log it (.local/ai_watch/ping.log) and keep per-AI state available/unavailable-until.
2. REASSIGN: when the owner of a WORKING task goes LOST (lease ended + owner AI unavailable) or its AI is limited, pick the next AVAILABLE AI from the fallback order in config, claim the task through handoff_lease (python tools/handoff.py claim ... --push semantics: create-exclusive lock + Owner line pushed; a refused push = back off), record the move in the task file (Owner, Conversation) and the board, and start that AI with the dispatch tools (tools/codex_dispatch.py, tools/gemini_dispatch.py; Claude via its CLI) with a SHORT prompt that points at the task file (no history repeat).
3. RETURN: when the original AI is back (ping ok / reset passed) and nobody is mid-step on that task (lease expired or released), give the work back the same way; never while a live lease exists.
4. UNCLEAR state (no recent heartbeat but the process is alive): ask the owner inside the SAME conversation (codex resume <id> / agy -r <id>), one short status question at the cheapest effort, and write the answer into the task file instead of guessing.
5. DONE only when the last commit is on origin (handoff_lease.on_origin), never an AI's self-report.
Tests: fakes for clock, ping results and the dispatch commands (assert on the command lines that reached Popen); QC check proven with tools/sabotage.py; the exact incident scenario already has check_handoff_lease: do not weaken it. Keep existing ai_watch behaviour working (check_ai_watch must stay green). Report a short summary in ## Result.

## Doing now
Done — releasing lease and opening PR with `auto-merge`.
## Done
- Claimed lease as `gemini` (conversation `ed6a5f69-515e-4cab-b329-09acaef4170d`).
- Added `config/ai_agents.json` (agent registry: id, vendor, cli, work/cheap models, ping/dispatch/ask_same argvs) and linked `agents_config` in `config/ai_watch.json`.
- Implemented `tools/limitwatch/agents.py` (`AgentRegistry`), `tools/limitwatch/pinger.py` (`AgentPinger`), `tools/limitwatch/lease_dispatch.py` (`LeaseDispatcher`).
- Wired `AgentPinger` and `LeaseDispatcher` into `tools/limitwatch/watcher.py` and `tools/ai_watch.py`.
- Added `qc/checks/check_ai_watch_lease.py` covering ping, reassign/push-rollback/lock, return-after-lease, unclear same-conv ask, and origin-verified done.
- Proved `check_ai_watch_lease` with `tools/sabotage.py` (4/4 sabotages caught: live-lease return guard, origin-verified done, refused push rollback, ping limit detection on exit 0).
- Updated `docs/systems.json` + rebuilt `docs/systems/`, added `docs/changelog/entries/2026-12-02-ai-watch-lease.md` + rebuilt `docs/CHANGELOG.md`.
- Merged `origin/main` (`780c1d35`), rebuilt `docs/CHANGELOG.md` + `docs/systems/`, ran `check_ai_watch check_ai_watch_lease check_changelog check_systems`: 76 passed, 0 failed.
- Ran targeted QC (`ai_watch`, `ai_watch_lease`, `handoff_lease`, `systems`, `changelog`): 113 passed, 0 failed.
- Ran full QC (11698 passed, 3 failed) and re-verified all 3 (`handoff_first`, `reports`, `build_split`) + `ai_watch_lease`: 504 passed, 0 failed.
## Next
None — PR ready with `auto-merge`.
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `config/ai_agents.json` | New agent registry (claude/codex/gemini + cheap tiers) | committed | full QC + targeted QC 113/0 | `3a1a0bd0` |
| `config/ai_watch.json` | Add `agents_config` pointer | committed | full QC + targeted QC 113/0 | `3a1a0bd0` |
| `tools/limitwatch/agents.py` | New `AgentRegistry` class | committed | full QC + targeted QC 113/0 | `3a1a0bd0` |
| `tools/limitwatch/pinger.py` | New `AgentPinger` class | committed | sabotage 1/1 + full QC | `3a1a0bd0` |
| `tools/limitwatch/lease_dispatch.py` | New `LeaseDispatcher` class | committed | sabotage 3/3 + full QC | `3a1a0bd0` |
| `tools/limitwatch/watcher.py` | Wire pinger + dispatcher into `Watcher.tick()` | committed | full QC + `check_ai_watch` | `3a1a0bd0` |
| `tools/ai_watch.py` | Load `agents_cfg`, print availability/reassigned in status | committed | full QC + `check_ai_watch` | `3a1a0bd0` |
| `qc/checks/check_ai_watch_lease.py` | New QC check (fakes for clock/ping/Popen/git/session) | committed | sabotage 4/4 + full QC + 504/0 | `c31cf660` |
| `docs/systems.json` | Register `config/ai_agents.json` + `check_ai_watch_lease` | committed | `check_systems` pass | `94c14a2e` |
| `docs/systems/ai-watch.md` | Rebuilt system header | committed | `check_systems` pass | `94c14a2e` |
| `docs/changelog/entries/2026-12-02-ai-watch-lease.md` | Changelog entry | committed | `check_changelog` pass | `c89e8167` |
| `docs/CHANGELOG.md` | Rebuilt changelog | committed | `check_changelog` pass | `94c14a2e` |
| `handoff/tasks/ai-watch-lease-1202.md` | Task file + Result + template fields (`Plan`, `Last commit`) | committed | `check_handoff_first` 504/0 | final |
## Result
Implemented config-driven, lease-aware AI watcher (`config/ai_agents.json`, `tools/limitwatch/agents.py`, `tools/limitwatch/pinger.py`, `tools/limitwatch/lease_dispatch.py`, wired into `watcher.py` and `ai_watch.py`):
- Cheap periodic low-priority pings per registered AI (`haiku`, `gpt-6-luna`, `gemini-4-hydrogen-low`) with `ResetClock` parsing and `.local/ai_watch/ping.log` logging.
- Fallback reassign via `handoff_lease` create-exclusive lock + git push (refused push rolls back and backs off), short task-file prompt via `codex_dispatch.py` / `gemini_dispatch.py` / Claude CLI.
- Return to original AI after ping ok / reset passed only once no live lease exists.
- Same-conversation status check at cheapest effort when heartbeat is stale and session is alive, recording the reply under `## Status check`.
- `DONE` verified only via `handoff_lease.on_origin`.
Verification (tested against fakes): `check_ai_watch_lease` (29/0), `tools/sabotage.py` (4/4 caught), targeted QC (`ai_watch`, `ai_watch_lease`, `handoff_lease`, `systems`, `changelog`: 113/0), full QC (11698 passed, 3 failed — fixed missing `Plan:`/`Last commit:` header fields in this task file and re-verified `handoff_first`, `reports`, `build_split`, `ai_watch_lease`: 504 passed, 0 failed).

## Closed (task sweep 2026-12-11)
- Evidence on main: PR #329 (00c221f7).
