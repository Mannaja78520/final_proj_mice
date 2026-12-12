---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Prasan: Ollama/OpenAI-compatible settings, per-project model, and parallel queue
---
Problem: Prasan Local AI only supported Ollama with a single global model and had no memory-aware concurrency queue or OpenAI-compatible API settings.
Method: Added Ollama + OpenAI-compatible API configuration, per-project local model selection, and parallel slot/memory-aware queuing in Prasan.
Numbers: Prasan unit tests 52/0 (24.1s), LocalAITest 9/0 (8.1s), node --check exit 0; see docs/experiments/experiment-records.md.
By: 2026-12-12 19:24 gemini - Prasan: Ollama/OpenAI-compatible settings, per-project model, and parallel queue
