# Voice night: faster and fewer faults, whole chain

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: hard
ETA: 2027-01-02 07:30
Left: measure chain with the real think model, then fix the slowest step
ETA-why: one measure-fix-verify round plus QC took about 2 hours in voice-speed2
Kind: project
Conversation:
Lease-until: 2027-01-02 06:01 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 05:17 +0700
Branch: claude/voice-night
Last commit: -
Plan: -

## Goal
User 2027-01-02: "คืนนี้เน้นเรื่องนี้อย่างเดียวเลยหาจุดช้าจุดบัคแล้วทำเรื่องนี้ต่อไปเรื่อยๆ จนระบบ สมบูรณืที่สุดแล้วก็ไวที่สุดเท่าที่ทำได้จัดการได้ทุกแบบ". Voice only: hear, think, speak, load times and faults. Any language or method is allowed.

## Requirements and decisions
- Heavy jobs one at a time, watch temperature (the laptop ran hot on 2027-01-02).
- A change in how a voice sounds needs a sample for the user to hear.

## Objections
"Fastest and complete" has no end. So each method is kept only when a repeated measurement shows a gain with no worse quality, and dropped after 3 rounds without one. Checked with `tools/voice_chain_bench.py`: the think step is the largest delay in the first run, not speech.

## Doing now
Fix the card overflow found by `tools/voice_chain_bench.py` (new; owner added in `docs/systems.json`).
- `apps/voice/local_llm.py`: spare model only when the local AI is not ready; load only the listed hearing models. `apps/voice/listener.py`: warm a fresh GPU hearing model. `config/voice_providers.json`: `local.hear.preload`. Checked by check_voice_stt 33, check_voice_helper 27, check_voice_services 28, check_voice_idle_unload 21 and the bench before/after.
- `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/zh.html`, `apps/voice/help/ja.html`: say what changes for the user. `docs/changelog/entries/2027-01-02-voice-gpu-memory.md`, `docs/CHANGELOG.md`.
Web skills: none - four Help pages get one sentence each, no layout or style change.
Web proof: web_look pictures of the four Help pages, reviewed by another AI (docs/changelog/looks/voice-night.json).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- A worktree has no `.local/local_ai.json`, so `tools/ollama_serve.py` starts Ollama on 11435 with the default model folder, without `typhoon25-4b`. Think then falls back to the 0.5B model. Copy the file into the worktree before measuring.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Tried
- Tried 2027-01-02 05:33:44 claude (normal): a code change - failed: still red: check_voice_stt
