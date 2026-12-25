# Voice: owner records their own reference (waiting for the owner)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: blocked
Waiting-for: person
Updated: 2026-12-25 03:32 +0700
Branch: claude/voice-persona-1225
Last commit: -
Plan: -

## Goal
The owner records their own voice later, when ready, and it becomes a reference voice.

## Requirements and decisions
- 2026-12-25, project thread: the owner's own recording is postponed until the owner is ready; work goes on with the existing voices and the add-from-file path, and nothing else waits for this.
- 2026-12-25: the voice must be one the owner or the person allowed; never tick consent for them; audio stays on this PC and is never committed.
- Open: which of the two voices in the old recording is the owner's.

## Doing now
Nothing. Waiting for the owner.

## File status
No edits: the script to read is a file on this PC only (.local/voice_source/new_recording/).

## Facts found
- The old recording holds two distinct voices (about 125-150 Hz and 200-275 Hz); who is who is not verified.

## Done
- Reading script written on this PC in .local/voice_source/new_recording/.

## Next
1. When a recording is in that folder: cut usable parts, check one speaker, let the owner listen, then add it as a voice.

## Blocked
- A person: the owner has to record.
