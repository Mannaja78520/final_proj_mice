# Voice: less graphics memory for the startup models, and one listening model for Thai and English?

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: hard
Queue: auto
Kind: project
Conversation: auto-20270102132847
Lease-until: 2027-01-02 14:13 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 13:28 +0700
Branch: claude/voice-vram
Last commit: -
Plan: -

## Goal
User 2027-01-02, about the startup list (speech generation 3.2 GB, Typhoon 2.7 GB, Thai listening 1.9 GB): "ลดได้ไหม". And: why are Thai and English listening loaded separately, can one model hear both? Reply in Thai, plain words, in the project thread or a report the user can read.

## Requirements and decisions
- Keep only changes that lose no quality; report VRAM, speed and error rate before and after (2027-01-02, coordinator note to the thread).
- Measure through the product path on the owner's RTX 5070 Ti laptop with the card otherwise free (no local-model job running).
- A model download needs the user's yes first (large-v3-turbo is not on this PC).
- Record every number in docs/experiments/experiment-records.md; test clips and audio stay out of git.

## Objections
- q4_0 KV cache for Typhoon was rejected earlier (docs/experiments/experiment-records.md, KV sections): do not repeat it without a new reason.
- Whisper Thai int8_float16 was rejected for quality (same file, "Rejected: Whisper th-medium int8_float16"): 2069 -> 1149 MiB but text similarity 0.72 mean.
- Thai-trained medium hears Thai only (apps/voice/listener.py `_own_model`); whisper small got 28% of Thai letters wrong against 2.3%. One model for both must be compared against that.

## Doing now
Not started. Steps: (1) bench on Thai and English clips with noise (Edge voices, 20 sentences each): current pair vs multilingual `medium` for both vs Thai medium for both: CER/WER, language detection, time, VRAM (nvidia-smi delta). Config: config/voice_providers.json local.hear.byLanguage, apps/voice/listener.py. (2) Typhoon: context size and what Ollama really allocates. (3) speech generation (apps/voice/tts_omni/server.py): precision / parts loaded on demand; any change needs samples for the user's ear.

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
- Downloaded on this PC: faster-whisper base, small, medium; Thaweewat/whisper-th-medium-ct2; biodatlab th-medium-combined; openai tiny.
- The second listening load is English (`medium`) next to Thai; `small` detects the language (config/voice.json stt.model).

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
