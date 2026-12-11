# Fix AI Watch Claude 5h limit detection and Gemini dispatch handoff

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: b23f276a-e6a5-4479-a22c-7e4d533f4fa3
Lease-until:
Status: done
Updated: 2026-12-11 03:35 +0700
Branch: gemini/ai-watch-claude-handoff-1211
Last commit: -
Plan: -

## Goal
Fix AI Watch Claude 5-hour limit detection and Gemini dispatch handoff (regex miss on `5-hour limit`, `gemini_dispatch.py` effort conflict on explicit `--model`, and `pinger.py` `[WinError 2]` on `.cmd` / `~/.local/bin/*.exe`).

## Doing now
Finishing QC, changelog, commit, push, and PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4548dc25

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_watch.json` | Widen Claude, Codex, Gemini limit_patterns to match `5-hour` wording | ready | `check_ai_watch` + `sabotage.py` (1/1 caught) | pending |
| `config/ai_agents.json` | Widen Claude, Codex, Gemini limit_patterns; set Claude work model to `sonnet` and Gemini work model to `gemini-4-neon-medium` | ready | `check_ai_watch`, `check_ai_model_tiers` | pending |
| `tools/ai_watch.py` | Break away from Windows Job Object (`CREATE_BREAKAWAY_FROM_JOB`) in `cmd_start` | ready | `check_ai_watch` | pending |
| `tools/rc_watchdog.ps1` | Ensure `ai_watch.py start` when `DoingTasks > 0` and not stopped | ready | `check_ai_watch` | pending |
| `tools/gemini_dispatch.py` | Infer effort from explicit `-low/-medium/-high` model suffix when effort omitted | ready | `check_ai_model_tiers` | pending |
| `tools/limitwatch/pinger.py` | Resolve `.cmd` / `~/.local/bin/<cmd>.exe` only for real `subprocess.Popen` | ready | `check_ai_watch`, `check_ai_watch_lease` | pending |
| `qc/checks/check_ai_watch.py` | Add 5-hour Claude/Codex/Gemini limit, `_resolve_exe`, and `rc_watchdog.ps1` assertions | ready | `check_ai_watch` | pending |
| `config/ai_model_tiers.json` | Set Gemini read-only `advisor` to `gemini-4-neon-high` (`high`) while keeping workers `hydrogen-low`/`hydrogen-medium`/`neon-medium` | ready | `check_ai_model_tiers` | pending |
| `tools/ai_advisor.py` | Read explicit `advisor` model/effort from `config/ai_model_tiers.json` when present | ready | `check_ai_model_tiers` | pending |
| `qc/checks/check_ai_model_tiers.py` | Assert Gemini advisor uses `gemini-4-neon-high` (`high`) and explicit model effort inference | ready | `check_ai_model_tiers` | pending |
| `docs/systems/ai-watch.md` | Rebuilt system header (`tools/systems.py build`) | ready | `check_systems` | pending |
| `docs/systems/agents.md` | Rebuilt system header (`tools/systems.py build`) | ready | `check_systems` | pending |
| `docs/changelog/entries/2026-12-11-ai-watch-claude-5h-handoff.md` | Add changelog entry | ready | `check_changelog` | pending |
| `docs/CHANGELOG.md` | Rebuilt changelog | ready | `check_changelog` | pending |
| `handoff/tasks/ai-watch-claude-handoff-1211.md` | Task record & verification | ready | this checkpoint | pending |

## Facts found
- `config/ai_watch.json:183` & `config/ai_agents.json:116` used `hit your [a-zA-Z ]*limit`, missing `You've hit your 5-hour limit` (`5` and `-`).
- `config/ai_agents.json:216` set `gemini.models.work` to `gemini-4-neon-high` while `gemini_dispatch.py` defaulted `effort` to `low`, causing `agy` to exit with `--model gemini-4-neon-high conflicts with --effort=low`.
- `tools/limitwatch/pinger.py` failed with `[WinError 2]` for `claude` (`~/.local/bin/claude.exe`) and `codex` (`codex.cmd`).
- `AI Watch` was OFF on the PC; Claude hit its 5-hour limit (resets 05:40 BKK) due to cumulative window + parallel large-context sessions + Opus 5.5 + 1.56M cache_write after reboot.

## Done
- Fixed all 3 code/config bugs in `wt_ai_watch_fix_1211` and verified `check_ai_watch`, `check_ai_watch_lease`, `check_ai_model_tiers` (122 passed, 0 failed) and `sabotage.py` (`check_ai_watch` 1/1 caught).

## Next
1. Push branch `gemini/ai-watch-claude-handoff-1211`, open PR with `auto-merge`, and turn `AI Watch` ON after merge.

## Blocked
- nothing
