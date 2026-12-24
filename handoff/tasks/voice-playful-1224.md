# Voice: more natural and playful

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: project-thread-laptop
Lease-until: 2026-12-25 01:43 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 00:58 +0700
Branch: claude/voice-laptop-checks-1224
Last commit: 89697c17
Plan: -

## Goal
User 2026-12-24 (thread "Make voice natural and playful"): the voice sounds unnatural; make it able to tease the person it talks to. How?

## Requirements and decisions
- Teasing uses call_as when known, never guesses a name, never about looks; the level is adjustable (coordinator, 2026-12-24). Levels = the existing manners polite / friendly / playful / sassy.
- Voice choice is the user's: samples first, then wire it in. Open: which sample.

## Doing now
Laptop checks done (2026-12-24 night, Claude). Delivering the one code fix they found.

Plan (file: why; how it is checked):
- `apps/voice/answerer.py`: no คุณ before a name that has a title; `check_voice_styles`.
- `main_python/resource_hardware.py`: GPU query limit 1.5 s to 5 s, a sleeping laptop GPU needs 2.3 s; timed on the GPU, `check_health_fast`, `check_resource_policy`.
- `apps/voice/user_voice.py`: own-voice switch per PC (`voice/own_voice.json`); `check_voice_user_clips`.
- `config/voice_clips.json`: comment that names the per-PC switch; `check_voice_user_clips`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a60fbf1c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/answerer.py` | the prompt no longer adds คุณ before a name such as พี่บอส | modified | QC --changed | 49bc3f4e |
| `apps/voice/user_voice.py` | - | modified | not run | uncommitted |
| `config/voice_clips.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-24-voice-title-once.md` | - | added | not run | 49bc3f4e |
| `docs/changelog/entries/2026-12-25-voice-gpu-wait.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `main_python/resource_hardware.py` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_styles.py` | check for it | modified | QC --changed | 49bc3f4e |
| `qc/checks/check_voice_user_clips.py` | - | modified | not run | uncommitted |

## Facts found
- Manner wording reaches model answers only, not saved answers (answerer.py `_think_prompt`).
- Laptop 2026-12-24 23:00: th-TH-PremwadeeNeural answered 0/5 (NoAudioReceived, 2.7-3.0 s); Niwat 5/5 (0.8-1.3 s). Through the app Niwat stands in: first line 3.7 s, later lines 1.0-1.6 s while marked down.
- Laptop: the four Multilingual voices are listed under th and all answer. 5 direct tries each: 0.6-1.0 s (Andrew once 6.3 s; a first line slower than 3 s is spoken by Niwat and Andrew is skipped for 5 min).
- Laptop: `.local/local_ai.json` points Ollama at D:\local-ai\ollama-models, which holds no model; typhoon25-4b is in D:\AI\local-ai\ollama-models. So the hub's Voice falls back to Qwen 0.5B. Setting NOT changed (user's).
- Playful with typhoon25-4b, 3 wordings x 13 questions: current = hardly teases, no looks, repeats the question at times; "must tease" = more jokes but invents memories; with examples = copies them and one answer looped. None shipped: the 4B model is the limit.
- "เดาสิว่าเราชื่ออะไร" matches the saved answer for the robot's own name.
- Samples (PC only): .local/voice-samples-2026-12-24 in the main folder.

- 2026-12-25 user: all the Microsoft samples sound too AI; asks if the natural voice they tried is gone.
- It is not gone: `.local/tts_spark` in the main folder is a junction to D:\moved_from_E\tts_spark, which no longer exists; the whole install (12 GB) is at D:\Projects\MICE\backups\moved_from_E\tts_spark. So the feeling voice and the six saved voices do not start on this PC.
- 2026-12-25 link repointed to D:\Projects\MICE\backups\moved_from_E\tts_spark (old target D:\moved_from_E\tts_spark).
- CPU cause: the GPU query gave up after 1.5 s; a sleeping GPU answers in 2.3 s. Now 5 s; 0.9-5.1 s a line.
- Own voice is on for this PC only (voice/own_voice.json + speaker.json in the active character folder, ignored by Git); tokens from speaker_B. Default voice unchanged.
- The old `scratch/voice-human|clear|a45-24` sample folders were not found on D: or E:.
- New samples (PC only): .local/voice-samples-2026-12-25 in the main folder.

- 2026-12-25 check_voice_user_clips failed twice: (1) a broken own_voice.json raised registry.RegistryError, which is not a ValueError; fixed in user_voice.py. (2) "a broken own_voice.json changes nothing": wrong idea was that `off` and `on_ref` keep their own settings; they share one temp voice_clips.json, so the test itself was wrong. Fixed by writing the settings right before each assertion.

## Next
1. Full changed QC, PR, merge; update the main folder and restart the hub if it runs this code.
2. User picks a voice on the Voice page; hears it on the robot speaker.
3. User decides: fix the Ollama models folder; better teasing by saved answers or a bigger/online model.

## Blocked
- Nothing.
