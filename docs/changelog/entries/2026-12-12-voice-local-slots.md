---
date: 2026-12-12
kind: improved
prs: -
area: voice
title: Voice: cross-app local AI slot and memory guard
---
Problem: Voice app called local Ollama without checking shared local AI concurrency or free RAM.
Method: Added a shared localai_slots.json slot/memory guard in apps/voice/local_ai.py and wrapped local openai_think calls in apps/voice/providers.py.
Numbers: Verified slot acquire/release and changed QC green.
By: 2026-12-12 19:39 gemini - Voice: cross-app local AI slot and memory guard
