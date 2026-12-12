# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: codex
Queue-reason: failover
Queue: auto
Conversation: auto-202612120228
Lease-until: 2026-12-12 10:13 +0700
Status: doing
Updated: 2026-12-12 09:28 +0700
Branch: claude/mice-ids-1210
Last commit: this checkpoint
Plan: follows mice-rebrand-1123 (visible text, done in #392)

## Goal
User (via coordinator, 2026-12-10): rename EVERYTHING to uppercase MICE, identifiers too
(C++ `mice::`, mDNS name, JS global `Mice`, `boundary=mice`, agent project name, folders such
as `E:\final_proj\mice`), as long as everything keeps working like before, including every
place an AI links to these paths (Claude RC folders/env, `.claude` hooks/settings, Codex/Gemini
project names and configs, shortcuts, watchdog PC Assistant, installer, docs). Phase it, keep
old names working where deployed boards or other PCs depend on them, never break OTA.
Order: (1) pure-code identifiers, (2) protocol/firmware with dual support, (3) folder rename
LAST, only when no other AI works on the laptop. Do NOT touch the NUC or Photobooth code.

## Design: naming rule and compatibility per category
Naming rule: the brand token `mice`/`Mice` becomes `MICE` and the rest of the name stays:
`window.Mice` -> `window.MICE`, `miceTheme` -> `MICETheme`, `MiceToolsManager` -> `MICEToolsManager`,
`mice::` -> `MICE::`, `mice_nong` -> `MICE_nong`, `mice.css` -> `MICE.css`, `MiceHub` -> `MICEHub`.
English words "mouse/mice" (animal) are not the brand and are not in scope.

| Cat | What | Example | Compat rule |
| --- | --- | --- | --- |
| A | Code names, not stored, not on the wire | Python/JS classes, C++ namespace | Rename. JS `window.*` globals keep the old name as an alias (cached pages, friend pages). |
| B | Keys stored on a browser or PC | localStorage `mice.lang`, `mice_theme`, cookie `mice-login`, `mice-app.json`, `mice-studio-settings.json`, `mice_keys` | Write the new key; read new, else old, then copy old to new once. Never delete the old key in the same release. |
| C | Wire and protocol | `/mice.css` `/mice.js` routes, mDNS `mice.local`, multipart `boundary=mice`, board probe | Serve and accept both. Host names (mDNS/DNS) are case-insensitive: only the advertised case changes. Hub keeps `/mice.css` forever: Photobooth (frozen) probes `${hub}/mice.css`. |
| D | Build names | pio envs `mice_nong`, `mice_cam`, `mice_lift`, `mice_blank`, OTA image names | New envs; old env names stay as `extends` aliases until every script and rule uses the new ones. OTA accepts both image names. |
| E | File and folder names inside the repo | `shared/web/mice*.js`, `mice.css`, `MiceHub.spec`, `install_mice.py`, `.agents/skills/mice-*` | `git mv` via a temp name (case-only rename on Windows). CI runs on Linux (case-sensitive), so every reference changes in the same PR. Exe `MiceHub.exe` -> `MICEHub.exe`: Windows paths are case-insensitive, old shortcuts keep working. |
| F | Paths outside the repo | `E:\final_proj\mice`, `mice_system` | Phase 3. Case-only rename via a temp name while nothing runs. A junction is impossible (same name on NTFS) and not needed: old-case paths still resolve. Exact-string keys need a fix: Claude project memory dir `E--final-proj-mice`, Claude desktop approved folders / RC env, `~/.codex/config.toml` trusted projects, agy project "mice", watchdog config, scheduled tasks. Add the new-case entry, keep the old one. |
| G | History | `docs/changelog/entries`, `*/patches/`, `docs/bridge_archive`, old task files, `reports/` | Never rewrite. |
| H | Outward names | GitHub repo `final_proj_mice`, friend repo branches `add-mice-help` | Not in this task without a separate user yes (GitHub redirects, but friend clones and the NUC remote change). |

## Doing now
None; blocked pending the user's explicit phase 2b choice.
## File status
Baseline for this resume: a35fc133.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/mice-ids-1210.md` | Record blocked resume and advisor result | done | Board, PC Assistant, advisor; no source QC needed | this checkpoint |
## Facts found
- 2026-12-12: advisor on this resume says "continue unattended" does not choose phase 2b; keep blocked until explicit choice.
- 2026-12-12: advisor confirmed phase 2b must stop until the user chooses; recommended ?do not change?. No source edits were made.
- 2026-12-12: resumed from origin branch head f2c47f42. Live board read Git and GitHub. PR #405 is merged at 4037993b on origin/main, with quick-qc and full-qc successful. Origin/main handoff #448 leaves both gates in place, and the read-only Gemini review found no authorized next step.
- 2026-12-12 Codex resume: live board read Git and GitHub. Fetch and WIP push succeeded, so earlier Git permission failures no longer block work. Earlier takeover notes remain in ebfe96ff.
- GitHub confirms PR #405 merged at 4037993b, reachable from origin/main, with quick-qc and full-qc green. Handoff #448 at 60763c54 records the remaining gates. One read-only Gemini advisor call found no authorized phase 2b work before the user decision.
- Local-only QC fails (not the rename): `check_health_fast` (timing, red on clean main on this PC); `check_visual_language` camera th/zh/ja (red on main); Help Thai in en/zh/ja appears only in worktrees under `E:\final_proj\mice` because the hub then finds the friend apps (All-Jao, Reconize) beside the repo and their Help quotes Thai game names; a worktree in TEMP or CI does not list them.
- Sweep scripts: `$TEMP/mice_ids/rename1a.py`, `rename1b.py` (idempotent: they skip alias lines and fallback reads). Re-run after each rebase on main.
- 970 tracked files mention mice; most are paths, `mice.css` (667) and history (patches/changelog).
- `shared/web/mice.js` is embedded in firmware by `firmware/tools/gen_tables.py` -> `firmware/src/web/WebUI.h` (MiceJs/MiceCss tables): editing it means regenerating WebUI.h.
- `main_python/main.py:3407` board probe already lowercases (`"mice" in ...lower()`): accepts MICE.
- Friend repos: only Photobooth `frontend/src/features/booth/BackToActivities.tsx:37` fetches `${hub}/mice.css`. Face_Regonize and All-Jao-Games use no mice globals.
- `firmware/src/core/PortWrite.h:39` `namespace mice`; `firmware/src/sim/MiceSim.*` `namespace micesim`; `firmware/src/core/WebPortal.cpp:1113` and `main_python/main.py:2139` `boundary=mice`.
- `tools/codex_dispatch.py`, `tools/gemini_dispatch.py`: agent project name "mice" (`--project` default).

## Done
- 2026-12-12: Codex resumed at a35fc133; board showed the live lease. Renewed lease, ran PC Assistant ensure, and asked advisor once. Advisor says no phase 2b work without explicit user choice; no source files changed.
- 2026-12-12: resumed at newer head d02357ff; no implementation authorized because phase 2b still awaits the user choice. Worktree clean; PC Assistant ensure passed.
- 2026-12-12: verified current branch and clean worktree, ran PC Assistant ensure, asked the advisor once, and pushed handoff checkpoint 63b09b22. No source changes.
- Pushed resume checkpoint 557d17bc, verified merge evidence, and released the lease. This resume changed handoff metadata only.
- Reconciled local and remote handoffs, verified merge evidence, and pushed checkpoint 541249aa. This resume changed task metadata only.
- Design and inventory (this file).
- Phases 1a + 1b + 2a all MERGED in PR #405 (2026-12-11, quick-qc + full-qc green). PR #400 closed as superseded.
  - 1a: JS/Python code names -> MICE (`window.MICE`, `MICETheme`, `MICELogin`, `MICEAdv`, `MICELink`, `MICEGate`, `MICELang`, `MICEResources`...), old names kept as alias lines; `check_mice_ids`.
  - 1b: browser storage keys -> `MICE.lang`, `MICE_theme` ...; one-time copy in `shared/web/mice.js`, old keys read as fallback; `check_mice_keys`.
  - 2a: firmware `namespace MICE`, `MICEsim` (`src/sim/MICESim.*`), stream `boundary=MICE` (firmware + main.py); `pio run` 4 envs SUCCESS.
- Kept on purpose: OTA upload boundaries `----miceota` (hub_flash.py) and `----micehub` (main.py) so flashed boards still update; mDNS name `mice.local` stays lowercase (main.py compares Host lowercased; `MICE.local` already works).

## Next
1. Resume phase 2b only after the user chooses ?change? or ?do not change?. Advisor on 2026-12-12 confirmed no change is authorized without that choice.
2. Phase 2b, waiting on the user ("เปลี่ยน" / "ไม่เปลี่ยน"; recommended: do not change): repo file names (`mice.css`, `mice*.js`, `MiceHub.spec`/exe, `install_mice.py`, `.agents/skills/mice-*`), URL paths `/mice.css` `/mice.js` (Photobooth fetches `${hub}/mice.css`, Photobooth code is off limits), pio env names `mice_nong` etc. If "change": dual support (serve both URLs, keep old env aliases).
2. Phase 3 LAST, laptop only, never the NUC: case-only folder rename `E:\final_proj\mice` -> `MICE` (and `mice_system`) via a temp name, only when `python tools/handoff.py board` shows no live lease and the coordinator confirms no other AI/thread works on the laptop. Then update exact-string keys: Claude memory dir `E--final-proj-mice`, RC approved folder/env, `~/.codex/config.toml` trusted projects, agy project "mice" (`tools/codex_dispatch.py`, `tools/gemini_dispatch.py` `--project` default), watchdog/PC Assistant config, scheduled tasks (`MiceAIWatch` name kept). Verify RC, hub, apps, watchdog.

## Blocked
- Phase 2b: user decision; advisor confirms no work is authorized before it.
- Phase 3: coordinator clearance that the laptop is free and authorization for outside-repo path/config edits.
