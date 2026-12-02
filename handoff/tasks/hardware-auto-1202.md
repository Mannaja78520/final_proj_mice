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

| apps/voice/ov_whisper.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/ai_jobs.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/install.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/stt_openvino.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/CHANGELOG.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/changelog/entries/2026-12-02-hardware-auto-1202.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/agents.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/hub-always-on.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/hub-resources.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/ai_jobs.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/hub_api_resources.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/resource_hardware.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/supervisor.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/help.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/help/parts/hub.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/home/parts/settings.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/home/parts/settings.js | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/hub.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| qc/checks/check_ai_jobs.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| qc/checks/check_stt_openvino.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/ja.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/th.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/zh.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/bench_lock.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/installer/steps.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/installer/system.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/ollama_backend.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/ollama_serve.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/stt_ov_bench.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| handoff/tasks/hardware-auto-1202.md | Round 2 and 3 checkpoint | edited | ledger reconciled | this checkpoint |

## Facts found
- main_python/resource_hardware.py is the current vendor table consumer; installer and Ollama already use it.
- apps/voice/ov_whisper.py owns model-key validation; tools/stt_ov_bench.py owns acceptance.
- tools/installer/steps.py installs packages before starting the supervisor. The old byVendor logic uses only the primary GPU.

## Result.

