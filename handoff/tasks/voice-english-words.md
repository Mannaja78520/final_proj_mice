# Voice: English words said whole

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 17:33 +0700
Branch: claude/voice-english-words
Last commit: -
Plan: voice_say pairs picked by trial

## Goal
"ชอบรวบคำที่เป็นภาษาอังกฤษอะเอาไม่รวบคำสิ" (user 2026-12-25, after the voice samples in persona-1225-new).

## Requirements and decisions
- English words must be said whole (user 2026-12-25, project thread).
- New samples go in a new folder under .local/voice_samples/; old samples stay; audio never goes to git (brief 2026-12-25).
- Open: which spelling of MICE sounds right to the user. มายซ์ is picked from speech-to-text only; no person has listened.

## Plan review
Plan decision: fix in the existing pairs file (config/voice_say.json), pick each pair by a 3-take trial; no new code, no checkpoint change.

## Doing now
Pairs, check, record and change log written; next QC, review, PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: fb405ad7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/voice_say.json` | pairs for English words | done | check_voice_teasing | this checkpoint |
| `qc/checks/check_voice_teasing.py` | tests for the pairs | done | run by QC | this checkpoint |
| `docs/experiments/experiment-records.md` | trial record | done | not run | this checkpoint |
| `docs/changelog/entries/2026-12-25-voice-english-words.md` | change log | done | changelog build | this checkpoint |
| `handoff/tasks/voice-english-words.md` | this task | done | not run | this checkpoint |

## Facts found
- apps/voice/spoken_form.py - swaps written for spoken text before every voice (speaker.say).
- config/voice_providers.json "feeling" - temperature 0.3, split 0, tempo 1: the voice is not sped up.

## Done
- nothing merged yet

## Next
1. QC, independent review, PR.

## Blocked
- nothing
