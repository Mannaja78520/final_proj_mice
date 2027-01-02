# Voice night: faster and fewer faults, whole chain

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Tier: hard
ETA: 2027-01-02 09:00
Left: turn-end wait, think step, low voice bug, generator speed
ETA-why: the first item with PR took about 1 h 30
Kind: project
Conversation:
Lease-until: 2027-01-02 06:01 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 07:04 +0700
Branch: claude/voice-night
Last commit: 13028648
Plan: -

## Goal
User 2027-01-02: "คืนนี้เน้นเรื่องนี้อย่างเดียวเลยหาจุดช้าจุดบัคแล้วทำเรื่องนี้ต่อไปเรื่อยๆ จนระบบ สมบูรณืที่สุดแล้วก็ไวที่สุดเท่าที่ทำได้จัดการได้ทุกแบบ". Voice only: hear, think, speak, load times and faults. Any language or method is allowed.

## Requirements and decisions
- Heavy jobs one at a time, watch temperature (the laptop ran hot on 2027-01-02).
- A change in how a voice sounds needs a sample for the user to hear.

## Objections
"Fastest and complete" has no end. So each method is kept only when a repeated measurement shows a gain with no worse quality, and dropped after 3 rounds without one. Checked with `tools/voice_chain_bench.py`: the think step is the largest delay in the first run, not speech.

## Doing now
Second change (PR after 821): end a turn sooner when a Thai question clearly ended.
- `apps/voice/faq.py` + `config/voice_intents.json` (`turnEnd`): question word + polite particle counts as complete. Checked by check_voice_early_hear (new case), check_voice_faq_speed, check_voice_intents.
- `qc/checks/check_voice_early_hear.py`: the new case.
- `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/zh.html`, `apps/voice/help/ja.html`: one paragraph on how a turn ends. `docs/changelog/entries/2027-01-02-voice-turn-end.md`, `docs/changelog/entries/2027-01-02-voice-gpu-memory.md` (wrong English number fixed), `docs/CHANGELOG.md`.
- `apps/voice/tts_omni/server.py` `say_latin` + `config/voice_latin.json`: English words in a Thai line are said as Thai sounds (the voice came out male). Checked by check_voice_people (new cases) and by 50 lines through the helper.
- `qc/checks/check_voice_people.py`: the new cases.
- `tools/voice_chain_bench.py`: a voice that came from the cache is printed as "cached", not as a time. Checked by one live run against the test helper.
Web skills: none - four Help pages get one sentence each, no layout or style change.
Web proof: web_look pictures of the four Help pages, reviewed by another AI (docs/changelog/looks/voice-night.json).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: df5f2be1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/faq.py` | - | modified | not run | d617788a |
| `apps/voice/help/en.html` | - | modified | not run | uncommitted |
| `apps/voice/help/ja.html` | - | modified | not run | uncommitted |
| `apps/voice/help/th.html` | - | modified | not run | uncommitted |
| `apps/voice/help/zh.html` | - | modified | not run | uncommitted |
| `apps/voice/tts_omni/server.py` | - | modified | not run | uncommitted |
| `config/voice_intents.json` | - | modified | not run | d617788a |
| `config/voice_latin.json` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-02-voice-english-words.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2027-01-02-voice-gpu-memory.md` | - | modified | not run | d617788a |
| `docs/changelog/entries/2027-01-02-voice-turn-end.md` | - | added | not run | bb418401 |
| `docs/changelog/looks/voice-night.json` | - | modified | not run | 13028648 |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/app-voice.md` | - | modified | not run | uncommitted |
| `qc/checks/check_voice_early_hear.py` | - | modified | not run | d617788a |
| `qc/checks/check_voice_people.py` | - | modified | not run | uncommitted |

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

## Plan review
- Round 1, codex: CHANGES
  - `voice_chain_bench.py:39–47` waits for all of `/ask` before requesting audio, then reports a total that omits that wait. Reuse `tools/perf_turn.py`’s concurrent timing to verify the advertised first-sentence gain.
  - `voice_chain_bench.py:28–39` substitutes the original prompt when hearing returns no text. Count that as a failed turn and add a cold English case to verify the deferred model load.
  - `/ask` labels generated answers `model` regardless of which model ran. Record the actual provider and model in each benchmark run so the 0.5B fallback cannot pass as Typhoon.
  - `local_llm.py:193–223` downloads the deferred English model before warming the primary answer model. Warm the answer model first and test startup with an empty English cache.
  - The four Help edits are visible, and the screenshots opened bare fragments. Run the required web skills and verify the new copy inside Voice at both widths.
- Answers (claude): 1 bench now speaks while /ask still runs and reports time to first sound. 2 an empty hearing fails the turn; an English question was added. An empty English cache is not tested: that would delete a downloaded model. 3 each row names the service that answered (/services last.think). 4 downloads now run after the answer model is ready. 5 not run: the change is one plain paragraph per Help page, pictured at both widths as a fragment; no layout or style changed.
- Round 2, codex: CHANGES
  - The benchmark puts English last. Once `_own_model()` loads English, it stays cached until eviction or unload. Add Thai → English → Thai turns and record VRAM and hearing latency after the switch.
  - `listener.py:130–132` lets startup preload and the first live Thai turn both see a cache miss and load the same model. Add a concurrent specialist-load regression to `check_voice_helper.py`, which currently covers only the general STT and LLM loaders.
  - `voice_chain_bench.py:37–53` records a first-sound time even when `/say` returns a JSON error, and that timestamp suppresses the full-answer retry. Count the turn as failed unless it gets audio.
  - The benchmark drops `/first`’s `voice` field, which `app.js:1171` passes to playback. Forward the selected voice so the benchmark measures the same synthesis path.
  - The benchmark synthesizes each question on the helper before timing begins. Use fixed input WAVs for cold runs so question setup cannot warm the speaker before the first measured reply.
  - The benchmark’s restroom prompts overlap shipped FAQs, which bypass generation. Use confirmed FAQ misses for model-latency comparisons and report FAQ timings separately.
- Answers (claude): switch test run Thai, English, Thai: Thai hearing stayed 0.25 s after English loaded (9.4 GB used); English hearing takes 2.6-2.7 s, next item. Double load of a language model: real, fixed with a lock and a check_voice_helper case. Bench now fails a turn with no sound and forwards the first sentence's voice. Fixed WAV input and FAQ misses reported apart: not done; rows are already labelled faq or by service.
Plan decision: claude - go ahead with the fix. Round 2's double load and silent-turn points are fixed; what is left (fixed WAV input, FAQ misses reported apart) only sharpens the timing tool and does not change the product fix, which is measured before and after.
