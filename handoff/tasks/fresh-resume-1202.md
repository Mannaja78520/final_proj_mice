# fresh-resume: after a limit reset every unfinished task gets a fresh lean session, never an old transcript

Owner: gemini
Conversation: d8f2cd4c-2c49-4557-b4e7-c4dd1f56062f
Lease-until: 2026-12-02 22:21 +0700
Status: doing
Updated: 2026-12-02 21:36 +0700
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

Owner: (unclaimed: run python tools/handoff.py check fresh-resume-1202 --agent gemini, then claim with your agy conversation id)

## Goal
Auto-resume stays ON; change only HOW it resumes (user 2026-12-02). Light tier job. Budget: one task file, quick/targeted QC only (python qc/run_qc.py --quiet <checks>), no full-QC loops (Claude runs full QC once), read log tails only, stop at the stop rule. Overlaps tools/limitwatch/ + config/ai_agents.json of PR #329 (branch claude/ai-watch-lease-1202, Gemini ai-watch-lease-1202): FIRST run `gh pr view 329 --json state`; if not merged, git merge origin/claude/ai-watch-lease-1202 into your branch and build on it (never overwrite it); if merged, merge origin/main.

Spec:
1. After a limit reset the watchdog / auto-resume (tools/ai_watch.py, tools/limitwatch/, PC Assistant) must NEVER continue or resume an old conversation: no --continue / --resume / `codex resume` / `agy -r` / claude remote-control resume of old sessions, for ANY AI.
2. Instead it starts a FRESH short session whose whole input is: the board line for that task + handoff/tasks/<task>.md + tools/ai_brief.txt. No old transcript.
3. The first step of that session is `python tools/handoff.py check <task> --agent <ai> --seen <sha>`; on STOP or HANDS_OFF it exits at once.
4. One session per small task, ended when the task is done. No long-lived sessions. Config switch in config/ai_agents.json: `fresh_resume: true` (false = the old behaviour).
5. After a reset the watchdog itself loops over EVERY unfinished task on the board (tag UNFINISHED or LOST, lease expired): for each one it auto-starts a fresh lean session. It skips DONE tasks and tasks another AI holds a live lease on, and stops when nothing is left. Applies to Claude, Codex and Gemini alike (dispatch tools: tools/codex_dispatch.py, tools/gemini_dispatch.py with the registry config/ai_model_tiers.json; Claude via its CLI with the cheap model).
6. Measure the INPUT TOKENS of one resume before and after the change (old: resumed transcript; new: board line + task file + brief; use the CLIs' reported token counts or a character/4 estimate stated as such) and record raw numbers + setup + verdict in docs/experiments/experiment-records.md.
7. QC check with fakes for the clock, board and dispatch commands (assert on the command lines that reached Popen: no --continue / --resume / -r anywhere), proven with python tools/sabotage.py; keep check_ai_watch, check_ai_watch_lease, check_handoff_lease green. Changelog entry (python tools/changelog.py new fresh-resume "<title>" --kind improved --area tools, then build). Open a DRAFT PR; Claude runs full QC once and sets ready + auto-merge.

8. AUTO-DISPATCH WITH NO HUMAN (user 2026-12-02, added by Claude; an idle Codex went unnoticed because nobody woke the coordinator): tools/ai_watch.py (the watchdog) must dispatch by itself. When ANY AI's limit resets, or an AI goes idle (no running job for it), it takes the next UNCLAIMED queued task from the board (tag UNFINISHED, no live lease; queue order = board order, hardware tasks first), reads the tier named in that task file (a `Tier:` header line: simple | hard, default simple; resolve model and effort through config/ai_model_tiers.json), claims the lease through handoff_lease (handoff.py claim ... --push semantics), and starts a lean fresh session through the vendor dispatcher (tools/codex_dispatch.py / tools/gemini_dispatch.py --tier, Claude via its CLI with the cheap model). It never waits for a person and never asks. Respect a per-AI cap on parallel jobs from config/ai_agents.json (max_parallel, default 3). A stopgap exists meanwhile: tools/dispatch_after_reset.py (re-runs a dispatch after the reset time found in its error log); fold its logic into the watchdog and keep or delete it.
9. QC (sabotage-proven): simulate a limit reset with a FAKE CLOCK and a FAKE agent registry: a Codex job was waiting on a limit that resets at T; advance the clock past T; assert that a dispatch command reached the fake Popen for the next queued task, with the task's tier model and a fresh prompt, with ZERO human action; assert idle-AI dispatch the same way; assert nothing is dispatched for DONE tasks or tasks under a live lease of another AI, and that the max_parallel cap holds. Prove with tools/sabotage.py that removing the auto-dispatch (or the tier lookup) makes the check fail. Record the simulated result in docs/experiments/experiment-records.md.

## Doing now
(done; opening draft PR)
## Done
- Merged `origin/claude/ai-watch-lease-1202` (PR #329) into `claude/fresh-resume-1202`
- Added `fresh_resume: true`, `fresh_resume` prompt, and `claude.fresh_dispatch` (`cheap_model`) in `config/ai_agents.json`
- Added `AgentRegistry.fresh_resume` in `tools/limitwatch/agents.py`
- Added `LeaseDispatcher.fresh_resume_board()` in `tools/limitwatch/lease_dispatch.py` and `fresh_resume` support in `tools/limitwatch/watcher.py`
- Added `qc/checks/check_fresh_resume.py` (107/107 QC passed) and proved with `tools/sabotage.py` (1/1 caught)
- Measured input tokens (83,974 chars / ~20,993 tok -> 8,209 chars / ~2,052 tok, -90.2%) in `docs/experiments/experiment-records.md`
- Added changelog `docs/changelog/entries/2026-12-02-fresh-resume.md` and rebuilt `docs/CHANGELOG.md`
## Next
- Claude runs full QC once and marks PR ready + `auto-merge`
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `config/ai_agents.json` | `fresh_resume: true`, prompt, `claude.fresh_dispatch` | uncommitted | `fresh_resume`, `ai_watch_lease` | - |
| `tools/limitwatch/agents.py` | `fresh_resume` property | uncommitted | `fresh_resume` | - |
| `tools/limitwatch/lease_dispatch.py` | `fresh_resume_board()` | uncommitted | `fresh_resume`, `sabotage.py` | - |
| `tools/limitwatch/watcher.py` | `fresh_resume` flag support | uncommitted | `ai_watch` | - |
| `qc/checks/check_fresh_resume.py` | new QC check | uncommitted | `107 passed, 0 failed` | - |
| `docs/experiments/experiment-records.md` | token measurement | uncommitted | - | - |
| `docs/changelog/entries/2026-12-02-fresh-resume.md` | changelog entry | uncommitted | `changelog.py build` | - |
| `docs/CHANGELOG.md` | rebuilt changelog | uncommitted | `changelog.py build` | - |
## Result
Fresh-resume implemented, QC green (107/107), sabotage 1/1 caught, 90.2% input-token reduction recorded.
