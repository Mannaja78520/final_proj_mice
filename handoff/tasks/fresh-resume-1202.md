# fresh-resume: after a limit reset every unfinished task gets a fresh lean session, never an old transcript

Owner:
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: <doing | done (done counts only when the Last commit is on origin)>
Updated: 2026-12-02 21:30 +0700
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

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
