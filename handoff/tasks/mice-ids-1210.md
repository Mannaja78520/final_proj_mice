# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: codex
Conversation: codex dispatch
Lease-until: 2026-12-12 04:53 +0700
Status: doing
Updated: 2026-12-12 04:08 +0700
Branch: claude/mice-ids-1210
Last commit: fecc4461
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
Blocked on human/coordinator gates; lease released and `Queue: auto` cleared so `ai-watch` stops re-dispatching until a gate opens. No code edits or tests run.

## File status
Baseline: 60763c54 (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/mice-ids-1210.md` | Release lease, clear `Queue: auto`, set `Status: blocked` matching `origin/main` (#448) | done | `check_handoff_first` PASS (289/289) | this checkpoint |

## Facts found
- Resume check returned NEWER_HEAD 4665fe25; read its task from Git without resetting. Those notes are older than the already-reconciled a77d5b2b status notes; do not replay phase 1.
- Resume 2026-12-12: reread Doing now/Next for all 12 named tasks. pc_assistant_ensure again failed with PermissionDenied; creating codex/takeover-1212 again failed to create its .git ref lock. Same-error-twice stop rule applies. Board could not fetch Git or read GitHub; no fresh PR/CI verdict.
- Reconciliation: Local branch claude/mice-ids-status-1212 at a77d5b2b has newer notes: phases 1a/1b/2a recorded merged in #405; phase 2b awaits the user decision and phase 3 needs an idle laptop. This is local historical evidence, not a fresh GitHub result. Read that task via git show before resuming; do not repeat phase 1.
- Takeover 2026-12-12: live board could not fetch (.git/FETCH_HEAD denied) or read GitHub (rate limit). Isolated worktree/branch creation also denied on .git/refs/heads/codex/takeover-1212.lock. No new PR/CI claim is possible.
- Local-only QC fails (not the rename): `check_health_fast` (timing, red on clean main on this PC); `check_visual_language` camera th/zh/ja (red on main); Help Thai in en/zh/ja appears only in worktrees under `E:\final_proj\mice` because the hub then finds the friend apps (All-Jao, Reconize) beside the repo and their Help quotes Thai game names; a worktree in TEMP or CI does not list them.
- Sweep scripts: `$TEMP/mice_ids/rename1a.py`, `rename1b.py` (idempotent: they skip alias lines and fallback reads). Re-run after each rebase on main.
- 970 tracked files mention mice; most are paths, `mice.css` (667) and history (patches/changelog).
- `shared/web/mice.js` is embedded in firmware by `firmware/tools/gen_tables.py` -> `firmware/src/web/WebUI.h` (MiceJs/MiceCss tables): editing it means regenerating WebUI.h.
- `main_python/main.py:3407` board probe already lowercases (`"mice" in ...lower()`): accepts MICE.
- Friend repos: only Photobooth `frontend/src/features/booth/BackToActivities.tsx:37` fetches `${hub}/mice.css`. Face_Regonize and All-Jao-Games use no mice globals.
- `firmware/src/core/PortWrite.h:39` `namespace mice`; `firmware/src/sim/MiceSim.*` `namespace micesim`; `firmware/src/core/WebPortal.cpp:1113` and `main_python/main.py:2139` `boundary=mice`.
- `tools/codex_dispatch.py`, `tools/gemini_dispatch.py`: agent project name "mice" (`--project` default).

## Done
- Resume 2026-12-12 (`gemini:ai-watch`): live board verified `origin/main` at `60763c54` (PR #448, status after PR #405 `4037993b` merged Phases 1a/1b/2a). Both Phase 2b and Phase 3 gates remain unopened. Released lease, set `Status: blocked`, cleared `Queue: auto` to stop resend loop. No code/hardware/friend-repo edits.
- Resume 2026-12-12: board showed live Codex lease through 03:54 +0700 at 571af636; check after fetch returned CONTINUE - your own lease at c70dc378. Advisor confirmed phase 2b still requires explicit change/don't-change and phase 3 requires coordinator confirmation laptop is free.
- Resume checkpoint: repeated startup and isolated-branch attempt, checked four unfinished tasks with --seen ba3eb89c; no source edit or test. WIP commit/push remains impossible.
- 2026-12-12 codex:ai-watch: read task, ran requested take command, preserved earlier evidence and existing done status; no code, hardware, friend-repo or training-job changes.
- Design and inventory (this file).
- Phase 1a PR #400 (branch claude/mice-ids-1210): code names -> MICE, alias lines, `check_mice_ids` (sabotage 2/2).
- Phase 1b PR #405 (branch claude/mice-keys-1210, stacked on 1a): browser keys -> MICE names, one-time copy in mice.js, fallback reads, `check_mice_keys` (sabotage 2/2). `--changed` 7960 passed, 5 failed, all also red on main or caused by this PC.

## Next
1. Wait for user decision: phase 2b change or don't change.
2. Wait for coordinator confirmation the laptop is free before phase 3; never touch the NUC or outside-repo paths before that gate.
3. Resume after the gate; do not repeat merged phases 1a/1b/2a.

## Blocked
- Phase 2b awaits user decision (change / don't change); coordinator supplied no answer in this turn.
- Phase 3 awaits coordinator confirmation that laptop is free.
- No source edits or tests run this resume. `pc_assistant_ensure.py` succeeded; the keep-running check is already on.
