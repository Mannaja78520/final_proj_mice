# Voice: less graphics memory for the startup models, and one listening model for Thai and English?

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini
Late: missed 2027-01-02 14:35: 3 of 9 STT configs already saved; ~10m GPU benches + 20m code/tests/QC/PR (was left: STT bench, Typhoon VRAM check, OmniVoice VRAM bench, zero-loss code + QC + draft PR)
ETA: 2027-01-02 17:10
Left: remaining STT configs, Typhoon VRAM check, OmniVoice VRAM/quality bench, zero-loss code + QC + draft PR
ETA-why: 3 of 9 STT configs already saved; ~10m GPU benches + 20m code/tests/QC/PR
Queue-reason: wake
Priority: urgent
Tier: hard
Queue: auto
Kind: project
Conversation: auto-20270102163053
Lease-until: 2027-01-02 17:15 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 16:37 +0700
Branch: claude/voice-vram
Last commit: 049bd361
Plan: -

## Goal
User 2027-01-02, about the startup list (speech generation 3.2 GB, Typhoon 2.7 GB, Thai listening 1.9 GB): "ลดได้ไหม". And: why are Thai and English listening loaded separately, can one model hear both? Reply in Thai, plain words, in the project thread or a report the user can read.

## Requirements and decisions
- Keep only changes that lose no quality; report VRAM, speed and error rate before and after (2027-01-02, coordinator note to the thread).
- Measure through the product path on the owner's RTX 5070 Ti laptop with the card otherwise free (no local-model job running).
- A model download needs the user's yes first (large-v3-turbo is not on this PC).
- Record every number in docs/experiments/experiment-records.md; test clips and audio stay out of git.

## Objections
- q4_0 KV cache for Typhoon was rejected twice (`docs/experiments/experiment-records.md:337-360`, `817-848`); `num_ctx=1024` cuts off 6/81 real Voice calls and `num_ctx=1536` saves ~38 MiB (1.5%, requires recreating Modelfile because `PARAMETER num_ctx 2048` overrides `OLLAMA_CONTEXT_LENGTH`). Verified `D:\AI\local-ai\ollama-models\blobs\sha256-45738c...` still sets `"num_ctx":2048` and weights file is 2,382 MiB (`typhoon2.5-qwen3-4b-q4_k_m.gguf`).
- Whisper Thai `int8_float16` was rejected for quality (`docs/experiments/experiment-records.md:476`: 2069 -> 1149 MiB, text similarity 0.72 mean, min 0.44). Do not repeat without a new reason.
- Thai-trained medium hears Thai only (`apps/voice/listener.py` `_own_model`); `small` got 28% Thai CER vs 2.3%. Startup currently loads TWO Whisper models (`small` for `_detect` + `Thaweewat/whisper-th-medium-ct2` for `th`), then a THIRD (`medium`) on first English clip (`config/voice.json`, `config/voice_providers.json`).
- OmniVoice (`apps/voice/tts_omni/server.py`) loads `HiggsAudioV2TokenizerModel` in fp32 (~805 MB weights) with its full 12-layer HuBERT `semantic_model`, `encoder_semantic`, `decoder_semantic`, `acoustic_encoder`, `fc`, `fc1` left on GPU forever even though `decode()` only uses `quantizer`, `fc2`, `acoustic_decoder`. Any non-bit-exact OmniVoice change needs WAV samples for the user's ear before shipping.

## Doing now
Step 1: Benchmark Whisper STT on 20 Thai + 20 English clips with room noise (Edge TTS, stored in `.local/voice_samples/vram-0102/`, out of git) under `BENCH_LOCK`: compare current (`small` detect + `th-medium` + `en: medium`) vs `small` on CPU + `th-medium` vs `medium` alone for both vs `th-medium` alone vs `th-medium` + `small` for EN. Measure CER/WER, language detection accuracy, latency, and nvidia-smi VRAM delta.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 42e2db60b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/voice-vram.md` | updated objections, plan, facts | done | n/a | uncommitted |
| `docs/experiments/experiment-records.md` | raw VRAM/quality/speed numbers | pending | not run | uncommitted |

## Facts found
- Downloaded on this PC (`C:\Users\manma\.cache\huggingface\hub`): faster-whisper `base`, `small`, `medium`; `Thaweewat/whisper-th-medium-ct2`; `biodatlab/whisper-th-medium-combined`; `openai/whisper-tiny`.
- Startup Voice models (`apps/voice/service.py:1456-1457`, `local_llm.py:185-204`, `speaker.py:820-831`): (1) `small` (detect/general) + `Thaweewat/whisper-th-medium-ct2` (`preload: ["th"]`), (2) Ollama `typhoon25-4b` Q4_K_M (`2,497,276,128` bytes = 2,382 MiB weights, `num_ctx=2048`, `kvCache=q8_0`, `flashAttention=true`, `numParallel=1`), (3) OmniVoice (`k2-fsa/OmniVoice`: 2.45 GB fp32 -> 1.23 GB fp16 + `audio_tokenizer` 806 MB fp32).
- `HiggsAudioV2TokenizerModel.decode()` (`modeling_higgs_audio_v2_tokenizer.py:565-593`) and `omnivoice.py:849-862` verified: after startup `create_voice_clone_prompt()`, `generate()` uses ONLY `quantizer`, `fc2`, `acoustic_decoder`; `semantic_model`, `encoder_semantic`, `decoder_semantic`, `acoustic_encoder`, `fc`, `fc1` are unused. `omnivoice.py:852` also natively transfers tokens to `audio_tokenizer.device`.
- Initial STT results (20 TH + 20 EN clips, `.local/voice_samples/vram-0102/`):
  - `current_startup_plus_en`: +2750 MiB startup (`small` +790, `th-med` +1960), +4678 MiB after EN (`medium` +1928); noisy12 det 20/20 TH, 20/20 EN, TH CER 2.05%, EN WER 2.00% (only "Wi-Fi" hyphen), det 46.5 ms.
  - `medium_single_gpu`: +2134 MiB, det 20/20+20/20, EN WER 2.00%, TH CER 28.47% noisy / 100.84% clean (unusable for Thai).
  - `th_medium_single_gpu`: +2134 MiB, TH CER 2.05% noisy / 0.67% clean, BUT EN det 0/20 (guesses `th` ~0.99); oracle `language="en"` WER 2.00% noisy / 2.50% clean (en19 clean dropped 2 words).
  - `small_cpu_th_gpu_en_th_gpu`: +2134 MiB, det 20/20+20/20, noisy TH CER 2.05%, EN WER 2.00%, BUT CPU `small` detect took 2262.5 ms median (49x slower than GPU 46.5 ms).
- OmniVoice venv (`E:\final_proj\MICE\mice_system\.local\tts_omni\venv`) has `include-system-site-packages = true` with `torch 2.11.0+cu128`, `bitsandbytes 0.50.2`, `transformers 5.17.0`, `faster-whisper 1.2.1`, `ctranslate2 4.8.2`, `edge-tts 7.3.1`.
- GPU RTX 5070 Ti Laptop 12227 MiB is free (0 MiB idle before bench).

## Done
- Inspected Voice startup path, Whisper configs/listener, Ollama manifest/blobs, OmniVoice + HiggsAudioV2TokenizerModel internals, and prior experiment records.

## Next
1. Run STT benchmark (20 TH + 20 EN noisy clips) under `BENCH_LOCK`, then Typhoon Ollama VRAM check, then OmniVoice VRAM/quality bench.

## Blocked
- nothing
