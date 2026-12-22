---
date: 2026-12-15
kind: improved
prs: -
area: tools
title: Record Inkling-2-Mini + Prasan end-to-end benchmark and capability matrix
---
Problem: Inkling-2-Mini IQ4_NL had not been tested end-to-end with updated Prasan (OpenAI-compatible provider) or benchmarked across coding, planning, tool calling, code review, and Thai voice/multi-turn roles.
Method: Fast-forwarded E:/final_proj/prasan to 9f986a0 (preserving local edits in stash) and ran a 9-test benchmark against live llama-server (RTX 5070 Ti 12 GB + 32 GB RAM) and Prasan LocalAI/Chat.
Numbers: 7.7s warm load, 8.8 GB VRAM, 18.0-23.8 tok/s warm; Prasan e2e PASS (4.49s, single-turn), coding 5/5 (8.66s), JSON planning PASS (8.82s), code review PASS (11.42s), tool abstain PASS (3.07s); multi-turn Thai recall hit repetition loop at temp 0.1; see docs/experiments/experiment-records.md.
By: 2026-12-15 00:46 gemini - Record Inkling-2-Mini + Prasan end-to-end benchmark and capability matrix
