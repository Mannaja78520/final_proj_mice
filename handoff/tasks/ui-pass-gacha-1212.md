# Gacha UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: simple
Queue: auto
Conversation: user takeover 2026-12-13 (Codex out of tokens)
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-13 15:16 +0000
Branch: claude/ui-pass-gacha-1213
Last commit: 070dd839
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + Help 4 languages) and `impeccable`/`animation-performance` design pass on `apps/gacha/`.

## Requirements and decisions
- 2026-12-12 gemini (PR #472): queued this task: 4 languages static+dynamic, Help 4 languages, design/motion pass with themes.css tokens.
- 2026-12-13 user (Claude project chat, main timeline): take ui-pass for Hub, TV, Camera, Gacha as separate task/branch/PR per repo rules; check board, GitHub, leases and finished work first; do not overwrite others' work; steps needing a real Windows PC, camera or robot are reported as untested.
- 2026-12-13 claude: codex lease ended 2026-12-12 23:03 +0700 with no commit or branch on GitHub; header Branch was gemini/ui-queue-batch1-1212 (PR #472, merged; it only queued the task), reset so sync writes this branch.
- 2026-12-13 claude: one PR per app (scope rule 2026-12-12). No change to app.json language fields or shared/web/MICE-lang.js: those belong to the parallel lang-default-rollout-1213 thread.
- 2026-12-13 claude: Thai preset data (machine names, places, notes, event names in apps/gacha/presets) is the user's event data typed into tables, left as written.
- 2026-12-13 user (Claude project chat, main timeline, 22:04 +0700): Codex ran out of tokens; Claude takes this task over and finishes it. Codex's live lease (codex:ai-watch, to 22:47 +0700) is overridden on that word; Codex's commits on this branch changed only this file and are kept.
- 2026-12-13 user (same message): yes to installing a test browser in the cloud session. Result: this cloud session blocks browser downloads (PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1, download host set to an unreachable address, /opt/pw-browsers empty), so no browser was installed; the browser checks run only in GitHub CI (Chrome).
- 2026-12-14 user chat: finish all pending non-lab laptop tasks and verify 4-language UIs with real browser evidence.

## Doing now
Done — Windows Edge 4-language browser verification passed 16/16; PR #494 ready with auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/gacha/index.html` | Hall/phase/pocket/tuning colours use theme tokens | modified | not run | f6131509 |
| `apps/gacha/lang/en.json` | +7 Thai preset/log texts in English | modified | not run | 027dd19d |
| `apps/gacha/lang/ja.json` | +66 status, motion and preset texts | modified | not run | f6131509 |
| `apps/gacha/lang/th.json` | +59 status and motion texts | modified | not run | f6131509 |
| `apps/gacha/lang/zh.json` | +66 status, motion and preset texts | modified | not run | f6131509 |
| `apps/gacha/motion.js` | motion label goes through MICELang.say | modified | not run | 027dd19d |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | f6131509 |
| `docs/changelog/entries/2026-12-13-gacha-ui-pass.md` | change log entry | added | not run | f6131509 |

## Facts found
- Gacha statuses are written as textContent into .statline elements, so exact entries and {} patterns in apps/gacha/lang translate them (shared/web/MICE-lang.js:46).
- GachaMotion.run labels ("Force drop", "Pocket test"...) were joined into "label: accepted…" lines, so the label never translated; motion.js now passes it through MICELang.say first (guarded for node QC).
- Hall detected/clear, phase badge, pocket note and tuning row used fixed light colours (#16a34a, #94a3b8, #e0f2fe, #f8fafc...), unreadable in dark themes.
- apps/gacha/lang/en.json maps Thai source texts to English; preset notice buttons and the empty log row were Thai-only.
- Help th/en/zh/ja: same structure (5 h3, 19 li); no feature changed, so no Help edit.
- shared/web/MICE.css:284 global prefers-reduced-motion rule already covers every app.

## Done
- 2026-12-13: translations, motion label, theme colours (see File status).
- 2026-12-13 (after takeover): machine row buttons and the tuning panel in th/zh/ja (32 texts each); Force Drop, Drain, Estimate and Test 1 Pocket buttons moved from fixed light colours to --warn/--acc/danger so dark themes stay readable. "Tuning for <name>" became "Tuning: <name>" so the word can be translated.
- 2026-12-14: verified `apps/gacha/index.html` in Windows Edge (`msedge` headless via Playwright) across 4 languages (`en`/`th`/`zh`/`ja`) × 2 viewports (`1280x800`, `390x844`) × 2 themes (`light`, `dark`): 16/16 passed, 0 horizontal overflow, 0 console/page/HTTP errors.

## Next
- Wait for GitHub `full-qc` + `auto-merge` on PR #494.
- Left for a later pass: the Google Sheet status line (built from several parts), and error chains from presets.js that join board replies.
- Untested here: real gacha machines and boards, a phone at 390x844, the Hub on the Windows PC.

## Blocked
- None.
