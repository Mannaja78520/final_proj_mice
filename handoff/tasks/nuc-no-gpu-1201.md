# Make MICE run well on a no-GPU NUC (MSI Cubi NUC AI 1UMG, Core Ultra 7 155H, 28 W)

Owner: claude:crppy6 (thread "Make MICE run well on a no-GPU NUC")
Updated: 2026-12-02 08:45 +0700
Branch: claude/project-thread-crppy6 (PR #301 merged; Thai hearing on iGPU = new PR)
Last commit: b70197e
Plan: A58-1 done, A58-2 doing (coordinator 2026-12-02: Thai STT on NPU/iGPU with equal accuracy, auto only where measured equal).
A58-1: User 2026-12-02 01:25 Thai: "ลองหาวิธีให้ใช้ได้แบบไม่มีปัญหาให้หน่อยได้ไหมให้ทำให้ได้มากที่สุดเท่าที่ทำได้"; real NUC test tomorrow.

## Doing now
A58-2: PC re-run of the bench with the new pass rule (exactSlack 1, Intel-only GPUs), smoke test with CUDA hidden, full QC; then ready + auto-merge.

## Facts found
- Whisper OpenVINO rounds 1-2: docs/experiments/experiment-records.md "Whisper on OpenVINO, rounds 1-2"; raw PC .local/perf/nuc/stt_ov/SUMMARY.md.
- Export must use biodatlab/whisper-th-medium-combined @ fbe450b2 (HF main replaced 2024-02-20) + no_repeat_ngram_size 4.
- NPU refuses beam 5; iGPU fp16 beam 5 = 0.754 vs bar 0.738, 2.99 vs 7.9 s/clip.
- PC bench 2026-12-02 (7 clips): bar 0.978/4 exact/7.10 s; iGPU b5 0.984/3/2.92 s; strict rule chose nothing -> exactSlack 1. GPU.1 = NVIDIA via OpenVINO, fails: deviceNameMust intel.
- PC Voice Python = C:\Program Files\Python312 (openvino 2026.5 installed there); export IR junction .local\stt_ov -> D:\stt_ov; branch worktree D:\wt_crppy6.
- Voice default beam is 1 (config/voice.json stt has no beam): the bench's bar is the real path via listener._transcribe.
- Installer skips torch/transformers in the Voice venv: export runs in its own throw-away venv.
- PC E: drive was 100% full on 2026-12-02; scratch D:\stt_ov_scratch (~2.5 GB), venv .local/perf/nuc/stt_ov/venv (1.5 GB).

## Next
1. PC: bench --force (CUDA present: reference ct2 CUDA fp16), verify verdict picks GPU.0 beam 5 and log line.
2. Full QC on PC; mark ready + label auto-merge.
3. Real MSI Cubi: the Voice starts the bench by itself on first Thai load (needs internet + 8 GB free).

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| apps/voice/ov_whisper.py | new: OpenVINO Whisper adapter, verdict lookup, background measure start | done | check_stt_openvino, sabotage 10/10 | uncommitted |
| tools/stt_ov_bench.py | new: export + reference + bar + candidates + verdict | done (not run on a real PC yet) | check_stt_openvino (decide, bar = listener path) | uncommitted |
| config/stt_openvino.json, requirements-openvino-export.txt | data: model revision, generation, candidates, clips; export pins | done | check_stt_openvino | uncommitted |
| apps/voice/resources.py, apps/voice/listener.py | OV stand-in for the CPU path; no batch wrapper; openvino error -> CPU reload | done | check_stt_openvino, check_voice_fast | uncommitted |
| config/install.json, config/gpu_vendors.json | Intel vendor gets openvino runtime; comment | done | check_stt_openvino | uncommitted |
| qc/checks/check_stt_openvino.py | new check | done | 40 asserts green | uncommitted |
| docs/systems.json, docs/systems/*, changelog entry, experiment-records, PLAN | registry, trap, records | done | check_systems, check_changelog | uncommitted |
| apps/voice/think_speed.py | new: per-PC speed book + wait rule | done | check_voice_think_wait, sabotage 2/2 | WIP |
| apps/voice/answerer.py, service.py | think wait per PC; record speeds | done | check_voice_think_wait | WIP |
| config/voice.json | thinkWait block | done | check_voice_think_wait | WIP |
| tools/ollama_backend.py, tools/ollama_serve.py | iGPU vs CPU measured, logged, --bench | done (bench not run on real Ollama) | check_ollama_igpu_choice, sabotage 3/3 | WIP |
| config/gpu_vendors.json, main_python/resource_hardware.py | integrated lists, integratedEnv/cpuEnv | done | check_ollama_igpu_choice | WIP |
| qc/checks/check_voice_think_wait.py, check_ollama_igpu_choice.py | new checks | done | run green | WIP |
| docs/systems.json, docs/systems/app-voice.md, changelog entries | registry, traps, changelog | done | check_systems, check_changelog | WIP |
| main_python/partner_launch.py, config/partners.json | partner `priority` (Reconize belowNormal) | done | check_no_gpu_priorities, sabotage | WIP2 |
| apps/voice/local_llm.py | no HF backup preload on CPU-only when not first | done | check_no_gpu_priorities, sabotage | WIP2 |
