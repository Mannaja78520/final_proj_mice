---
date: 2026-12-12
kind: improved
prs: -
area: voice
title: Voice: cross-app local AI slot and memory guard
---
Problem: Voice app called local Ollama without checking shared local AI concurrency or free RAM.
Method: Added a shared localai_slots.json slot/memory guard in apps/voice/local_ai.py and wrapped local openai_think calls in apps/voice/providers.py.
Numbers: check_local_ai_on_demand + check_local_ai_warm + check_changelog passed (27/0); sabotage.py 2/2 caught; full --changed QC hit PC OpenBLAS MemoryError on 2 heavy STT/helper checks (delegated to GitHub full-qc).
By: 2026-12-12 19:39 gemini - Voice: cross-app local AI slot and memory guard
