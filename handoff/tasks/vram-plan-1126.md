# VRAM planner measurement (spill / swap / hybrid) on the real PC

Owner: claude
Status: done
Updated: 2026-12-24 07:10 +0700
Branch: claude/project-thread-q4yvte
Last commit: 6ceaa289
Plan: user ask 2026-11-25 "if the card has 2, 4, 6, 8, 10 or 12 GB do it dynamically, nothing slower than needed; is spilling to the CPU or queueing everything through the GPU better? measure and write a report"

## Goal
Measured proof of how the dynamic GPU-memory planner (tools/vramplan.py) behaves per card size, and which strategy is best for live latency (p95/p99): spill (shipped), swap, hybrid.

## Doing now
Nothing left to measure. Checked on 2026-12-24: the four open points below were already closed on 2026-11-26 by PR #280 and PR #282, and this file was not updated then.

1. The full 2 to 12 GB run was done twice (before and after the placement fix): `docs/perf_vram_2026-11-26.md` sections 1 to 3, raw numbers in `docs/experiments/experiment-records.md`.
2. The report has no REDUCED banner any more.
3. Swap at 2 GB: no model fits beside the face app (room -153 MiB, the smallest model needs 576 MiB), so there is nothing to swap. Same as spill, not a fault.
4. `config/vram_bench.json` holds measured GPU times; the simulator was rerun with them (section 5).

Also fixed on 2026-12-24: `python tools/vram_measure.py --help` (or a typing mistake) started a session, which takes the QC lock and stops the real Voice. Now it prints its help.

## File status
Baseline: origin/main at branch start

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/vramplan.py` | MICE_VRAM_STRATEGY (spill/swap/hybrid), MICE_VRAM_VOICE_BUDGET_MIB | done | check_vram_plan (budget case) | 97ab810 |
| `apps/voice/{local_llm,service,translator}.py` | CPU copy of the local model for hybrid, planner view in /health | done | check_voice_stt, check_voice_gpu_and_ask_speed | 833d7ba |
| `tools/vram_measure.py` | calibrate, caps, strategies, all, reduced (QC lock, real Voice restart in finally) | done | `all` run twice on 2026-11-26 | 97ab810 |
| `tools/chart_vram.py` | p95/p99 per strategy chart and table | done | used for the reduced report | 97ab810 |
| `docs/perf_vram_2026-11-26.md` | REDUCED report | done | numbers from .local/perf/vram_2026-11-26 | 97ab810 |
| `shared/web/lang/help/{en,zh,ja}.json`, `config/layout.json`, `docs/LAYOUT.md` | help translation of the VRAM paragraph, layout line | done | final full QC (running) | 6ceaa28 |

## Open
- Full QC on 97ab810: 10768 passed, 6 failed (firmware mice_gacha compile = env, layout, 3 x Thai on help = fixed in 6ceaa28, check_dev_tools sabotage self-test timed out in the cold vram_260 tree: `run_qc.py --only check_panel` alone took 198 s there). The final run is in the warm tree.
- docs/systems/qc.md lists git-ignored QC artifacts present on disk (qc/last_timing.json), so check_systems fails right after a QC run; delete the file before running it.
