---
date: 2026-12-02
kind: fixed
prs: -
area: tools
title: Codex simple tier uses a model the ChatGPT account supports (gpt-6.1-terra); no --tier now means the cheap tier
---
Problem: `--tier simple` for Codex named gpt-6.2-terra, which a ChatGPT account refuses ('model is not supported'), so every simple Codex dispatch failed; and the default tier was the expensive one.
Method: simple = gpt-6.1-terra (low); dispatchers without --tier use the simple tier (user 2026-12-02); hard stays gpt-6.2-sol / gemini-4-neon-medium.
