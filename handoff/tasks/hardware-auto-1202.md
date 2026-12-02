# hardware-auto-1202 — New machine: everything picks itself (hardware detect + one registry + installer + status line)

Owner: codex:12021146-b9c4
| main_python/resource_hardware.py | Round 2 or 3 | pending | not run | uncommitted |
| main_python/ai_jobs.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/bench_lock.py | Round 2 or 3 | pending | not run | uncommitted |
| main_python/supervisor.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/stt_ov_bench.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/ollama_serve.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/ollama_backend.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/installer/system.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/installer/steps.py | Round 2 or 3 | pending | not run | uncommitted |
| apps/voice/ov_whisper.py | Round 2 or 3 | pending | not run | uncommitted |
| config/ai_jobs.json | Round 2 or 3 | pending | not run | uncommitted |
| config/install.json | Round 2 or 3 | pending | not run | uncommitted |
| config/gpu_vendors.json | Round 2 or 3 | pending | not run | uncommitted |
| config/stt_openvino.json | Round 2 or 3 | pending | not run | uncommitted |
| main_python/hub_api_resources.py | Round 2 or 3 | pending | not run | uncommitted |
| main_python/web/home/parts/settings.html | Round 2 or 3 | pending | not run | uncommitted |
| main_python/web/home/parts/settings.js | Round 2 or 3 | pending | not run | uncommitted |
| main_python/web/help/parts/hub.html | Round 2 or 3 | pending | not run | uncommitted |
| main_python/hub.html | Round 2 or 3 | pending | not run | uncommitted |
| main_python/help.html | Round 2 or 3 | pending | not run | uncommitted |
| docs/systems.json | Round 2 or 3 | pending | not run | uncommitted |
| qc/checks/check_ai_jobs.py | Round 2 or 3 | pending | not run | uncommitted |
| docs/experiments/experiment-records.md | Round 2 or 3 | pending | not run | uncommitted |

## Facts found
- main_python/resource_hardware.py is the current vendor table consumer; installer and Ollama already use it.
- apps/voice/ov_whisper.py owns model-key validation; tools/stt_ov_bench.py owns acceptance.
- tools/installer/steps.py installs packages before starting the supervisor. The old byVendor logic uses only the primary GPU.

## Result.

