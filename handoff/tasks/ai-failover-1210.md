# AI quota on the board, auto failover, watcher starts and stops by itself

Owner: gemini:failover-1210
Status: done
Updated: 2026-12-10 23:15 +0700
Conversation: -
Lease-until:
Last commit: -
Plan: -
Branch: claude/ai-failover-1210

## Goal
User 2026-12-10: read how much every AI has left and when it resets, on the board, with no person asking.
Pass work on when an AI nears its limit. The watcher starts by itself whenever AI work starts and stops by itself
when everything is done; with no AI work it stays off.

## Work (small classes, reuse tools/limitwatch; nothing new that already exists)
1. Quota per AI, read only, config driven (a `usage` entry per agent in config/ai_agents.json):
   - gemini: `agy usage` (try `agy usage --output-format json`). It also lists a "Claude and GPT models" pool of Antigravity.
   - codex: newest `rate_limits` record in `~/.codex/sessions/**/*.jsonl` (primary = 5 h, secondary = week, `resets_at`).
   - claude: find an official local source (a CLI command or the statusline JSON). If there is none, show "unknown".
   Never read, print or store tokens, cookies or credential files. Never call a private web API with them.
2. `handoff.py board` shows per AI: percent left, reset time (local), source age. `send` and auto-dispatch skip an AI
   under `min_left_percent` (config, default 3) or limited, and use `prefer` order per tier (normal work: codex first).
3. Failover: a transient error retries the same AI (bounded); a limit hit moves the task to the next AI of the same
   tier; after N failures in a row (config) that AI is paused for a cooldown and the board says so.
4. `handoff.py yield <task> --agent A`: release the lease and queue the task so another AI takes it. The board lists
   queued unfinished tasks with the reason.
5. Auto start / stop: `handoff.py claim|send|queue|yield` make sure `tools/ai_watch.py` is running (reuse its start
   code, idempotent, a config switch turns it off). The watcher exits by itself when there is no live lease, no queued
   task and no running job. It only ever starts tasks that are queued.
6. QC check with fakes (never start a real AI or a real watcher), sabotage proof, docs/systems.json, change log,
   `python qc/run_qc.py --changed --quiet` green.
Do not edit rule files (CLAUDE.md, AGENTS.md, GEMINI.md, docs/ai_rules, tools/ai_brief.txt). Commit on this branch; do not push.

## Doing now
Round 2 complete and committed on `claude/ai-failover-1210` (not pushed, per task instruction).

