# Speed up our code as much as possible (never lower quality)

Owner: claude
Updated: 2026-12-01 10:00 +0700
Branch: claude/project-thread-i9qfa4
Last commit: this checkpoint
Plan: user 2026-12-01 "มีการเพิ่มความเร็วโค้ดให้มากที่สุดเท่าที่เป็นไปได้ด้วยได้ไหม"

## Goal
Profile our apps (hub, voice), fix the biggest real-time hot spots (p95/p99 first), record before/after numbers. Never reduce quality. Friend repos untouched.

## Doing now
Round 3 PR #298 (draft, CI quick-qc green). Cloud measured (records 2026-12-01 round 3). Waiting for the PC (offline since ~03:09Z): pull main, restart Voice; then on PC: branch helper on 8777 + `python tools/perf_turn.py --voice http://127.0.0.1:8777 --only c` idle and with perf_load --real; then full QC; then ready + auto-merge.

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
| `apps/voice/first_part.py` (new), `apps/voice/providers.py`, `apps/voice/answerer.py`, `apps/voice/speaker.py`, `apps/voice/service.py` | round 3: stream, first sentence early, one voice | done | check_voice_first_sentence 23/23, 14 sabotages caught, voice checks pass (cloud) | PR #298 |
| `apps/voice/app.js`, `apps/voice/index*.html` (built) | conv loop says first sentence then rest | done | check_voice_first_sentence page part | PR #298 |
| `config/voice.json`, `main_python/hub_auth.py`, `apps/voice/help/*.html` | switch, /api/voice/first gated, Help 4 langs | done | check_hub_auth, voice checks | PR #298 |
| `tools/perf_turn.py`, `docs/experiments/*`, changelog, `docs/systems/*` | part C, cloud numbers + chart | done | cloud run 1-2 | PR #298 |
| PC measurement + full QC | - | not run (PC offline) | - | - |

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