On a NEW machine the hub must pick devices for every AI job by itself. Build, wired into the installer flow (install.ps1, hub supervisor from PR #302): (1) ONE shared hardware-detect module (NVIDIA / Intel iGPU / NPU / AMD / CPU only, driver versions, OpenVINO devices; reuse what apps/voice/ov_whisper.py devices(), apps/faces/ov_session.py hardware_key(), tools/ollama_serve.py and config/gpu_vendors.json already do: one source, delete the copies). (2) ONE registry of jobs and candidates in config (e.g. config/ai_jobs.json): jobs = stt (PR #304: tools/stt_ov_bench.py, .local/voice/stt_openvino.json), face (tools/face_ov_bench.py auto, .local/face/face_openvino.json, apps/faces/ov_session.py; opt-in hook MICE_FACE_OV in the friend engine), llm (runtime pick, may be empty until the runtime tasks land); each job lists candidates per hardware, the bench command, the verdict file, and the tolerance. (3) The installer installs ONLY the runtimes that hardware can use (OpenVINO when Intel parts exist, CUDA pieces when NVIDIA, nothing extra on CPU-only). (4) First-run background benchmarks run low priority one at a time through BENCH_LOCK, save verdict + reason per PC, and re-measure when hardware / driver / model changes (the verdict files already store a key). Ollama/CPU stays the fallback until a verdict exists; NOTHING blocks the first start. (5) A plain status line on the hub settings/status page: which device each job uses and why; technical detail (device names, driver, p95 numbers, reason text) behind the technical switch; 4 languages (follow docs/web_style.md, shared/web/mice-ui.js parts, edit parts/ not built files; Help parity Rule 11 in main_python/web/help/parts/). (6) Tests: QC checks that simulate new PCs by hiding devices (CUDA hidden, NPU hidden, iGPU hidden, CPU only) with fakes; prove each by tools/sabotage.py. Do NOT touch the face bench code semantics (Claude owns tools/face_ov_bench.py, tools/face_ov_cams.py, apps/faces/ov_session.py, config/face_openvino.json on branch claude/project-thread-cf5kru: wait for that PR to merge before editing those; read-only until then). Start with the design (short, in the task file), then build.

## Doing now
Round 2: implement the shared inventory, registry, guarded benchmark entry points, supervisor, installer and Settings/Help. Plan A60-1202; shared claims recorded.

## Design
- One Windows inventory supplies adapter and driver identity plus optional runtime device discovery. The installer uses the inventory before optional runtimes exist.
- One registry defines candidates, runtime prerequisites, benchmark commands, verdicts and acceptance tolerances. The supervisor schedules one below-normal job at a time after startup, using the shared BENCH_LOCK.
- Match verdicts to hardware, driver and model before selecting a device. Keep existing CPU/Ollama fallbacks and publish actual choices and reasons through the hub status and Help.
- Verify four simulated inventories and benchmark lock ownership, stale verdicts and first-start fallback. Maximum three rounds. No timed run without the real lock. Stop performance tuning below 2% gain.
## Done
- Round 1 design and contract map pushed in 64cb6d6d. Face branch remains unmerged and read-only. Existing face lock can overwrite old locks, so automatic Face execution must wait for a compatible entry point.
## Next
- Round 3: fake-device checks, sabotage proof, full QC if the driver and BENCH_LOCK are available.
## Last commit
This checkpoint (baseline db42cf45).
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/hardware-auto-1202.md | Design and round 1 checkpoint | doing | not run | this checkpoint |
| main_python/resource_hardware.py | Round 2 or 3 | pending | not run | uncommitted |
| main_python/ai_jobs.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/bench_lock.py | Round 2 or 3 | pending | not run | uncommitted |
| main_python/supervisor.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/stt_ov_bench.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/ollama_serve.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/ollama_backend.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/installer/system.py | Round 2 or 3 | pending | not run | uncommitted |
| tools/installer/steps.py | Round 2 or 3 | pending | not run | uncommitted |
| apps/voice/ov_whisper.py | Round 2 or 3 | pending | not run | uncommitted |
| config/ai_jobs.json | Round 2 or 3 | pending | not run | uncommitted |
| config/install.json | Round 2 or 3 | pending | not run | uncommitted |
| config/gpu_vendors.json | Round 2 or 3 | pending | not run | uncommitted |
| config/stt_openvino.json | Round 2 or 3 | pending | not run | uncommitted |
| main_python/hub_api_resources.py | Round 2 or 3 | pending | not run | uncommitted |
| main_python/web/home/parts/settings.html | Round 2 or 3 | pending | not run | uncommitted |
| main_python/web/home/parts/settings.js | Round 2 or 3 | pending | not run | uncommitted |
| main_python/web/help/parts/hub.html | Round 2 or 3 | pending | not run | uncommitted |
| main_python/hub.html | Round 2 or 3 | pending | not run | uncommitted |
| main_python/help.html | Round 2 or 3 | pending | not run | uncommitted |
| docs/systems.json | Round 2 or 3 | pending | not run | uncommitted |
| qc/checks/check_ai_jobs.py | Round 2 or 3 | pending | not run | uncommitted |
| docs/experiments/experiment-records.md | Round 2 or 3 | pending | not run | uncommitted |

## Facts found
- main_python/resource_hardware.py is the current vendor table consumer; installer and Ollama already use it.
- apps/voice/ov_whisper.py owns model-key validation; tools/stt_ov_bench.py owns acceptance.
- tools/installer/steps.py installs packages before starting the supervisor. The old byVendor logic uses only the primary GPU.

## Result
