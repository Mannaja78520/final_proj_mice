# Spike: chat with an AI CLI from our own panel (Gemini first)

Owner: gemini:chat-spike-1210
Conversation: -
Lease-until:
Status: doing
Updated: 2026-12-10 23:58 +0700
Branch: claude/triage-router-1210
Last commit: -
Plan: -

## Goal
User 2026-12-10: a chat panel per AI: sign in with the CLI's own official login, send messages, see replies as they
come, keep history, resume, and if possible see the same conversation in the vendor's own app. No web scraping.

## Doing now
Step 1 done; awaiting next direction.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/chat-panel-spike-1210.md | Record agy spike + codex/claude help findings | uncommitted | agy stream+resume+list verified | - |

## Facts found
- tools/codex_dispatch.py makes `codex exec` threads visible in the Codex app by editing its local database.
- Proven (agy): `agy --output-format stream-json --effort low -p "reply with the word ok"` streams NDJSON (`init`, `step_update` with `text_delta`, `result`); `--resume <id>` continued `aec4e035-4dad-42b8-9c07-e549360a3aad` (`num_turns: 2`).
- Proven (agy storage & list): saved in `~/.gemini/antigravity-cli/conversations/<uuid>.db` (SQLite) + `brain/<uuid>/` + `presence/<uuid>.lock`; appears in `agy conversations list --limit 0`.
- Proven (Antigravity app): Desktop app uses `~/.gemini/antigravity/conversations/<uuid>.db`; CLI session `aec4e035-...` is NOT there (separate store).
- Proven (codex & claude help): `codex exec --json` + `exec resume` + `login/logout`; `claude -p --output-format stream-json --input-format stream-json --resume <id>` + `auth` (`C:\Users\manma\.local\bin\claude.exe`).
- Not proven: `agy --input-format stream-json` multi-turn stdin; live `codex`/`claude` runs; `agy login`/`usage` flow; whether Desktop app can load `antigravity-cli` DBs.
- What would break: (1) `agy -p --output-format ...` fails because `-p` eats the next token as prompt (put `-p "prompt"` last or `-p="..."`); (2) `agy conversations list` defaults to top 20 by size, hiding new small chats without `--limit 0`; (3) CLI chats do not show in Antigravity Desktop app without bridging `antigravity-cli` -> `antigravity`.

## Done
- Step 1: ran `agy` stream-json + resume + storage/app check, read `codex`/`claude` help.

## Next
- Decide next spike step (e.g., test `agy --input-format stream-json` or Desktop DB bridge).

## Blocked
- nothing
