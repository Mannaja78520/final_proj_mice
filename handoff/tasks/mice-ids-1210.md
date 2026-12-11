# Rename mice identifiers to MICE (code, protocol, folders) with backward compatibility

Owner: gemini
Queue-reason: Session .git read-only: required task branch, WIP commit and push unavailable; no source changes.
Queue: auto
Conversation: 900ed01c-11c6-4ee0-a606-1dc5ccc1ca1f
Lease-until: 2026-12-12 05:20 +0700
Status: doing
Updated: 2026-12-12 04:35 +0700
Branch: claude/mice-ids-1210
Last commit: 571af636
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
Takeover read and requested take completed. Source work paused: session permissions make .git read-only; required task branches, WIP commits and pushes cannot be created.
Stopped under the same-error-twice rule; yielding the unfinished task with the permission blocker and next step recorded. No implementation or verification claimed.

## File status
Baseline: c2da1d39 (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/mice-ids-1210.md` | Owner and takeover reconciliation | done locally | not run; metadata only | uncommitted |

## Facts found
- 2026-12-12 04:33 +0700 codex:ai-watch takeover: startup scheduled-task creation denied; live board fetch denied on .git/FETCH_HEAD and GitHub rate-limited, so PR/CI unverified. Requested take ran for all 15 tasks; eight existing done statuses preserved. Session policy restricts .git to reads: no task branch/WIP commit/push possible. No source/test/hardware/outside-repo or training-process changes. Yield at the recorded blocker; next step requires writable Git metadata.
- 2026-12-12 04:18 +0700 resume: reread Doing now/Next for all 15 requested tasks; all seven unfinished resume checks returned CLAIM. Startup scheduled-task creation denied again. Live board could not fetch Git or read GitHub; PR/CI unknown. Session still restricts .git to read access; required branch/WIP/push unavailable. Existing yield retained; no source/test/hardware/outside-repo or training-process action. Read newer claude/mice-ids-status-1212 task: phase 2b explicitly waits for user choice (recommended keep filenames/URLs); phase 3 requires coordinator clearance and outside-repo changes prohibited by current scope.
- 2026-12-12 04:10 +0700 takeover: ran requested take as codex:ai-watch. Live board could not fetch Git (FETCH_HEAD denied) or read GitHub (rate limit); PR/CI unknown. Session policy makes .git read-only, so task branches/WIP/push remain blocked. Startup scheduled-task creation denied. Preserved existing edits; no source/test/hardware/outside-repo changes or training-process action.
- Live board 2026-12-12 02:59 +0700: fetch denied on .git/FETCH_HEAD; GitHub rate-limited, so PR/CI unknown. Startup scheduled-task creation failed with PermissionDenied. Session permission policy allows only reading .git; do not repeat blocked Git writes.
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
- This takeover: ran startup helper, read HANDOFF and all 15 tasks, ran live board and take for every named task. Preserved eight existing done statuses and all prior edits. No source edits, tests, training stops or outside-repo edits.
- Resume checkpoint: repeated startup and isolated-branch attempt, checked four unfinished tasks with --seen ba3eb89c; no source edit or test. WIP commit/push remains impossible.
- 2026-12-12 codex:ai-watch: read task, ran requested take command, preserved earlier evidence and existing done status; no code, hardware, friend-repo or training-job changes.
- Design and inventory (this file).
- Phase 1a PR #400 (branch claude/mice-ids-1210): code names -> MICE, alias lines, `check_mice_ids` (sabotage 2/2).
- Phase 1b PR #405 (branch claude/mice-keys-1210, stacked on 1a): browser keys -> MICE names, one-time copy in mice.js, fallback reads, `check_mice_keys` (sabotage 2/2). `--changed` 7960 passed, 5 failed, all also red on main or caused by this PC.

## Next
- Resume scoped unfinished work in a session permitting Git metadata writes. First reconcile remote heads and existing edits, then create the task branch/worktree and commit handoff changes. Retain existing done statuses and all lab/user gates.
- After yield: use a session with writable Git metadata, make the required in-repo task branch/worktree, and commit these uncommitted handoff updates before source work. Keep every robot/user-decision gate and do not edit outside this repo.
- Takeover gate: first restore normal Git write access, create an in-repo task worktree, reconcile current branch/remote state, then continue the scoped steps below. WIP commit/push could not be made in this restricted session.
1. Read the newer task at claude/mice-ids-status-1212 (a77d5b2b); its recorded phase 1a/1b/2a completion supersedes this older plan.
2. Phase 2b is parked pending the user decision recorded there. Preserve compatibility.
3. Outside-repo path/config changes are prohibited by the latest takeover instruction.
4. Phase 3: folder case rename on the laptop when the board shows no live lease and the coordinator says the laptop is free.

## Blocked
- Current session: Git metadata is read-only by permission policy; no branch, WIP commit or push possible. Startup helper also lacks scheduled-task permission. No pushed lease acquired.
- Session: .git is read-only; no branch, commit or push. pc_assistant_ensure.py failed creating its scheduled task (PermissionDenied). The last instruction "40 s wait before send in C" has no identified file/script; clarification requested. No live lease acquired.
- Phase 1a WIP: `--changed` QC 7293 passed, 9 failed (qc/last_run.log): conversation scenarios, gacha empty log, usability_apps.js, first list language, board page shared wording (x2), system map, health snapshot. Likely old names inside firmware WebUI.h tests / systems headers. Fix before auto-merge label.
- Phase 3 waits on: robot lab thread and app-split thread working on the laptop now.
