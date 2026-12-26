# Rules that are only text get a guard

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 15:52 +0700
Branch: claude/rules-enforce-1226
Last commit: ecbd0bda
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
| `docs/ai_rules/start_here.md`, `docs/ai_rules/brief_style.md` | three rules: root cause, cameras in tests, report every finding | `build_ai_rules.py` drift check |
| `tools/shared_rules/friend_rules.md`, `tools/shared_rules/prasan_AGENTS.md` | the same three rules for the other repos; `tools/shared_rules/checked.txt` holds the confirmed hash | `share_rules.py confirm` |
| `qc/checks/check_gemini_guard.py` | proves the above, on Linux and Windows command forms | broken on purpose, then fixed |

Next: merge origin/main, QC, PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | uncommitted |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/brief_style.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/start_here.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-26-rules-enforce-1226.md` | - | added | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `qc/checks/check_gemini_guard.py` | - | modified | not run | uncommitted |
| `tools/ai_brief.txt` | - | modified | not run | uncommitted |
| `tools/boot_probe.py` | - | modified | not run | uncommitted |
| `tools/gemini_guard.py` | - | modified | not run | uncommitted |
| `tools/installer/steps.py` | - | modified | not run | uncommitted |
| `tools/pc_assistant_ensure.py` | - | modified | not run | uncommitted |
| `tools/shared_rules/checked.txt` | - | modified | not run | uncommitted |
| `tools/shared_rules/friend_rules.md` | - | modified | not run | uncommitted |
| `tools/shared_rules/prasan_AGENTS.md` | - | modified | not run | uncommitted |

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
