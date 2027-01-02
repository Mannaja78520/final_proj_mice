---
date: 2026-12-29
kind: fixed
prs: 758
area: faces
title: Keep FaceReg consent and upload recovery reliable
---
Problem: Guests could lose their upload status and see a successful Wi-Fi check-in before their publication choice was saved.
Method: Keep the receipt after a lost reply, retry the Wi-Fi publication choice, and show event terms alongside the biometric disclosure. Publish complete nickname lists and open the backup Sheet by its configured ID.
Fixed before: no
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: Guest enrollment in Edge, 320–1440 px, 48 language/width checks, zero overflow or console errors, maximum CLS 0.080. Chinese and Japanese random aliases, event consent settings, and same-receipt recovery after an upload reply was dropped.
By: 2026-12-29 18:15 codex - Keep FaceReg consent and upload recovery reliable
