---
date: 2026-12-02
kind: improved
prs: -
area: tools
title: AI watcher: lease-aware reassign, cheap periodic pings, return after reset, and same-conversation status checks
---
Problem: ai_watch handed off tasks from log scrapes without checking per-AI availability pings, lease locks, return-after-reset safety, or live-session status checks.
Method: Added config/ai_agents.json and small OOP classes (AgentRegistry, AgentPinger, LeaseDispatcher) on top of tools/handoff_lease.py, wired into Watcher.tick() and covered by check_ai_watch_lease.
