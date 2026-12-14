# 4-language UI with a shared Hub default and per-app overrides across MICE apps

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 08:37 +0000
Branch: main
Last commit: -
Plan: -

## Goal
Moved from handoff/tasks/prasan-project-context-1212.md (PR #463, done) so the follow-up is not lost when that file is deleted.
Bring the 4-language UI (th/en/zh/ja) to the remaining MICE and partner apps, with one shared Hub language default that each app can override. Split per app before work starts (one task / one PR = one app).

## Requirements and decisions
- 2026-12-12 (prasan-project-context-1212, Next): broader 4-language UI plus a shared Hub default with per-app overrides across remaining MICE/partner apps is separate follow-up work; leave Photobooth untouched while it is in use.
- 2026-12-12 (AI rules, user): one task / one PR = one app; run python tools/handoff.py split <task> for multi-app work.
- 2026-12-13 (user, project chat 08:36Z): handle the task-file cleanup fully; this file was split out so the follow-up stays open.
- Open: whether the Photobooth hold from 2026-12-12 still applies (a later rule lifted the Photobooth code freeze); ask before touching Photobooth.

## Doing now
Not started.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: -

No edits yet.

## Facts found
- Prasan already has th/en/zh/ja via web/i18n.js and /api/language (Prasan PR #9, merged 8a4280be).
- Faces got en.json parity and a 4-language check in faces-lang-1212.

## Done
- Nothing yet.

## Next
1. List which MICE and partner apps still lack the four languages, then run python tools/handoff.py split lang-default-rollout-1213 into one task per app.

## Blocked
- Nothing.
