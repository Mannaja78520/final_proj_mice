# hardware-auto-1202 — New machine: everything picks itself (hardware detect + one registry + installer + status line)

Owner: gemini
Status: doing
Lease-until: 2026-12-02 21:53 +0700
Conversation: 606c8c53-727a-4587-9610-a39821fa38e0
Branch: claude/hardware-auto-1202
Updated: 2026-12-02 21:08 +0700
Last commit: 47f426d9
Plan: A60-1202 (system)

## Goal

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
Ready for draft PR and Claude full-QC handoff. All targeted checks and sabotage proofs green (tested against fakes).

## Design
- One Windows inventory supplies adapter and driver identity plus optional runtime device discovery. The installer uses the inventory before optional runtimes exist.
- One registry defines candidates, runtime prerequisites, benchmark commands, verdicts and acceptance tolerances. The supervisor schedules one below-normal job at a time after startup, using the shared BENCH_LOCK.
- Match verdicts to hardware, driver and model before selecting a device. Keep existing CPU/Ollama fallbacks and publish actual choices and reasons through the hub status and Help.
- Verify four simulated inventories and benchmark lock ownership, stale verdicts and first-start fallback. Maximum three rounds. No timed run without the real lock. Stop performance tuning below 2% gain.

## Done
- Round 1 design pushed in 64cb6d6d.
- Round 2 implementation checkpoint cbd6653b. Syntax and whitespace passed. Round 3 published profile list in 3e63db81, added profile registry and shared matching, restored installer-owned paths, and corrected status translations.

