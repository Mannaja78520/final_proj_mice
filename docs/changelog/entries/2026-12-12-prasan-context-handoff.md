---
date: 2026-12-12
kind: fixed
prs: -
area: hub
title: Prasan: preserve coordinator decisions across rollover and failover
---
Problem: Prasan rollover+failover could double-wrap the JSON handoff inside pending_instruction and lacked disk-backed Runner integration tests.
Method: Tracked raw pending instruction separately in Prasan core/orchestrator.py, added Runner integration tests in tests/test_handoff_context.py, and recorded results in docs/experiments/experiment-records.md.
Numbers: test_handoff_context 7/7 passed in 0.154s (fake providers); full suite 42/43 passed (1 legacy test_app.py assertion failure); see docs/experiments/experiment-records.md.
By: 2026-12-12 10:28 gemini - Prasan: preserve coordinator decisions across rollover and failover
