---
date: 2026-12-04
kind: improved
prs: -
area: install
title: The installer now looks at the processor and the graphics card apart, so AMD + NVIDIA, Intel + Radeon and AMD-only get the right runtime
---
Problem: the installer treated "AMD" or "Intel" as one thing, so an AMD processor with an NVIDIA card, or an Intel processor with a Radeon card, could get the wrong runtime.
Method: the processor and the graphics are detected apart (config/gpu_vendors.json cpus + kindOrder); the graphics pick the kind, an Intel processor with built-in graphics or an NPU adds OpenVINO on top; new kind `amd-apu` for a Ryzen with Radeon built-in graphics only; old names still work.
Numbers: 11 combinations checked against fakes (check_installer, 163 checks). AMD is not tested on real hardware.
By: 2026-12-04 04:54 claude - The installer now looks at the processor and the graphics card apart, so AMD + NVIDIA, Intel + Radeon and AMD-only get the right runtime
