# One-command full test + CPU/GPU split detection

Owner: claude:full-test-1204
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA34vrw2KHR9DFsubahjAdU8v
Lease-until: 2026-12-04 05:31 +0000
Status: doing
Updated: 2026-12-04 04:46 +0000
Branch: claude/project-thread-l1jlxo
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
(1) One command to run the full test (QC + docs/experiments/2026-12-03_nuc/run_all.py, every app, every chip), with the secret face-test zip passed as a path or picked in a window. (2) Installer: CPU vendor and GPU vendor are separate; detect each (Intel/AMD CPU with iGPU/NPU; NVIDIA/AMD/none dGPU), right runtime per combination, old profile names keep working. AMD is untested on real hardware.

## Doing now
Scoped QC (`--changed`) running; then sabotage proofs, push, PR (draft), label auto-merge.

## File status
Baseline: 25ba914 (main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/resource_hardware.py` | `split_hardware` (processor and graphics apart); `hardware_tier` uses it | done | check_installer (fakes) | pushed with branch |
| `config/gpu_vendors.json` | `cpus`, `kindOrder` rows | done | check_installer (fakes) | pushed with branch |
| `config/install_profiles.json` | `amd-apu` kind, `layers` (intel-openvino), `pickBackend` | done | check_installer (fakes) | pushed with branch |
| `config/hardware_profiles.json` | `amd-apu` entry (4 languages, jobs) | done | check_installer, ai_jobs checks | pushed with branch |
| `config/install_text.json` | th/en words for split line, apu plan, layer, kinds, amd-apu | done | check_installer (key parity) | pushed with branch |
| `tools/installer/{steps,profiles,context,system}.py` | detect apart, layers, `fits` takes list, `pickBackend`, NPU probe | done | check_installer 163 pass (fakes) | pushed with branch |
| `qc/checks/check_installer.py` | 5 kinds, 11 combination checks | done | 163 pass | pushed with branch |
| `config/full_test.json`, `tools/full_test.py`, `tools/fulltest/*`, `test.ps1` | one-command full test | done | check_full_test 37 pass (fakes); no real PC run | pushed with branch |
| `qc/checks/check_full_test.py` | new check | done | pass | pushed with branch |
| `docs/FULL_TEST.md`, `docs/INSTALL.md`, `docs/install/choose-your-pc.md`, `README.md` | docs | done | check_installer doc checks | pushed with branch |
| `main_python/web/help/parts/install.html`, `help.html`, `shared/web/lang/help/{th,zh,ja}.json` | Help 4 languages | done | scoped QC | pushed with branch |
| `docs/changelog/entries/2026-12-04-{full-test-one-command,cpu-gpu-split-detect}.md`, `docs/CHANGELOG.md` | change log | done | changelog check ok | pushed with branch |
| `docs/experiments/experiment-records.md` | record (fakes, not a measurement) | done | n/a | pushed with branch |
| `docs/systems.json`, `docs/systems/*`, `config/layout.json` | new system full-test | done | systems build | pushed with branch |

## Facts found
- `main_python/resource_hardware.py` already had `hardware_tier`; the installer had its own copy of the vendor rule in `steps.py` HardwareStep: both now call `split_hardware`.
- Drive folder listing via gdown works anonymously: 206 files, `cam01/cam01_YYYYMMDD_HHMMSS.mkv`.
- run_all.py writes into its own folder, so the full test copies `docs/experiments/2026-12-03_nuc` to the results folder first (git stays clean).
- Video face scoring has no known command in facetest.py: `config/full_test.json` `videos.faceCommand` is empty on purpose.

## Done
- see File status.

## Next
1. Real run on a PC: `irm .../test.ps1 | iex` with `$env:MICE_FACETEST_ZIP`; record numbers in experiment-records.md.
2. Fill `videos.faceCommand` once facetest.py has a video mode.

## Blocked
- nothing (AMD stays untested on real hardware).
