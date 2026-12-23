---
date: 2026-12-23
kind: improved
prs: -
area: tools
title: AI Watch records the model and tokens each AI really used
---
Problem: only the model AI Watch asked for was stored; Codex and Gemini tokens were almost always missing.
Method: read the Codex session file and the Gemini event stream; what a CLI does not say stays unreported.
Numbers: one real run each: Codex 1410597 input and 7980 output tokens, Gemini 28804 and 23.
By: 2026-12-23 19:23 claude - AI Watch records the model and tokens each AI really used
