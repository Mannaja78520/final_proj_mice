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
Investigation only; no UI, no product code.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- tools/codex_dispatch.py makes `codex exec` threads visible in the Codex app by editing its local database.

## Done
- -

## Next
1. With agy (and only read the help text of codex and claude): start a tiny session ("reply with the word ok"),
   stream the reply, resume it, find where history is stored, and check whether it shows in the Antigravity app list.
   Write under Facts found what was proven, what was not, and what would break. At most 25 lines. Commit, do not push.

## Blocked
- nothing
