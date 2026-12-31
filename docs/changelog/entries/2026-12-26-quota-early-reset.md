---
date: 2026-12-26
kind: fixed
prs: -
area: ai-watch
title: Resume queued AI work when provider quota returns early
---
Problem: A saved quota limit kept eligible work waiting after the provider quota had recovered.
Method: AI Watch and handoff use quota read after the limit to make the provider eligible again. Codex refreshes an exhausted rollout via the live quota probe, and a newer successful quota observation supersedes the older rollout during a probe outage. When AI Watch adopts a send receipt, it refreshes that provider's quota before checking running workers. A timed-out ping cannot use cached exhaustion to invalidate a recovery receipt. A low-quota denial found behind an unanswered ping is saved as a limit mark, so a later unanswered ping keeps the limit and the receipt; an older state file that kept such a denial only in availability is moved to the mark.
By: 2026-12-26 15:49 codex - Resume queued AI work when provider quota returns early
By: 2026-12-27 00:56 codex - Reconciled Codex ping isolation and verified early reset across the four configured providers
By: 2026-12-29 20:12 claude - Kept unclear-ping quota denials as limit marks so a later timed-out ping keeps the limit and the send receipt