- Final isolated checks: 330 assertions passed (AI jobs 63, Ollama choice 15, Ollama inventory 6, STT 47, handoff 181, subsystem map 13, changelog 5). tools/sabotage.py caught all 4 mutations in an isolated copy and restored green. Node VM checked Settings rendering, detail isolation, generated source and 45 translation entries. Read-only review of 182dcae9 confirmed schema, packaged configuration and installer path parity; it found the known Face dependency.
- Installer-owned install.ps1, config/install_profiles.json, config/install.json and tools/installer/* have zero diff from baseline. Intel Arc Graphics is recognized as integrated. Ollama uses one inventory result per server start.

- Resume merged origin/main `cc7072cd` in `c41594b9`, rebuilt the generated files, and kept the branch STT profile assertion and dispatcher. System map, changelog, web build, whitespace, 13 Python AST parses and 8 JSONC parses passed. Installer-owned paths still have zero diff. See [experiment records](../../docs/experiments/experiment-records.md).
- Gemini takeover (2026-12-02 19:54 +0700): claimed lease from Codex (Codex hit usage limit), merged `origin/main` (`8019e243`) in `3194f675`, resolved `experiment-records.md` keeping both records, rebuilt systems/changelog/web, and passed scoped QC 88/0 (`check_ai_jobs`, `check_changelog`, `check_systems`, `check_read_rules`). Ready for full QC once the shared QC lock frees up.
- Gemini takeover (2026-12-02 21:17 +0700): aligned `config/hardware_profiles.json` `match.tier` and `main_python/resource_hardware.py` (`hardware_tier` + `suggest_profile`) to installer tier names (`gpu`, `gpu-other`, `igpu`, `cpu`) keeping dict-by-id shape and field names; wired the merged `face` job into `config/ai_jobs.json` and `main_python/ai_jobs.py` (with valid/stale `hardware_key` verdict checks, `GPU.0+NPU` device parsing in `settings.js`, and shared atomic `timing_lock` in `tools/face_ov_bench.py`); rebuilt `docs/systems/` and `main_python/web/hub.html`; passed targeted QC (294/0 across 6 checks + 113/0 on `check_systems` + `check_ai_jobs` after rebuild, `--no-lock --no-build` while PID 49592 held shared QC lock) and `tools/sabotage.py` 4/4 on `check_ai_jobs` (tested against fakes).

## Next
- Claude runs full QC once (when shared QC lock frees up), marks draft PR ready, and adds `auto-merge`.

## Blocked
- Shared QC lock was held by PID 49592 in `batch-qc-1202` during this takeover. Full QC, browser QC, real hardware timing, and promotion remain pending.

## Facts found
- main_python/resource_hardware.py supplies adapter identity to the installer and Ollama.
- apps/voice/ov_whisper.py validates model keys. tools/stt_ov_bench.py owns acceptance.

## File status
Baseline: origin/main `cc7072cd`. Derived from branch diff, working diff and untracked files.
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `apps/voice/ov_whisper.py` | AI device selection | verified in isolation | 330 isolated assertions; full gate pending | 182dcae9 |
| `config/ai_jobs.json` | AI device selection (face job wired) | verified in isolation | check_ai_jobs 100/0; sabotage 4/4; full gate pending | this checkpoint |
| `config/gpu_vendors.json` | Shared lock, inventory or device fixtures | verified in isolation | check_ai_jobs; sabotage 4/4 | 3194f675 |
| `config/hardware_profiles.json` | Installer profiles (`gpu`/`gpu-other`/`igpu`/`cpu`) and job candidates | verified in isolation | check_ai_jobs + check_installer; sabotage 4/4 | this checkpoint |
| `config/stt_openvino.json` | AI device selection | verified in isolation | 330 isolated assertions; full gate pending | 182dcae9 |
| `docs/CHANGELOG.md` | Regenerated after merge | verified | changelog check passed | this checkpoint |
| `docs/changelog/entries/2026-12-02-hardware-auto-1202.md` | Change log source or generated page | verified in isolation | check_changelog 5/0 | 182dcae9 |
| `docs/experiments/experiment-records.md` | Round 3 and post-merge counts | recorded | Historical and current results linked | this checkpoint |
| `docs/systems.json` | System ownership or generated headers | verified in isolation | check_systems 13/0 | 182dcae9 |
| `docs/systems/agents.md` | Regenerated after merge | verified | systems verify passed | this checkpoint |
| `docs/systems/app-faces.md` | Regenerated after face_ov_bench lock update | verified | check_systems passed | this checkpoint |
| `docs/systems/app-voice.md` | System ownership or generated headers | verified in isolation | check_systems 13/0 | 182dcae9 |
| `docs/systems/build.md` | Regenerated check index | verified | systems verify passed | this checkpoint |
| `docs/systems/hub-always-on.md` | System ownership or generated headers | verified in isolation | check_systems 13/0 | cbd6653b |
| `docs/systems/hub-resources.md` | Regenerated after merge | verified | systems verify passed | this checkpoint |
| `docs/systems/hub-show.md` | System ownership or generated headers | verified in isolation | check_systems 13/0 | 182dcae9 |
| `docs/systems/installer.md` | System ownership or generated headers | verified in isolation | check_systems 13/0 | 182dcae9 |
| `docs/systems/motion-smooth.md` | Regenerated after merge | verified | systems verify passed | this checkpoint |
| `docs/systems/qc.md` | Regenerated after merge | verified | systems verify passed | this checkpoint |
| `handoff/tasks/hardware-auto-1202.md` | Round 3 and post-merge handoff | recorded | Prior isolated check_handoff_first 181/0 | this checkpoint |
| `main_python/ai_jobs.py` | AI device selection (face job wired) | verified in isolation | check_ai_jobs + sabotage 4/4; full gate pending | this checkpoint |
| `main_python/hub_api_resources.py` | Startup queue or Settings API | pending integration QC | source review; full gate pending | cbd6653b |
| `main_python/resource_hardware.py` | Shared inventory + installer tier matching (`hardware_tier`) | verified in isolation | check_ai_jobs + check_installer; sabotage 4/4 | this checkpoint |
| `main_python/supervisor.py` | Startup queue or Settings API | pending integration QC | source review; full gate pending | cbd6653b |
| `main_python/web/help.html` | Settings status, language pack or Help | verified in isolation | Node VM and generated-source check; real browser pending | cbd6653b |
| `main_python/web/help/parts/hub.html` | Settings status, language pack or Help | verified in isolation | Node VM and generated-source check; real browser pending | cbd6653b |
| `main_python/web/home/parts/settings.html` | Settings status, language pack or Help | verified in isolation | Node VM and generated-source check; real browser pending | cbd6653b |
| `main_python/web/home/parts/settings.js` | Settings status (`+` device split) | verified in isolation | web build ready; real browser pending | this checkpoint |
| `main_python/web/hub.html` | Rebuilt from settings.js | verified in isolation | web build ready; real browser pending | this checkpoint |
| `qc/checks/check_ai_jobs.py` | Simulated PCs, installer tiers, face verdicts, shared lock | verified in isolation | check_ai_jobs + sabotage 4/4 | this checkpoint |
| `qc/checks/check_stt_openvino.py` | AI device selection | verified in isolation | 330 isolated assertions; full gate pending | 182dcae9 |
| `qc/checks/check_voice_gpu_and_ask_speed.py` | AI device selection | verified in isolation | 330 isolated assertions; full gate pending | this checkpoint |
| `shared/web/lang/ja.json` | Settings status, language pack or Help | verified in isolation | Node VM and generated-source check; real browser pending | 182dcae9 |
| `shared/web/lang/th.json` | Settings status, language pack or Help | verified in isolation | Node VM and generated-source check; real browser pending | 182dcae9 |
| `shared/web/lang/zh.json` | Settings status, language pack or Help | verified in isolation | Node VM and generated-source check; real browser pending | 182dcae9 |
| `tools/bench_lock.py` | Shared lock, inventory or device fixtures | verified in isolation | check_ai_jobs 63/0; isolated sabotage 4/4 | 182dcae9 |
| `tools/codex_dispatch.py` | Existing branch metadata or launcher | inherited | not run | 4d93ae1a |
| `tools/face_ov_bench.py` | Shared atomic BENCH_LOCK delegation | verified in isolation | check_face_openvino + check_ai_jobs + sabotage 4/4 | this checkpoint |
| `tools/ollama_backend.py` | Benchmark and fallback wiring | verified in isolation | fake STT/Ollama checks; hardware timing not run | cbd6653b |
| `tools/ollama_serve.py` | Benchmark and fallback wiring | verified in isolation | fake STT/Ollama checks; hardware timing not run | this checkpoint |
| `tools/stt_ov_bench.py` | Benchmark and fallback wiring | verified in isolation | fake STT/Ollama checks; hardware timing not run | cbd6653b |
