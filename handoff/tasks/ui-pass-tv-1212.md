# TV UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:ai-watch
Tier: simple
Queue: auto
Conversation: codex dispatch
Lease-until: 2026-12-13 22:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 21:57 +0700
Branch: claude/ui-pass-tv-1213
Last commit: 11d61cc6
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + Help 4 languages) and `impeccable`/`animation-performance` design pass on `apps/tv/`.

## Requirements and decisions
- 2026-12-12 gemini (PR #472): queued this task: 4 languages static+dynamic, Help 4 languages, design/motion pass with themes.css tokens.
- 2026-12-13 user (Claude project chat, main timeline): take ui-pass for Hub, TV, Camera, Gacha as separate task/branch/PR per repo rules; check board, GitHub, leases and finished work first; do not overwrite others' work; steps needing a real Windows PC, camera or robot are reported as untested.
- 2026-12-13 claude: header Branch was gemini/ui-queue-batch1-1212 (PR #472, merged; it only queued the task), reset so sync writes this branch.
- 2026-12-13 claude: one PR per app (scope rule 2026-12-12). No change to app.json language fields or shared/web/MICE-lang.js: those belong to the parallel lang-default-rollout-1213 thread.
- Open: whether a browser may be installed in the cloud session for the 4-language scan and screenshots (asked the user 2026-12-13 20:55 +0700).

## Doing now
Run `python qc/run_qc.py --changed --quiet`, push, open draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 11d61cc6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/tv/index.html` | hover transitions colour-only, focus ring, now-playing line role=status | modified | not run | uncommitted |
| `apps/tv/lang/ja.json` | +14 status/error texts | modified | not run | uncommitted |
| `apps/tv/lang/th.json` | +14 status/error texts | modified | not run | uncommitted |
| `apps/tv/lang/zh.json` | +14 status/error texts | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-tv-ui-pass.md` | change log entry | added | not run | uncommitted |

## Facts found
- shared/web/MICE-lang.js:23 lookup = exact text match; :222 pattern() with {} only runs for text inside .statline or [role=status], attributes, or MICELang.say.
- apps/tv/index.html: refreshNote already role=status (so "Updated {}" works); nowSeq had no role, so "Starting {}…" never translated.
- Most TV static labels are translated by shared/web/lang/<code>.json, not apps/tv/lang.
- qc/checks/check_tv_remote.py:100 reads playProgress style.width ("25%"): keep the width-based progress bar.
- shared/web/MICE.css:284 global prefers-reduced-motion rule already covers every app.
- Help th/en/zh/ja: same structure (1 h2, 1 h3, 2 images); no feature changed, so no Help edit.

## Done
- 2026-12-13: translations + motion/focus edits (see File status).

## Next
1. QC --changed, push, draft PR; browser check (4 langs, 1280x800 + 390x844, light/dark) if a browser is allowed.
2. Untested here: real TV/phone browser, real Nong.

## Blocked
- nothing (browser question is not blocking the code)
