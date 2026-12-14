# TV UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: simple
Queue: auto
Conversation: user handoff 2026-12-14 (TV #491 Refresh + accessibility)
Lease-until:
Status: blocked
Waiting-for: person
Updated: 2026-12-14 05:04 +0000
Branch: claude/ui-pass-tv-1213
Last commit: 2d0e7211
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + Help 4 languages) and `impeccable`/`animation-performance` design pass on `apps/tv/`.

## Requirements and decisions
- 2026-12-12 gemini (PR #472): queued this task: 4 languages static+dynamic, Help 4 languages, design/motion pass with themes.css tokens.
- 2026-12-13 user (Claude project chat, main timeline): take ui-pass for Hub, TV, Camera, Gacha as separate task/branch/PR per repo rules; check board, GitHub, leases and finished work first; do not overwrite others' work; steps needing a real Windows PC, camera or robot are reported as untested.
- 2026-12-13 claude: header Branch was gemini/ui-queue-batch1-1212 (PR #472, merged; it only queued the task), reset so sync writes this branch.
- 2026-12-13 claude: one PR per app (scope rule 2026-12-12). No change to app.json language fields or shared/web/MICE-lang.js: those belong to the parallel lang-default-rollout-1213 thread.
- 2026-12-13 Codex resume: Windows already has Edge and Chrome. Browser verification can proceed without installing a browser. The cloud install question remains unanswered.
- 2026-12-13 user (Claude project chat, main timeline, 22:04 +0700): Codex ran out of tokens; Claude takes this task over and finishes it. Codex's live lease (codex:ai-watch, to 22:47 +0700) is overridden on that word; Codex's commits on this branch changed only this file and are kept.
- 2026-12-14 user (Claude project chat, main timeline, 11:56 +0700): fix the Refresh message that wrongly reports success and check Gemini's accessibility notes before #491 goes for review again; screenshots in 4 languages and real browser/device checks stay on the user's laptop.
- 2026-12-13 user (same message as the takeover): yes to installing a test browser in the cloud session. Result: this cloud session blocks browser downloads (PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1, download host set to an unreachable address, /opt/pw-browsers empty), so no browser was installed; the browser checks run only in GitHub CI (Chrome).

## Doing now
Nothing: round 2 is on PR #491; waiting for the user's review and merge. Not run here: browser screenshots in 4 languages, a real TV or phone browser, a screen reader, real Nong.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 11d61cc6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `apps/tv/index.html` | hover transitions colour-only, focus ring, now-playing line role=status | modified | not run | 2d0e7211 |
| `apps/tv/lang/ja.json` | +14 status/error texts | modified | not run | 2d0e7211 |
| `apps/tv/lang/th.json` | +14 status/error texts | modified | not run | 2d0e7211 |
| `apps/tv/lang/zh.json` | +14 status/error texts | modified | not run | 2d0e7211 |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | uncommitted |
| `docs/ai_rules/safety_and_repos.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-come-and-cheer-arms-records.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-device-cache-disk-race.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-handoff-cleanup-479.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-tv-ui-pass.md` | change log entry | added | not run | 5ac7e49e |
| `docs/changelog/entries/2026-12-14-cloud-freshness.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-tv-refresh-honest.md` | - | added | not run | uncommitted |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-modules.md` | - | modified | not run | 2d0e7211 |
| `docs/systems/hub-show.md` | - | modified | not run | 2d0e7211 |
| `docs/systems/hub-studio.md` | - | modified | not run | 2d0e7211 |
| `handoff/tasks/cheer-wide-arms-1211.md` | - | added | not run | uncommitted |
| `handoff/tasks/cloud-freshness-rule-1214.md` | - | added | not run | uncommitted |
| `handoff/tasks/lang-default-rollout-1213.md` | - | added | not run | uncommitted |
| `handoff/tasks/prasan-help-463-1213.md` | - | deleted | not run | uncommitted |
| `handoff/tasks/prasan-plan-recovery-1213.md` | - | added | not run | uncommitted |
| `handoff/tasks/prasan-project-context-1212.md` | - | deleted | not run | uncommitted |
| `main_python/resource_hardware.py` | - | modified | not run | uncommitted |
| `qc/checks/check_health_fast.py` | - | modified | not run | uncommitted |
| `qc/checks/check_press_feedback.py` | - | modified | not run | 2d0e7211 |

## Facts found
- 2026-12-14: Gemini's accessibility notes for #491 are not on GitHub (no PR comment or review); the Gemini permissions task (#497 branch) says the laptop TV worktree is behind its remote and has staged and unstaged task-file changes. Those notes and changes were not seen here; this pass is Claude's own review.
- shared/web/MICE-lang.js:23 lookup = exact text match; :222 pattern() with {} only runs for text inside .statline or [role=status], attributes, or MICELang.say.
- apps/tv/index.html: refreshNote already role=status (so "Updated {}" works); nowSeq had no role, so "Starting {}…" never translated.
- Most TV static labels are translated by shared/web/lang/<code>.json, not apps/tv/lang.
- qc/checks/check_tv_remote.py:100 reads playProgress style.width ("25%"): keep the width-based progress bar.
- shared/web/MICE.css:284 global prefers-reduced-motion rule already covers every app.
- Help th/en/zh/ja: same structure (1 h2, 1 h3, 2 images); no feature changed, so no Help edit.

## Done
- 2026-12-13: translations + motion/focus edits (see File status).

- 2026-12-13: reconciled 2e000ce7 with origin and found existing draft PR #491.
- 2026-12-14: Refresh reports only what it saw (hub down, Nong silent, still checking); accessibility pass (live line written on change only, progressbar, aria-pressed, speech box label, joint bars hidden, Mute 32 px). check_press_feedback runs the TV script under node; it fails on the old code (3 Refresh cases + live line).

## Next
1. QC --changed, push, draft PR; browser check (4 langs, 1280x800 + 390x844, light/dark) if a browser is allowed.
2. Untested here: real TV/phone browser, real Nong.

## Blocked
- Waiting for the user to review and merge PR #491 (merging is the user's call).
