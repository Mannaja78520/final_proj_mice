# Rules that are only text get a guard

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: rules
Conversation:
Lease-until: 2026-12-27 02:37 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 01:52 +0700
Branch: claude/rules-enforce-1226
Last commit: a94b1d90
Plan: -

## Goal
The user asked (2026-12-26): are the rules complete, is there nothing to add, and why do the AIs still act clumsy. Find the rules that exist only as text and enforce the ones that can be.

## Requirements and decisions
- 2026-12-26, user, project thread: audit the rules, find what is missing.
- 2026-12-26, coordinator of that thread: add the root-cause rule, do the cheap enforcement fixes.
- 2026-12-24, user: no phone cameras in tests; the product still lists them.
- Plan (medium): 1 same guard for Claude and Codex, 2 camera rule in the guard and the boot probe, 3 three rules in docs/ai_rules and the shared rule files, 4 checks proven by breaking them, 5 fresh-chat review, merge, send to all repos.

## Doing now
The change grew past the short plan above, so the plan was written out per file on 2026-12-26 16:30, after the code (the check asked for it).

| File | Why | How it is checked |
| --- | --- | --- |
| `tools/gemini_guard.py` | one judge for Gemini, Claude and Codex; camera rule; installs its own line only | `check_gemini_guard` |
| `.claude/settings.json` | Claude in the repo runs the shared judge | `check_gemini_guard`, live refusal seen |
| `tools/pc_assistant_ensure.py`, `tools/installer/steps.py` | a new PC gets the guard without a hand step | `check_pc_assistant_ensure`; new-PC install not run |
| `tools/boot_probe.py` | the probe never opens a phone camera | `check_gemini_guard` |
| `tools/cam_day.py` | the camera day never asks a phone for a picture | `check_gemini_guard` |
| `config/install_text.json` | the installer says when the guard did not install | installer checks in `--changed` QC |
| `docs/ai_rules/start_here.md`, `docs/ai_rules/brief_style.md` | three rules: root cause, cameras in tests, report every finding | `build_ai_rules.py` drift check |
| `tools/shared_rules/friend_rules.md`, `tools/shared_rules/prasan_AGENTS.md` | the same three rules for the other repos; `tools/shared_rules/checked.txt` holds the confirmed hash | `share_rules.py confirm` |
| `qc/checks/check_gemini_guard.py` | proves the above, on Linux and Windows command forms | broken on purpose, then fixed |

Paused 2026-12-26 16:42: the user is moving the PC. The last commit is WIP.

