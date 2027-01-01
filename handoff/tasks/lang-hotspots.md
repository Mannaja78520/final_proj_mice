# Mix languages per job: measure first, port only real hot spots

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA3XNj7g2ks2rJB9Q4rgZwTKd
Lease-until: 2027-01-01 13:19 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:19 +0700
Branch: claude/lang-hotspots-0101
Last commit: -
Plan: -

## Goal
User 2027-01-01: mix programming languages per job. Move slow parts to C/C++, Rust or whatever suits each job best; profile first, port only where a measurement shows a clear gain, one part per PR, behaviour and tests unchanged, install stays one command, record numbers. Our apps only (no friend apps, not the NUC).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
PR 1: `main_python/stream_audio.py` WAV mix and resample on numpy (C), pure Python fallback, same bytes (`check_stream_audio`). Virtual camera belongs to task camera-speed.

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
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
