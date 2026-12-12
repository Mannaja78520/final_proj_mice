# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: gemini
Queue-reason: resend
Queue: auto
Conversation: auto-202612120651
Lease-until: 2026-12-12 14:36 +0700
Status: blocked
Updated: 2026-12-12 13:59 +0700
Branch: gemini/mice-ids-install-1212
Last commit: ac1bb6a7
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
Phase 2b complete (`tools/install_mice.py` -> `tools/install_MICE.py` on `gemini/mice-ids-install-1212`); waiting on Phase 3 coordinator clearance.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ac1bb6a7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/install.json` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | 602/0 QC PASS | committed |
| `docs/INSTALL.md` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `docs/changelog/entries/2026-12-12-mice-ids-install-1212.md` | New changelog entry | added | 602/0 QC PASS | committed |
| `docs/install/choose-your-pc.md` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `docs/install/troubleshooting.md` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `docs/systems.json` | `install_mice` -> `install_MICE` | modified | 602/0 QC PASS | committed |
| `docs/systems/README.md` | Rebuilt via `tools/systems.py` | modified | 602/0 QC PASS | committed |
| `docs/systems/installer.md` | `install_mice.py` -> `install_MICE.py` + rebuilt | modified | 602/0 QC PASS | committed |
| `install.ps1` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `qc/checks/check_installer.py` | `import install_MICE` | modified | 602/0 QC PASS | committed |
| `qc/checks/check_uninstall.py` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `tools/deploy_vm/guest.ps1` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `tools/install_MICE.py` | Renamed from `tools/install_mice.py` + docstring | added | 602/0 QC PASS | committed |
| `tools/install_mice.py` | Renamed to `tools/install_MICE.py` | modified | 602/0 QC PASS | committed |
| `tools/installer/__init__.py` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `tools/installer/lockfile.py` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `tools/installer/steps.py` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |
| `uninstall.ps1` | `install_mice.py` -> `install_MICE.py` | modified | 602/0 QC PASS | committed |

## Facts found
- 2026-12-12: Full QC run 48943023098 passed on `windows`, `linux (1)`, `linux (4)`; failed on Linux case-sensitive paths (`shared/web/mice.js` in 6 checks, `shared/mice.css` in `check_dev_tools.py:354`), `MiceHub.spec` in `shows.py:259`/`build_stamp.py:151`, stale `docs/LAYOUT.md`, and `mice-ids-1210.md` >150 lines.
- 2026-12-12: `tools/snapshot.py:139` preserves old archives by mapping `shared/mice.css` -> `shared/MICE.css` and `shared/mice.js` -> `shared/MICE.js` on restore.
- 2026-12-12: Photobooth (`frontend/src/features/booth/BackToActivities.tsx:37`) fetches `${hub}/mice.css`; Hub keeps `/mice.css` and `/mice*.js` routes forever.
- 2026-12-12: `.agents/skills/mice-*` is referenced in `docs/ai_rules/` (requires explicit user order to change), so left untouched.

## Done
- Phases 1a + 1b + 2a MERGED in PR #405 (2026-12-11, quick-qc + full-qc green): JS/Python code names (`window.MICE`, `MICETheme`, ... with aliases), browser storage keys (`MICE.lang`, `MICE_theme` ... with migration), firmware `namespace MICE`, `MICEsim`, `boundary=MICE`.
- Phase 2b MERGED in PR #454 (2026-12-12, `ac1bb6a7`, quick-qc + full-qc run 48943955311 green): Renamed `shared/web/mice.css` -> `MICE.css`, `mice.js` -> `MICE.js`, `mice-{lang,password,ui}.js` -> `MICE-*` (legacy routes + snapshot restore aliases kept), `MiceHub.spec` -> `MICEHub.spec`, added `MICE_*` PlatformIO envs with `mice_*` `extends` aliases, regenerated `firmware/generated/MiceCss.h`, `docs/systems/`, `docs/LAYOUT.md`, and `docs/CHANGELOG.md`.
- Phase 2b follow-up (`gemini/mice-ids-install-1212`): Renamed `tools/install_mice.py` -> `tools/install_MICE.py`, updated `install.ps1`, `uninstall.ps1`, `tools/installer/`, `tools/deploy_vm/guest.ps1`, `config/install.json`, `docs/INSTALL.md`, `docs/install/`, `docs/systems.json`, `qc/checks/check_{installer,uninstall}.py`, rebuilt `docs/systems/` and `docs/CHANGELOG.md`.
- Kept on purpose: OTA boundaries `----miceota`/`----micehub`, mDNS `mice.local` (case-insensitive).

## Next
1. Phase 3 LAST (laptop only, never NUC): case-only folder rename `E:\final_proj\mice` -> `MICE` once board shows no live lease and coordinator clears laptop.

## Blocked
- Phase 3: coordinator clearance that laptop is free and authorization for outside-repo path/config edits.
