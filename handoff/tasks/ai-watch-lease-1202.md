# ai-watch-lease-1202 — limit watcher: lease-aware reassign, cheap ping, return after reset

Owner: (unclaimed: run python tools/handoff.py check ai-watch-lease-1202 --agent gemini, then claim with your agy conversation id). Coordinator: Claude. Read CLAUDE.md, HANDOFF.md (board only), tools/ai_brief.txt first. Keep THIS file current at every step and push a WIP commit around every step. Standing user permissions: run anything, bypass prompts; PR with label auto-merge after full QC green (python qc/run_qc.py --quiet, once before merge). Never touch friend repos, APOE/Kittifirst. Changelog: python tools/changelog.py new <slug> "<title>" --kind improved --area tools, then build. Every fix needs a QC check proven by python tools/sabotage.py. Max 3 rounds.

Context: tools/ai_watch.py + tools/limitwatch/ + config/ai_watch.json already exist (2026-10-29): they read usage-limit messages from the AIs' logs, resume the worker after the reset, and when the reset is far (handoff_if_reset_over_hours) hand open handoff/tasks to the next AI in handoff_order. PR #309 (merged) added leases: tools/handoff_lease.py (Task, claim, release, board, verdicts), tools/handoff.py check|claim|renew|release|board, QC check_handoff_lease, and ai_watch.refresh_board() writing .local/handoff_board.md and logging LOST tasks. Read tools/handoff_lease.py first (its docstring is the rule).

User asks (2026-12-02): make the watcher the single dispatcher, config-driven (config/ai_watch.json, config/ai_agents.json if you need a registry of agents: id, vendor, cli, models incl. a cheap tier per vendor from 'codex' model list / 'agy models' / Claude Haiku), OOP small classes:
1. PING each AI periodically (every few minutes, low priority, tiny cheap call: codex exec with the lightest model, agy -p one-word prompt with the lightest Gemini, claude -p with Haiku) to learn: limited or not, reset time (parse with the existing reset_time.py patterns), back yet; log it (.local/ai_watch/ping.log) and keep per-AI state available/unavailable-until.
2. REASSIGN: when the owner of a WORKING task goes LOST (lease ended + owner AI unavailable) or its AI is limited, pick the next AVAILABLE AI from the fallback order in config, claim the task through handoff_lease (python tools/handoff.py claim ... --push semantics: create-exclusive lock + Owner line pushed; a refused push = back off), record the move in the task file (Owner, Conversation) and the board, and start that AI with the dispatch tools (tools/codex_dispatch.py, tools/gemini_dispatch.py; Claude via its CLI) with a SHORT prompt that points at the task file (no history repeat).
3. RETURN: when the original AI is back (ping ok / reset passed) and nobody is mid-step on that task (lease expired or released), give the work back the same way; never while a live lease exists.
4. UNCLEAR state (no recent heartbeat but the process is alive): ask the owner inside the SAME conversation (codex resume <id> / agy -r <id>), one short status question at the cheapest effort, and write the answer into the task file instead of guessing.
5. DONE only when the last commit is on origin (handoff_lease.on_origin), never an AI's self-report.
Tests: fakes for clock, ping results and the dispatch commands (assert on the command lines that reached Popen); QC check proven with tools/sabotage.py; the exact incident scenario already has check_handoff_lease: do not weaken it. Keep existing ai_watch behaviour working (check_ai_watch must stay green). Report a short summary in ## Result.

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