On a NEW machine the hub must pick devices for every AI job by itself. Build, wired into the installer flow (install.ps1, hub supervisor from PR #302): (1) ONE shared hardware-detect module (NVIDIA / Intel iGPU / NPU / AMD / CPU only, driver versions, OpenVINO devices; reuse what apps/voice/ov_whisper.py devices(), apps/faces/ov_session.py hardware_key(), tools/ollama_serve.py and config/gpu_vendors.json already do: one source, delete the copies). (2) ONE registry of jobs and candidates in config (e.g. config/ai_jobs.json): jobs = stt (PR #304: tools/stt_ov_bench.py, .local/voice/stt_openvino.json), face (tools/face_ov_bench.py auto, .local/face/face_openvino.json, apps/faces/ov_session.py; opt-in hook MICE_FACE_OV in the friend engine), llm (runtime pick, may be empty until the runtime tasks land); each job lists candidates per hardware, the bench command, the verdict file, and the tolerance. (3) The installer installs ONLY the runtimes that hardware can use (OpenVINO when Intel parts exist, CUDA pieces when NVIDIA, nothing extra on CPU-only). (4) First-run background benchmarks run low priority one at a time through BENCH_LOCK, save verdict + reason per PC, and re-measure when hardware / driver / model changes (the verdict files already store a key). Ollama/CPU stays the fallback until a verdict exists; NOTHING blocks the first start. (5) A plain status line on the hub settings/status page: which device each job uses and why; technical detail (device names, driver, p95 numbers, reason text) behind the technical switch; 4 languages (follow docs/web_style.md, shared/web/mice-ui.js parts, edit parts/ not built files; Help parity Rule 11 in main_python/web/help/parts/). (6) Tests: QC checks that simulate new PCs by hiding devices (CUDA hidden, NPU hidden, iGPU hidden, CPU only) with fakes; prove each by tools/sabotage.py. Do NOT touch the face bench code semantics (Claude owns tools/face_ov_bench.py, tools/face_ov_cams.py, apps/faces/ov_session.py, config/face_openvino.json on branch claude/project-thread-cf5kru: wait for that PR to merge before editing those; read-only until then). Start with the design (short, in the task file), then build.


## CONTRACT with the installer thread (user 2026-12-02, replaces anything above that conflicts)
The installer is split into selectable machine-type profiles (NVIDIA PC / Intel no-GPU NUC / AMD / CPU only), each installable alone and easy to add later. Another thread ("One-command install of hub and apps") owns install.ps1 and config/install_profiles.json: do NOT create or edit either. You deliver:
(a) config/hardware_profiles.json: entries keyed by profile id `nvidia` / `amd` / `intel-nuc` (Intel iGPU/NPU, no separate GPU) / `cpu`; each entry has: `id`, `match` {vendor, tier}, `runtimes` (list of names), `pipExtras` (list of pip packages), `drivers` (list of plain-text notes each with a url), `approxGB`, and `name` / `description` objects with at least `th` and `en` (add `zh`, `ja` too). Today's fact: nvidia adds nvidia-cublas-cu12 + nvidia-cudnn-cu12 (the installer keeps its own fallback and merges your file over it). Extra per-job candidate lists (stt, face det, face embed, llm) go in the same entries under a separate key `jobs`; the installer ignores it. Keep these field names exactly.
(b) the shared detect module: START FROM main_python/resource_hardware (extend it, do not make a second one; the installer imports it); it also suggests the matching profile id.
(c) the first-run per-task auto-pick inside the apps (registry, low-priority benchmarks through BENCH_LOCK, verdict + reason per PC, re-measure on hardware/driver/model change, Ollama/CPU fallback until a verdict exists, never blocks first start), plus the status line (4 languages) and hidden-device tests.
Write the profile list (ids, names, runtimes, pipExtras) into THIS file under ## Profiles so the installer thread can read it, and push it EARLY (before building the rest).

NOTE: an earlier run of this task (commits 3059dd03, cbd6653b) already touched config/install.json, tools/installer/steps.py, tools/installer/system.py, main_python/supervisor.py. The installer thread owns the installer files: revert your edits to config/install.json and tools/installer/* (keep supervisor.py only if needed for the first-run bench start); the installer will import your detect module.

## Doing now
Round 3: verify fake inventories, lock ownership and runtime wiring. Prove the four device cases with sabotage. Run full QC only under the real BENCH_LOCK with the QC driver claim.

## Design
- One Windows inventory supplies adapter and driver identity plus optional runtime device discovery. The installer uses the inventory before optional runtimes exist.
- One registry defines candidates, runtime prerequisites, benchmark commands, verdicts and acceptance tolerances. The supervisor schedules one below-normal job at a time after startup, using the shared BENCH_LOCK.
- Match verdicts to hardware, driver and model before selecting a device. Keep existing CPU/Ollama fallbacks and publish actual choices and reasons through the hub status and Help.
- Verify four simulated inventories and benchmark lock ownership, stale verdicts and first-start fallback. Maximum three rounds. No timed run without the real lock. Stop performance tuning below 2% gain.
## Done
- Round 1 design and contract map pushed in 64cb6d6d. Face branch remains unmerged and read-only. Existing face lock can overwrite old locks, so automatic Face execution must wait for a compatible entry point.
- Round 2 implemented shared inventory and runtime packages; wired STT and Ollama into the installer-started supervisor. Added lock, four-language Settings, Help, and fake-device QC. Syntax and diff whitespace pass.

## Next
- Collect verification results. Keep Face dependency pending until its branch merges and the benchmark can honor the shared lock.
## Last commit
This checkpoint (baseline db42cf45).
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/voice/ov_whisper.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/ai_jobs.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/install.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/stt_openvino.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/CHANGELOG.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/changelog/entries/2026-12-02-hardware-auto-1202.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/agents.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/hub-always-on.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/hub-resources.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/ai_jobs.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/hub_api_resources.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/resource_hardware.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/supervisor.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/help.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/help/parts/hub.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/home/parts/settings.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/home/parts/settings.js | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/hub.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| qc/checks/check_ai_jobs.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| qc/checks/check_stt_openvino.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/ja.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/th.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/zh.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/bench_lock.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/installer/steps.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/installer/system.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/ollama_backend.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/ollama_serve.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/stt_ov_bench.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| handoff/tasks/hardware-auto-1202.md | Round 2 and 3 checkpoint | edited | ledger reconciled | this checkpoint |

## Facts found
- main_python/resource_hardware.py is the current vendor table consumer; installer and Ollama already use it.
- apps/voice/ov_whisper.py owns model-key validation; tools/stt_ov_bench.py owns acceptance.
- tools/installer/steps.py installs packages before starting the supervisor. The old byVendor logic uses only the primary GPU.

## Result.

On a NEW machine the hub must pick devices for every AI job by itself. Build, wired into the installer flow (install.ps1, hub supervisor from PR #302): (1) ONE shared hardware-detect module (NVIDIA / Intel iGPU / NPU / AMD / CPU only, driver versions, OpenVINO devices; reuse what apps/voice/ov_whisper.py devices(), apps/faces/ov_session.py hardware_key(), tools/ollama_serve.py and config/gpu_vendors.json already do: one source, delete the copies). (2) ONE registry of jobs and candidates in config (e.g. config/ai_jobs.json): jobs = stt (PR #304: tools/stt_ov_bench.py, .local/voice/stt_openvino.json), face (tools/face_ov_bench.py auto, .local/face/face_openvino.json, apps/faces/ov_session.py; opt-in hook MICE_FACE_OV in the friend engine), llm (runtime pick, may be empty until the runtime tasks land); each job lists candidates per hardware, the bench command, the verdict file, and the tolerance. (3) The installer installs ONLY the runtimes that hardware can use (OpenVINO when Intel parts exist, CUDA pieces when NVIDIA, nothing extra on CPU-only). (4) First-run background benchmarks run low priority one at a time through BENCH_LOCK, save verdict + reason per PC, and re-measure when hardware / driver / model changes (the verdict files already store a key). Ollama/CPU stays the fallback until a verdict exists; NOTHING blocks the first start. (5) A plain status line on the hub settings/status page: which device each job uses and why; technical detail (device names, driver, p95 numbers, reason text) behind the technical switch; 4 languages (follow docs/web_style.md, shared/web/mice-ui.js parts, edit parts/ not built files; Help parity Rule 11 in main_python/web/help/parts/). (6) Tests: QC checks that simulate new PCs by hiding devices (CUDA hidden, NPU hidden, iGPU hidden, CPU only) with fakes; prove each by tools/sabotage.py. Do NOT touch the face bench code semantics (Claude owns tools/face_ov_bench.py, tools/face_ov_cams.py, apps/faces/ov_session.py, config/face_openvino.json on branch claude/project-thread-cf5kru: wait for that PR to merge before editing those; read-only until then). Start with the design (short, in the task file), then build.

## Doing now
Round 3: verify fake inventories, lock ownership and runtime wiring. Prove the four device cases with sabotage. Run full QC only under the real BENCH_LOCK with the QC driver claim.

## Design
- One Windows inventory supplies adapter and driver identity plus optional runtime device discovery. The installer uses the inventory before optional runtimes exist.
- One registry defines candidates, runtime prerequisites, benchmark commands, verdicts and acceptance tolerances. The supervisor schedules one below-normal job at a time after startup, using the shared BENCH_LOCK.
- Match verdicts to hardware, driver and model before selecting a device. Keep existing CPU/Ollama fallbacks and publish actual choices and reasons through the hub status and Help.
- Verify four simulated inventories and benchmark lock ownership, stale verdicts and first-start fallback. Maximum three rounds. No timed run without the real lock. Stop performance tuning below 2% gain.
## Done
- Round 1 design and contract map pushed in 64cb6d6d. Face branch remains unmerged and read-only. Existing face lock can overwrite old locks, so automatic Face execution must wait for a compatible entry point.
- Round 2 implemented shared inventory and runtime packages; wired STT and Ollama into the installer-started supervisor. Added lock, four-language Settings, Help, and fake-device QC. Syntax and diff whitespace pass.

## Next
- Collect verification results. Keep Face dependency pending until its branch merges and the benchmark can honor the shared lock.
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

| apps/voice/ov_whisper.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/ai_jobs.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/install.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| config/stt_openvino.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/CHANGELOG.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/changelog/entries/2026-12-02-hardware-auto-1202.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/agents.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/hub-always-on.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| docs/systems/hub-resources.md | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/ai_jobs.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/hub_api_resources.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/resource_hardware.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/supervisor.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/help.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/help/parts/hub.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/home/parts/settings.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/home/parts/settings.js | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| main_python/web/hub.html | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| qc/checks/check_ai_jobs.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| qc/checks/check_stt_openvino.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/ja.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/th.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| shared/web/lang/zh.json | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/bench_lock.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/installer/steps.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/installer/system.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/ollama_backend.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/ollama_serve.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| tools/stt_ov_bench.py | Round 2 implementation or generated output | edited | verification pending | this checkpoint |
| handoff/tasks/hardware-auto-1202.md | Round 2 and 3 checkpoint | edited | ledger reconciled | this checkpoint |

## Facts found
- main_python/resource_hardware.py is the current vendor table consumer; installer and Ollama already use it.
- apps/voice/ov_whisper.py owns model-key validation; tools/stt_ov_bench.py owns acceptance.
- tools/installer/steps.py installs packages before starting the supervisor. The old byVendor logic uses only the primary GPU.

## Result
