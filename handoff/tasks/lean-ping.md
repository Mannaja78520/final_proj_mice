# Make the Claude availability ping load nothing but the word ok

Owner: claude
Kind: project
Status: doing
Updated: 2026-12-26 00:12 +0700
Branch: claude/lean-ping

## Goal
Cut unneeded token use without losing quality or follow-up ability (user, 2026-12-25). This part: the availability ping.

## Doing now
Add safe mode, no MCP, no tools and a one-line system prompt to the Claude ping argv in `config/ai_agents.json`.
Check: one test line in `qc/checks/check_ai_watch_lease.py`, one real ping, the model test, QC --changed.
