# Speed up our code as much as possible (never lower quality)

Owner: claude
Updated: 2026-12-01 10:00 +0700
Branch: claude/project-thread-i9qfa4
Last commit: this checkpoint
Plan: user 2026-12-01 "มีการเพิ่มความเร็วโค้ดให้มากที่สุดเท่าที่เป็นไปได้ด้วยได้ไหม"

## Goal
Profile our apps (hub, voice), fix the biggest real-time hot spots (p95/p99 first), record before/after numbers. Never reduce quality. Friend repos untouched.

## Doing now
Round 3 (coordinator go 2026-12-01 13:06Z): speak the model answer's first sentence while the model still writes. Design: Ollama SSE stream (providers.openai_think on_text) -> Answerer releases the first whole sentence only when the SAME post-processing (clean/tidy/language guard/name/manner) gives a stable prefix -> /first long-poll slot -> page speaks it, then the rest; final answer must start with it, else page speaks the whole answer. Coding now.

## File status
Baseline: 6da5d6a (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/discovery.py` | Finder serve_stale: last list now, one background sweep | done | check_serve_stale, check_discovery (quick, cloud) | this checkpoint |
| `main_python/main.py` | MODULES/HUBS serve_stale 60/120 | done | check_serve_stale | this checkpoint |
| `main_python/hub_probe.py` | probe_usb_all serves stale + background probe | done | check_serve_stale, rs485/bus checks | this checkpoint |
| `main_python/cam_relay.py` | pc_devices stale-while-refresh, empty list re-read in 5 s | done | check_serve_stale | this checkpoint |
| `main_python/hub_modules.py` | remote_modules asks other hubs in parallel | done | check_one_module_list | this checkpoint |
| `apps/voice/faq.py` | prepared questions, per-thread matcher, exact quick_ratio bound | done | check_voice_faq_speed, check_voice_answers, check_voice_fast | this checkpoint |
| `apps/voice/langs.py` | per-letter script cache | done | 196608 code points equal | this checkpoint |
| `qc/checks/check_serve_stale.py`, `qc/checks/check_voice_faq_speed.py` | new checks | done | sabotage 4/4 and 4/4 | this checkpoint |
| `docs/experiments/experiment-records.md`, `docs/experiments/figures/2026-12-01_speed_hub_voice.png` | numbers + chart | done | - | this checkpoint |
| `docs/changelog/entries/2026-12-01-*.md`, `docs/CHANGELOG.md`, `docs/systems/*.md` | entries, generated | done | changelog check ok | this checkpoint |

## Facts found
- main_python/discovery.py:153 Finder.find holds the lock across the whole sweep; every caller after `ttl` waits for it.
- main_python/hub_probe.py:351 probe_usb_all: 8 s cache, a probe of all cables takes 3-5 s (measured 2026-08-19), run inside GET handlers.
- main_python/cam_relay.py:242 pc_devices caches only a non-empty list: no webcam = ffmpeg list on every /api/cameras.
- main_python/hub_modules.py:232 remote_modules asks each other hub one after another, 6 s timeout each.

## Done
- Hub lists: p95 7.3 s -> 4.5-7 ms (cloud). Voice FAQ match 21/35 -> 2.8/7.6 ms p50/p95, identical results.
- Cloud baseline (hub alone, no boards): /api/cameras p50 58 / p95 7265 ms; /api/modules p50 1.8 / p95 7296 ms.

## Next
1. Re-measure hub lists on the PC with real boards (lab session). 2. Voice /ask and /transcribe under load (GPU-bound; scheduler already in).
