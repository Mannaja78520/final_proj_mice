# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: gemini
Queue-reason: failover
Queue: auto
Conversation: auto-202612120640
Lease-until: 2026-12-12 14:25 +0700
Status: doing
Updated: 2026-12-12 13:40 +0700
Branch: claude/mice-ids-1210
Last commit: efb1b56e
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
Pushed Linux Full QC fixes to PR #454 (`auto-merge` active; 784/0 local targeted QC passed); awaiting GitHub Full QC + squash-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 564348aa

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/checks/check_accounts.py` | `mice.js` -> `MICE.js` | modified | 784/0 QC PASS | committed |
| `qc/checks/check_login_anywhere.py` | `mice.js` -> `MICE.js` | modified | 784/0 QC PASS | committed |
| `qc/checks/check_mice_keys.py` | `mice.js` -> `MICE.js` | modified | 784/0 QC PASS | committed |
| `qc/checks/check_themes.py` | `mice.js` -> `MICE.js` | modified | 784/0 QC PASS | committed |
| `qc/checks/check_ux_audit_round2.py` | `mice.js` -> `MICE.js` | modified | 784/0 QC PASS | committed |
| `qc/data/app_lifecycle.js` | `mice.js` -> `MICE.js` | modified | 784/0 QC PASS | committed |
| `qc/checks/check_dev_tools.py` | `shared/mice.css` -> `shared/MICE.css` | modified | 784/0 QC PASS | committed |
| `main_python/build_stamp.py` | `MiceHub.spec` -> `MICEHub.spec` (compat) | modified | 784/0 QC PASS | committed |
| `main_python/shows.py` | `MiceHub.spec` -> `MICEHub.spec` | modified | 784/0 QC PASS | committed |
| `main_python/main.py` | `MiceHub.spec` -> `MICEHub.spec` | modified | 784/0 QC PASS | committed |
| `main_python/web/help/parts/firmware.html` | `MiceHub.spec` -> `MICEHub.spec` | modified | 784/0 QC PASS | committed |
| `main_python/web/home/parts/top.html` | `MiceHub.spec` -> `MICEHub.spec` | modified | 784/0 QC PASS | committed |
| `shared/web/lang/help/{ja,th,zh}.json` | `MiceHub.spec` -> `MICEHub.spec` | modified | 784/0 QC PASS | committed |
| `docs/LAYOUT.md` | Rebuilt from `config/layout.json` | modified | 784/0 QC PASS | committed |
| `docs/systems/hub.md` | `MiceHub.spec` -> `MICEHub.spec` | modified | 784/0 QC PASS | committed |
| `main_python/web/{help,hub}.html` | Rebuilt via `tools/build_web.py` | modified | 784/0 QC PASS | committed |

## Facts found
- 2026-12-12: Full QC run 48943023098 passed on `windows`, `linux (1)`, `linux (4)`; failed on Linux case-sensitive paths (`shared/web/mice.js` in 6 checks, `shared/mice.css` in `check_dev_tools.py:354`), `MiceHub.spec` in `shows.py:259`/`build_stamp.py:151`, stale `docs/LAYOUT.md`, and `mice-ids-1210.md` >150 lines.
- 2026-12-12: `tools/snapshot.py:139` preserves old archives by mapping `shared/mice.css` -> `shared/MICE.css` and `shared/mice.js` -> `shared/MICE.js` on restore.
- 2026-12-12: Photobooth (`frontend/src/features/booth/BackToActivities.tsx:37`) fetches `${hub}/mice.css`; Hub keeps `/mice.css` and `/mice*.js` routes forever.
- 2026-12-12: `.agents/skills/mice-*` is referenced in `docs/ai_rules/` (requires explicit user order to change), so left untouched.

## Done
- Phases 1a + 1b + 2a MERGED in PR #405 (2026-12-11, quick-qc + full-qc green): JS/Python code names (`window.MICE`, `MICETheme`, ... with aliases), browser storage keys (`MICE.lang`, `MICE_theme` ... with migration), firmware `namespace MICE`, `MICEsim`, `boundary=MICE`.
- Phase 2b (PR #454): Renamed `shared/web/mice.css` -> `MICE.css`, `mice.js` -> `MICE.js`, `mice-{lang,password,ui}.js` -> `MICE-*` (legacy routes + snapshot restore aliases kept), `MiceHub.spec` -> `MICEHub.spec`, added `MICE_*` PlatformIO envs with `mice_*` `extends` aliases, regenerated `firmware/generated/MiceCss.h`, `docs/systems/`, `docs/LAYOUT.md`, and `docs/CHANGELOG.md`.
- Kept on purpose: OTA boundaries `----miceota`/`----micehub`, mDNS `mice.local` (case-insensitive).

## Next
1. Run targeted QC checks for all 5 Linux Full QC failures, commit + push to PR #454 (`auto-merge`), let GitHub Full QC turn green and merge.
2. Remaining Phase 2b (optional follow-up): `tools/install_mice.py` -> `tools/install_MICE.py`.
3. Phase 3 LAST (laptop only, never NUC): case-only folder rename `E:\final_proj\mice` -> `MICE` once board shows no live lease and coordinator clears laptop.

## Blocked
- Phase 3: coordinator clearance that laptop is free and authorization for outside-repo path/config edits.
