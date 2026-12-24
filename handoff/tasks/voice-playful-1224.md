# Voice: more natural and playful

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: project-thread-laptop
Lease-until: 2026-12-24 23:49 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 23:04 +0700
Branch: claude/voice-laptop-checks-1224
Last commit: -
Plan: -

## Goal
User 2026-12-24 (thread "Make voice natural and playful"): the voice sounds unnatural; make it able to tease the person it talks to. How?

## Requirements and decisions
- Teasing uses call_as when known, never guesses a name, never about looks; the level is adjustable (coordinator, 2026-12-24). Levels = the existing manners polite / friendly / playful / sassy.
- Voice choice is the user's: samples first, then wire it in. Open: which sample.

## Doing now
Laptop checks done (2026-12-24 night, Claude). Delivering the one code fix they found.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/answerer.py` | the prompt no longer adds คุณ before a name such as พี่บอส | done | QC --changed | this checkpoint |
| `qc/checks/check_voice_styles.py` | check for it | done | QC --changed | this checkpoint |
| `docs/changelog/entries/` voice-title-once, `docs/CHANGELOG.md` | entry | done | QC --changed | this checkpoint |
| `handoff/tasks/voice-playful-1224.md` | results | done | not run | this checkpoint |

## Facts found
- Manner wording reaches model answers only, not saved answers (answerer.py `_think_prompt`).
- Laptop 2026-12-24 23:00: th-TH-PremwadeeNeural answered 0/5 (NoAudioReceived, 2.7-3.0 s); Niwat 5/5 (0.8-1.3 s). Through the app Niwat stands in: first line 3.7 s, later lines 1.0-1.6 s while marked down.
- Laptop: the four Multilingual voices are listed under th and all answer. 5 direct tries each: 0.6-1.0 s (Andrew once 6.3 s; a first line slower than 3 s is spoken by Niwat and Andrew is skipped for 5 min).
- Laptop: `.local/local_ai.json` points Ollama at D:\local-ai\ollama-models, which holds no model; typhoon25-4b is in D:\AI\local-ai\ollama-models. So the hub's Voice falls back to Qwen 0.5B. Setting NOT changed (user's).
- Playful with typhoon25-4b, 3 wordings x 13 questions: current = hardly teases, no looks, repeats the question at times; "must tease" = more jokes but invents memories; with examples = copies them and one answer looped. None shipped: the 4B model is the limit.
- "เดาสิว่าเราชื่ออะไร" matches the saved answer for the robot's own name.
- Samples (PC only): .local/voice-samples-2026-12-24 in the main folder.

## Next
1. User picks a voice from the samples; hears it on the robot speaker.
2. User decides: fix the Ollama models folder; better teasing by saved answers or a bigger/online model.

## Blocked
- Nothing; both choices are the user's.
