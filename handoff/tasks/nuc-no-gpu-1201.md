# Make MICE run well on a no-GPU NUC (MSI Cubi NUC AI 1UMG, Core Ultra 7 155H, 28 W)

Owner: claude:crppy6 (thread "Make MICE run well on a no-GPU NUC")
Updated: 2026-12-02 06:20 +0700
Branch: claude/project-thread-crppy6 (PR #301)
Last commit: 4f9332a
Plan: A58-1. User 2026-12-02 01:25 Thai: "ลองหาวิธีให้ใช้ได้แบบไม่มีปัญหาให้หน่อยได้ไหมให้ทำให้ได้มากที่สุดเท่าที่ทำได้"; real NUC test tomorrow.

## Doing now
Fixing the 3 branch QC failures from the PC full run (plan heading, task fields, self._lock name), then auto-merge.

## Facts found
- NUC emulation numbers: docs/experiments/experiment-records.md "2026-12-01 Intel NUC"; raw PC .local/perf/nuc/.
- Ollama 0.34.2: ignores CUDA_VISIBLE_DEVICES; iGPU needs OLLAMA_IGPU_ENABLE=1 (else "dropping integrated GPU").
- apps/voice/answerer.py had fixed timeout=20 (3 places) -> now think_speed.wait_for.

## Next
1. Re-measure NUC_H on the PC with branch code (before numbers in experiment-records); 1 h soak for RAM/latency drift.
2. Try Whisper on OpenVINO iGPU/NPU (not done).
3. Full QC on PC; auto-merge.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| apps/voice/think_speed.py | new: per-PC speed book + wait rule | done | check_voice_think_wait, sabotage 2/2 | WIP |
| apps/voice/answerer.py, service.py | think wait per PC; record speeds | done | check_voice_think_wait | WIP |
| config/voice.json | thinkWait block | done | check_voice_think_wait | WIP |
| tools/ollama_backend.py, tools/ollama_serve.py | iGPU vs CPU measured, logged, --bench | done (bench not run on real Ollama) | check_ollama_igpu_choice, sabotage 3/3 | WIP |
| config/gpu_vendors.json, main_python/resource_hardware.py | integrated lists, integratedEnv/cpuEnv | done | check_ollama_igpu_choice | WIP |
| qc/checks/check_voice_think_wait.py, check_ollama_igpu_choice.py | new checks | done | run green | WIP |
| docs/systems.json, docs/systems/app-voice.md, changelog entries | registry, traps, changelog | done | check_systems, check_changelog | WIP |
| main_python/partner_launch.py, config/partners.json | partner `priority` (Reconize belowNormal) | done | check_no_gpu_priorities, sabotage | WIP2 |
| apps/voice/local_llm.py | no HF backup preload on CPU-only when not first | done | check_no_gpu_priorities, sabotage | WIP2 |
