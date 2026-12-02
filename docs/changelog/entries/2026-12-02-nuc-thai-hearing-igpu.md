---
date: 2026-12-02
kind: improved
prs: -
area: voice
title: Thai hearing on an Intel NUC's built-in GPU when it measures as accurate as the CPU (about 2.6x faster on the laptop iGPU)
---
Problem: on a PC with no NVIDIA card Thai hearing ran on the CPU (~8 s per clip on the NUC) and competed with face recognition; the first try on the built-in GPU wrote worse Thai (0.54 vs 0.74).
Method: exported the exact model version the CPU path uses and stopped repeated words; each PC measures once in the background and uses its built-in GPU only when the text is as good as the CPU path on the same clips and faster; any error falls back to the CPU.
Numbers: laptop iGPU 2.99 s vs CPU 7.9 s per clip, similarity 0.754 vs 0.738 (shipped clips: 2.92 vs 7.10 s, 0.984 vs 0.978); the NPU read worse (0.653) and stays unused. docs/experiments/experiment-records.md "Whisper on OpenVINO, rounds 1-2".
