# hardware-auto-1202 — New machine: everything picks itself (hardware detect + one registry + installer + status line)

Owner: codex:12021146-b9c4
Branch: claude/hardware-auto-1202

## Result.

On a NEW machine the hub must pick devices for every AI job by itself. Build, wired into the installer flow (install.ps1, hub supervisor from PR #302): (1) ONE shared hardware-detect module (NVIDIA / Intel iGPU / NPU / AMD / CPU only, driver versions, OpenVINO devices; reuse what apps/voice/ov_whisper.py devices(), apps/faces/ov_session.py hardware_key(), tools/ollama_serve.py and config/gpu_vendors.json already do: one source, delete the copies). (2) ONE registry of jobs and candidates in config (e.g. config/ai_jobs.json): jobs = stt (PR #304: tools/stt_ov_bench.py, .local/voice/stt_openvino.json), face (tools/face_ov_bench.py auto, .local/face/face_openvino.json, apps/faces/ov_session.py; opt-in hook MICE_FACE_OV in the friend engine), llm (runtime pick, may be empty until the runtime tasks land); each job lists candidates per hardware, the bench command, the verdict file, and the tolerance. (3) The installer installs ONLY the runtimes that hardware can use (OpenVINO when Intel parts exist, CUDA pieces when NVIDIA, nothing extra on CPU-only). (4) First-run background benchmarks run low priority one at a time through BENCH_LOCK, save verdict + reason per PC, and re-measure when hardware / driver / model changes (the verdict files already store a key). Ollama/CPU stays the fallback until a verdict exists; NOTHING blocks the first start. (5) A plain status line on the hub settings/status page: which device each job uses and why; technical detail (device names, driver, p95 numbers, reason text) behind the technical switch; 4 languages (follow docs/web_style.md, shared/web/mice-ui.js parts, edit parts/ not built files; Help parity Rule 11 in main_python/web/help/parts/). (6) Tests: QC checks that simulate new PCs by hiding devices (CUDA hidden, NPU hidden, iGPU hidden, CPU only) with fakes; prove each by tools/sabotage.py. Do NOT touch the face bench code semantics (Claude owns tools/face_ov_bench.py, tools/face_ov_cams.py, apps/faces/ov_session.py, config/face_openvino.json on branch claude/project-thread-cf5kru: wait for that PR to merge before editing those; read-only until then). Start with the design (short, in the task file), then build.

## CONTRACT with the installer thread (user 2026-12-02, replaces anything above that conflicts)
The installer is split into selectable machine-type profiles (NVIDIA PC / Intel no-GPU NUC / AMD / CPU only), each installable alone and easy to add later. Another thread ("One-command install of hub and apps") owns install.ps1 and config/install_profiles.json: do NOT create or edit either. You deliver:
(a) config/hardware_profiles.json: entries keyed by profile id `nvidia` / `amd` / `intel-nuc` (Intel iGPU/NPU, no separate GPU) / `cpu`; each entry has: `id`, `match` {vendor, tier}, `runtimes` (list of names), `pipExtras` (list of pip packages), `drivers` (list of plain-text notes each with a url), `approxGB`, and `name` / `description` objects with at least `th` and `en` (add `zh`, `ja` too). Today's fact: nvidia adds nvidia-cublas-cu12 + nvidia-cudnn-cu12 (the installer keeps its own fallback and merges your file over it). Extra per-job candidate lists (stt, face det, face embed, llm) go in the same entries under a separate key `jobs`; the installer ignores it. Keep these field names exactly.
(b) the shared detect module: START FROM main_python/resource_hardware (extend it, do not make a second one; the installer imports it); it also suggests the matching profile id.
(c) the first-run per-task auto-pick inside the apps (registry, low-priority benchmarks through BENCH_LOCK, verdict + reason per PC, re-measure on hardware/driver/model change, Ollama/CPU fallback until a verdict exists, never blocks first start), plus the status line (4 languages) and hidden-device tests.
Write the profile list (ids, names, runtimes, pipExtras) into THIS file under ## Profiles so the installer thread can read it, and push it EARLY (before building the rest).

NOTE: an earlier run of this task (commits 3059dd03, cbd6653b) already touched config/install.json, tools/installer/steps.py, tools/installer/system.py, main_python/supervisor.py. The installer thread owns the installer files: revert your edits to config/install.json and tools/installer/* (keep supervisor.py only if needed for the first-run bench start); the installer will import your detect module.

## Profiles
| id | English name | runtimes | pipExtras |
|---|---|---|---|
| nvidia | NVIDIA PC | cuda | nvidia-cublas-cu12, nvidia-cudnn-cu12 |
| amd | AMD PC | none (Ollama supplies its GPU runtime) | none |
| intel-nuc | Intel NUC | openvino | openvino==2026.5.0, openvino-genai==2026.5.0.0, openvino-tokenizers==2026.5.0.0 |
| cpu | CPU only | none | none |

## Doing now
Round 3 (final): publish the installer contract before editing implementation. Reconcile the profile registry and remove installer-owned edits, then prove hidden-device selection using fixed fakes. No timed work while another session owns the real BENCH_LOCK.

## Design
- One Windows inventory supplies adapter and driver identity plus optional runtime device discovery. The installer uses the inventory before optional runtimes exist.
- One registry defines candidates, runtime prerequisites, benchmark commands, verdicts and acceptance tolerances. The supervisor schedules one below-normal job at a time after startup, using the shared BENCH_LOCK.
- Match verdicts to hardware, driver and model before selecting a device. Keep existing CPU/Ollama fallbacks and publish actual choices and reasons through the hub status and Help.
- Verify four simulated inventories and benchmark lock ownership, stale verdicts and first-start fallback. Maximum three rounds. No timed run without the real lock. Stop performance tuning below 2% gain.

## Done
- Round 1 design pushed in 64cb6d6d.
- Round 2 implementation checkpoint cbd6653b. Syntax and whitespace passed. New installer contract supersedes earlier installer edits.

## Next
- Implement the profiles and matching, then run isolated checks and four sabotage cases. Face integration depends on the separate branch and its lock contract.

## Blocked
- Real BENCH_LOCK observed owned by codex:12021145-f8a5 for llm-runtimes-intel-1202. Leave it intact.

## Facts found
- main_python/resource_hardware.py supplies adapter identity to the installer and Ollama.
- apps/voice/ov_whisper.py validates model keys. tools/stt_ov_bench.py owns acceptance.

## Last commit
This checkpoint. Branch baseline 02fffbf5.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/voice/ov_whisper.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| config/ai_jobs.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| config/install.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| config/stt_openvino.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| docs/CHANGELOG.md | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| docs/PLAN.html | Branch implementation or bookkeeping | committed | not run in Round 3 | 4d93ae1a |
| docs/changelog/entries/2026-12-02-hardware-auto-1202.md | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| docs/plan_state.js | Branch implementation or bookkeeping | committed | not run in Round 3 | 4d93ae1a |
| docs/systems.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| docs/systems/agents.md | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| docs/systems/hub-always-on.md | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| docs/systems/hub-resources.md | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| handoff/tasks/hardware-auto-1202.md | Installer contract handoff | committed | not run in Round 3 | this checkpoint |
| main_python/ai_jobs.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/hub_api_resources.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/resource_hardware.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/supervisor.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/web/help.html | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/web/help/parts/hub.html | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/web/home/parts/settings.html | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/web/home/parts/settings.js | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| main_python/web/hub.html | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| qc/checks/check_ai_jobs.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| qc/checks/check_stt_openvino.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| shared/web/lang/ja.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| shared/web/lang/th.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| shared/web/lang/zh.json | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| tools/bench_lock.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| tools/codex_dispatch.py | Branch implementation or bookkeeping | committed | not run in Round 3 | 4d93ae1a |
| tools/installer/steps.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| tools/installer/system.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| tools/ollama_backend.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| tools/ollama_serve.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| tools/stt_ov_bench.py | Branch implementation or bookkeeping | committed | not run in Round 3 | cbd6653b |
| config/hardware_profiles.json | Branch implementation or bookkeeping | pending | not run in Round 3 | uncommitted |