## Done
- `tools/limitwatch/quota.py`: config-driven read-only quota readers (`agy_usage` JSON/TSV + Antigravity 3p pool, `codex_rollout` skipping null `premium` records, `statusline_json` optional/unknown).
- `tools/limitwatch/failover.py`: `FailoverPolicy` (bounded transient retries, limit failover to next AI of same tier, N-failure cooldown pause).
- `config/ai_agents.json` & `tools/limitwatch/agents.py`: `usage` per agent, `min_left_percent` (3), `tier_prefer` (`normal`: codex first), `failover` settings, `claude.tier_models.normal = sonnet`.
- `tools/handoff_live.py` & `tools/handoff.py`: board AI lines show percent left, local reset time, source age, paused cooldown, and Antigravity 3p pool; `handoff.py yield` + `== QUEUED` section with reason; `send` skips limited/paused/low-quota AIs and uses `tier_prefer`; `claim|send|queue|yield` ensure watcher running.
- `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/watcher.py`, `tools/ai_watch.py`, `config/ai_watch.json`: failover & quota gating in `auto_dispatch`, idempotent `ensure_running` (`control.auto_start`), idle auto-stop (`Watcher.has_active_work`, `control.auto_stop_when_idle`).
- `qc/checks/check_ai_failover.py` + sabotage proof (`3 of 3 sabotages were caught`) + `qc/checks/check_handoff_live.py` (isolated `send_cmd` from host `~/.codex` quota) + `docs/systems.json` / `docs/systems/` + changelog (`docs/changelog/entries/2026-12-10-ai-failover-1210.md`).
- Round 2: `tools/limitwatch/worktrees.py` (one-watcher-per-repo main worktree anchor, `list_worktrees`, `ensure_worktree`, `is_protected_branch`), updated `tools/ai_watch.py`, `tools/handoff_live.py`, `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/watcher.py`, `qc/checks/check_ai_failover.py` (fake-only end-to-end worktree tests + `3 of 3 sabotages were caught`), `docs/systems/`, and changelog (`docs/changelog/entries/2026-12-10-ai-failover-worktree-1210.md`).

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | add `min_left_percent`, `tier_prefer`, `failover`, `usage` per agent, `claude.tier_models.normal` | uncommitted | `check_ai_failover` + `check_handoff_live` PASS | - |
| `config/ai_watch.json` | add `control.auto_start` and `control.auto_stop_when_idle` | uncommitted | `check_ai_failover` PASS | - |
| `tools/limitwatch/quota.py` | read-only config-driven quota readers (`QuotaReader`, `AgentQuota`, `QuotaBucket`) | uncommitted | `check_ai_failover` + sabotage PASS | - |
| `tools/limitwatch/failover.py` | `FailoverPolicy` (transient retry, limit failover, N-failure cooldown) | uncommitted | `check_ai_failover` + sabotage PASS | - |
| `tools/limitwatch/agents.py` | add `prefer_order`, `usage_spec`, `min_left_percent`, `failover_cfg` | uncommitted | `check_ai_failover` PASS | - |
| `tools/limitwatch/lease_dispatch.py` | quota/failover gating in `auto_dispatch` and `check_auto_jobs` | uncommitted | `check_ai_failover` + `check_auto_dispatch` PASS | - |
| `tools/limitwatch/watcher.py` | wire `QuotaReader`/`FailoverPolicy` + `has_active_work()` | uncommitted | `check_ai_failover` PASS | - |
| `tools/ai_watch.py` | add `ensure_running()` and idle auto-stop in `cmd_run` | uncommitted | `check_ai_failover` + sabotage PASS | - |
| `tools/handoff_live.py` | show quota/reset/age/paused on board + `QUEUED` section + `ai_skip_reason` | uncommitted | `check_ai_failover` + `check_handoff_live` PASS | - |
| `tools/handoff.py` | add `yield`, quota/tier-prefer in `send`, auto-start watcher on `claim/send/queue/yield` | uncommitted | `check_ai_failover` + `check_handoff_live` PASS | - |
| `qc/checks/check_ai_failover.py` | fake-only QC check covering quota, board, send, yield, failover, auto start/stop | uncommitted | PASS (46/46 with `check_handoff_live`, 3/3 sabotage) | - |
| `qc/checks/check_handoff_live.py` | pass `quota_reader=False` in `send_cmd --dry-run` test for host isolation | uncommitted | PASS | - |
| `docs/systems.json` | register `check_ai_failover` under `ai-watch` and `agents` | committed | `check_systems` PASS (237/237) | pending |
| `docs/systems/agents.md`, `ai-watch.md`, `qc.md`, `studio.md` | rebuilt via `tools/systems.py build` | committed | `check_systems` PASS (237/237) | pending |
| `docs/changelog/entries/2026-12-10-ai-failover-1210.md`, `docs/CHANGELOG.md` | changelog entry + build | committed | `check_changelog` PASS (237/237) | pending |
| `handoff/tasks/ai-failover-1210.md` | task progress and file status (Rounds 1-2) | committed | - | pending |
| `tools/limitwatch/worktrees.py` | git worktree helpers (`main_worktree`, `list_worktrees`, `ensure_worktree`, `is_protected_branch`) | committed | `check_ai_failover` + sabotage (3/3) PASS | pending |
| `tools/ai_watch.py` | Round 2: anchor `make`, `ensure_running`, `cmd_start`, `refresh_board` at main worktree | committed | `check_ai_failover` + `check_ai_watch` PASS | pending |
| `tools/handoff_live.py` | Round 2: reuse `list_worktrees`/`main_worktree`; include queued & recently-lapsed checkout copies with branch/worktree | committed | `check_ai_failover` + `check_handoff_live` PASS | pending |
| `tools/limitwatch/lease_dispatch.py` | Round 2: discover tasks across all branches/worktrees via `task_copies`; run jobs in branch worktree (create if missing), refuse `main` | committed | `check_ai_failover` + `check_ai_watch_lease` + `check_auto_dispatch` + `check_fresh_resume` + sabotage PASS | pending |
| `tools/limitwatch/watcher.py` | Round 2: `has_active_work` discovers tasks across all branches/worktrees | committed | `check_ai_failover` + `check_ai_watch` PASS | pending |
| `qc/checks/check_ai_failover.py` | Round 2: fake-only end-to-end worktree test (`_check_worktree_end_to_end`) | committed | PASS (170/170 scoped, 3/3 sabotage) | pending |
| `docs/systems/ai-watch.md`, `docs/systems/motion-smooth.md` | rebuilt via `tools/systems.py build` | committed | `check_systems` PASS (68/68) | pending |
| `docs/changelog/entries/2026-12-10-ai-failover-worktree-1210.md`, `docs/CHANGELOG.md` | Round 2 changelog entry + build | committed | `check_changelog` PASS (68/68) | pending |

## Next
1. Push `claude/ai-failover-1210` and open PR when ready (task asked not to push).

## Facts found
- -

## Blocked
- -

## Round 2: make it work end to end (user 2026-12-10: watcher first, nothing may be lost midway)
Gap found in review: the watcher reads only its own checkout's handoff/tasks and runs jobs there, and every
worktree would start its own watcher.
1. One watcher per repository, whichever worktree starts it (its pid / state / log live under the main worktree).
2. It sees queued and just-lapsed tasks on every branch and worktree (reuse tools/handoff_live.py task_copies).
3. Each job runs in the worktree of the task's branch; create one when none exists. Never run a job on main.
4. QC check with fakes for 1-3, sabotage proof, change log, changed QC green. Commit here, do not push.
5. Say plainly what you could not prove without a real run.

## Closed (task sweep 2026-12-11)
- Evidence on main: PR #404 (28dd182b).