Done in the WIP, not proven yet (`check_gemini_guard` ran over 2 minutes without an answer and was stopped; find out why first):
- a hook line keeps the python it already names (the updater and the PC assistant use different ones; a changed line drops Codex's trust)
- Stop goes through the installed copy (`stop` verb), so a missing repo cannot hold a chat open
- a clone called `final_proj_mice` counts as ours

Plan review round 1, answers to the rest:
- Stop in the folder above the repo does nothing there (not a git folder). Accepted: it works once the chat moves into a worktree.
- `remove`, uninstall: no removal of the Claude and Codex hooks. Auto mode refused that step; the user decides. A left-over line is harmless now.
- `status` does not show Claude and Codex yet: add it (read-only).
- (a) (b) (c) in review round 2 wait for the user. Codex runs none of these hooks until the user trusts them.

Next, in order: `PYTHONPATH=main_python python .local/t.py check_gemini_guard` (or the check through run_qc), `python tools/plan_gate.py review rules-enforce-1226 --by claude` (round 2 of 2), merge origin/main, `--changed` QC (last run 2815 passed, 1 failed: the plan check), PR with auto-merge, `python tools/share_rules.py run --now`, `python tools/gemini_guard.py install`, report to the user.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e174c922

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | 941abfa8 |
| `AGENTS.md` | - | modified | not run | 941abfa8 |
| `AI_RULES.md` | - | modified | not run | 941abfa8 |
| `CLAUDE.md` | - | modified | not run | 941abfa8 |
| `GEMINI.md` | - | modified | not run | 941abfa8 |
| `config/install_text.json` | - | modified | not run | 4ebc9968 |
| `docs/CHANGELOG.md` | - | modified | not run | 941abfa8 |
| `docs/ai_rules/brief_style.md` | - | modified | not run | 941abfa8 |
| `docs/ai_rules/start_here.md` | - | modified | not run | 941abfa8 |
| `docs/changelog/entries/2026-12-26-rules-enforce-1226.md` | - | added | not run | 84f22668 |
| `docs/systems/agents.md` | - | modified | not run | 941abfa8 |
| `docs/systems/app-camera.md` | - | modified | not run | 7f45f4e0 |
| `qc/checks/check_gemini_guard.py` | - | modified | not run | a94b1d90 |
| `tools/ai_brief.txt` | - | modified | not run | 941abfa8 |
| `tools/boot_probe.py` | - | modified | not run | 4ebc9968 |
| `tools/cam_day.py` | - | modified | not run | 4ebc9968 |
| `tools/gemini_guard.py` | - | modified | not run | a94b1d90 |
| `tools/installer/steps.py` | - | modified | not run | 4ebc9968 |
| `tools/pc_assistant_ensure.py` | - | modified | not run | 941abfa8 |
| `tools/shared_rules/checked.txt` | - | modified | not run | 941abfa8 |
| `tools/shared_rules/friend_rules.md` | - | modified | not run | 941abfa8 |
| `tools/shared_rules/prasan_AGENTS.md` | - | modified | not run | 941abfa8 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Project chats of Claude start in the folder above the repo. No Claude hook was set there, and Codex had no hooks file: only Gemini was really held by tools/gemini_guard.py.
- Codex skips a new hook until the user trusts it with /hooks. It has no "ask" answer.
- The guard judges typed commands. It cannot see a web page that asks the browser for its default camera.
- A heredoc that only quotes a forbidden command is refused too. Known, kept strict.
- ~/.codex/hooks.json covers every project of the user, so end_guard.py at Stop would also ask there for unpushed commits.

## Done
- Guard live for Claude on this PC (2026-12-26): a dry-run push to main and a text with a numbered camera open were both refused in a real chat.

## Next
1. Merge, then python tools/share_rules.py run --now.

## Requirements and decisions (after the merge)
- 2026-12-27 18:04, man, project chat: lift (b), pushes to the friends' repos were always allowed. Done on `claude/friend-push-1227`: plain push passes; rewriting or deleting a branch and merging there still ask.
- 1. above is done: PR 745 merged, rules sent to the 13 repos on 2026-12-27 (five wait for man's Merge click).

## Blocked
- Codex guard: the user has to trust it once with /hooks in Codex.

## Review round 1 (Codex, fresh chat, 2026-12-26 15:56): changes needed

Fixed: Linux run of the installed hook in the check, Claude's hook without Git Bash (PowerShell form), a hook group
that also holds somebody else's line, boot probe asking the hub for a phone and opening numbers without a name,
an output file named like a phone, loop variables longer than one letter.
Left, needs the user: (a) Codex's Stop hook also runs in the user's other projects; (b) Codex is refused a push to a
friend's repo although `docs/ai_rules/packs/friend_and_public.md` gives standing approval, and the answer depends on
how the path is written; (c) reading `core.hooksPath` is refused like changing it (older behaviour).

## Review round 2 (Codex, 2026-12-26 16:00)

Fixed: the probe's second driver (msmf has no names, so it is not opened any more), a `$` in the PowerShell path,
a list called range_files. Not fixed, too unlikely: an output file called video=iphone..., an unrelated hook that
names end_guard.py as its log file, a device name with the quotes in its middle. (a) (b) (c) wait for the user's choice.

## Plan review
- Round 1, gemini: CHANGES
  - `tools/gemini_guard.py:402` + `tools/end_guard.py:19-21`: `install_others` wires `end_guard.py` as `Stop` for chats opened above the repo (`E:/final_proj/MICE`), which is not a git repo, so `git -C cwd symbolic-ref` returns `""` and `Stop` silently never fires there; `qc/checks/check_gemini_guard.py:176-186` never executes `Stop`.
  - `tools/gemini_guard.py:488-496`: `install` adds Claude and Codex hooks plus `mice_gemini_guard.py`, but `remove` and `status` only handle Gemini, leaving Claude and Codex hooks orphaned with no CLI cleanup or status check.
  - `tools/installer/steps.py:1028` + `uninstall.ps1`: `Launchers.run` writes global `~/.codex/hooks.json` pointing to `sys.executable` and `<root>/MICE_system/tools/end_guard.py` without recording it in `c.manifest` or removing it in `uninstall.ps1`, leaving Codex broken globally after MICE uninstall.
  - `tools/gemini_guard.py:396,421`: `book_entry` embeds `Path(sys.executable)` and `install_book` compares raw bytes, so alternating `pc_assistant_ensure.py` (system `python`) and `Update MICE.bat` (`.local/venv/Scripts/python.exe`) rewrites `~/.codex/hooks.json` and revokes Codex `/hooks` trust.
  - `tools/gemini_guard.py:37,155` + `.claude/settings.json:28`: `OURS` (`final_proj[\\/]+mice|mice_system|\b[a-z]:[\\/]+mice\b`) does not match a plain clone of `final_proj_mice`, causing `.claude/settings.json`'s hook to return `{}` and skip all checks.
  - `handoff/tasks/rules-enforce-1226.md:40,95-99`: plan goes straight to merge/PR while open user-choice items (a) global Codex `Stop` writing `.git/end_guard_asked` and MICE `handoff.py` instructions in non-MICE repos and (b) Codex blocked on friend repos remain unresolved.
- Round 2, codex: CHANGES
  - [boot_probe.py:50](E:/final_proj/MICE/mice_system/.staging/rules-enforce-1226/tools/boot_probe.py:50) opens cameras by OpenCV index after listing names with FFmpeg. [QC:134](E:/final_proj/MICE/mice_system/.staging/rules-enforce-1226/qc/checks/check_gemini_guard.py:134) expects that forbidden behavior. Open by device name and assert the selected name with a mock.
  - [cam_day.py:27](E:/final_proj/MICE/mice_system/.staging/rules-enforce-1226/tools/cam_day.py:27) requests a snapshot from every listed camera, including phone cameras. Add this diagnostic to the plan and test that a mixed device list only triggers a capture from the named PC camera.
  - [gemini_guard.py:363](E:/final_proj/MICE/mice_system/.staging/rules-enforce-1226/tools/gemini_guard.py:363) reads and later replaces the whole settings file. A concurrent edit can be lost despite the atomic replace. Protect the read–modify–write and test an intervening edit.
  - [installer/steps.py:1060](E:/final_proj/MICE/mice_system/.staging/rules-enforce-1226/tools/installer/steps.py:1060) discards hook installation results. The installer can finish silently when settings are malformed and the guard never installs. Surface the failure and exercise that path in installer QC.

Plan decision: claude - 2026-12-27, both rounds are used. All four round 2 (codex) points are fixed: the probe opens cameras by name, the camera day skips phones, a settings file saved meanwhile is not overwritten, the installer warns. check_gemini_guard 163 checks, 0 failed.
