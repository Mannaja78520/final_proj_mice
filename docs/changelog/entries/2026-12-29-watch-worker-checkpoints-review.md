---
date: 2026-12-29
kind: fixed
prs: 763
area: tools
title: AI Watch keeps worker state consistent across retries
---
Problem: Quiet one-shot tests could stop early, and retries could inherit stale logs or leave a stopped worker's lease in place.
Method: Respect test grace and read-loop limits, isolate retry logs, preserve verified legacy task updates, and recognize queued sends. Redact contact addresses and key headers in resume briefs.
Fixed before: no
By: 2026-12-29 23:30 codex - AI Watch keeps worker state consistent across retries
