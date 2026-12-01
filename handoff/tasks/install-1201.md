# One-command installer + always-on supervisor

Owner: claude (project thread "One-command install of hub and apps")
Updated: 2026-12-01 19:20 +0000
Branch: claude/project-thread-4pl6td
Last commit: see `git log` on the branch
Plan: none added (PLAN.html is a hot file; this task file is the record)

## Goal
User 2026-12-01: install the hub with ONE command on any Windows PC/laptop (NVIDIA, AMD, Intel or no GPU), apps installable
after the hub, safe to re-run, plain words, clear no-internet message, unattended soak (auto-start, restart, log rotation,
no disk filling). First real test tomorrow on an MSI Cubi NUC AI (Core Ultra 7 155H, no dGPU). No earlier GPT installer work
existed anywhere (repo, branches, PC working tree): started fresh, reusing `tools/add_app.py` and the hub's app registry.

## Doing now
Windows test on the user's PC (RC session, D:\mice_install_test, side ports 11999/18642). Then full QC on the PC, PR, auto-merge.

## File status
Baseline: 852fc5a (main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `install.ps1` | bootstrap: internet, Git, Python 3.10-3.13, clone/zip, hands over; ASCII only | done | QC check_installer (quick, fakes); parser clean on PC (0 errors) | branch |
| `tools/install_mice.py`, `tools/installer/*` | steps, runner, messages, system fakes-friendly | done | QC check_installer 43 ok (fakes); real run on PC pending | branch |
| `config/install.json`, `config/install_text.json` | all data: steps, downloads, models, friend apps, th/en words | done | check_installer | branch |
| `main_python/supervisor.py`, `config/supervisor.json` | always-on hub: restart, hang, memory, daily restart, log cap, disk guard | done | QC check_supervisor 28 ok (real child processes) | branch |
| `main_python/main.py` | `--no-browser` / MICE_NO_BROWSER | done | check_supervisor (source) | branch |
| `qc/checks/check_installer.py`, `check_supervisor.py` | new checks | done | pass | branch |
| `docs/INSTALL.md`, Help part `install.html` + topics/bytask/th/zh/ja packs | docs + Help 4 languages | done | build_web, lang check | branch |
| `docs/systems.json`, `config/layout.json`, `docs/changelog/entries/*` | registration | done | systems build, changelog check | branch |

## Facts found
- Friend repos: Face_Regonize = github.com/ChocolateOwO/Face_Regonize (its own `scripts/setup-windows.ps1 -Mode cpu|gpu`, needs Python 3.13 + Node 24, prints a random admin password ONCE); All-Jao-Games = github.com/Kittifirst/All-Jao-Games (`npm ci`); Photobooth = ChocolateOwO/Photobooth (release-tag installer that asks an admin password; NOT in the installer, moving to APOE). Whether they are private is unknown from the cloud: git clone failure is a skipped app, not a failed install.
- The hub is stdlib-only; Voice needs faster-whisper/edge-tts/sounddevice/numpy/scipy; torch is lazy (`apps/voice/local_llm.py`), so the installer skips torch/transformers/accelerate. On NVIDIA it adds `nvidia-cublas-cu12`/`nvidia-cudnn-cu12` (service.py `_add_nvidia_wheel_dlls` finds them).
- Typhoon tag `typhoon25-4b` = `ollama pull hf.co/typhoon-ai/typhoon2.5-qwen3-4b-gguf:Q4_K_M` then `ollama cp` (HF repo exists, Apache-2.0, 2.5 GB). Thai hearing model = Thaweewat/whisper-th-medium-ct2 (config/voice_providers.json).
- Ollama is the portable zip (`ollama.com/download/ollama-windows-amd64.zip`, + `-rocm.zip` on AMD) in `.local/ollama`, never the Windows tray app. The NUC thread (PR #301) made `tools/ollama_serve.py` read `.local/local_ai.json` and `.local/ollama/ollama.exe`, and added `--bench` (only does something on an iGPU-only PC).
- `{parent}/Face_Regonize` etc.: friend apps sit beside `mice_system` in the install root, so the hub finds them; installer also calls `tools/add_app.py`.
- Auto-start is a Task Scheduler task at sign-in (interactive, restart on failure), NOT a service: the hub needs the user's desktop/audio session. A PC that must return after a power cut also needs Windows auto sign-in + BIOS "power on after loss" (documented, not changed by the installer).
- The RC session started in env_014BQ... is AUTO mode and its classifier refuses running downloaded scripts (even a local checkout); the bypass env env_01MebC86... worked.

## Done
- Everything in the table. QC quick-checks pass on the Linux cloud box; the Windows run is pending.

## Next
1. Read the PC test report; fix what it finds; full QC on the PC (`python qc/run_qc.py --quiet`), mark PR ready + label auto-merge.
2. After merge: the one command works from `main`. Re-test on the NUC tomorrow; collect `.local/logs/install.log` and `install_hardware.json`.

## Blocked
- nothing (real clean-Windows test is on a PC that already has Python/Git; Sandbox/VM clean-machine run still open).
