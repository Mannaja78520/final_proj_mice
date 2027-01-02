# Local model writes the missing web page tests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini:ai-watch
Queue: auto
ETA: 2027-01-02 15:30
Left: four test jobs, reading them, QC and the pull request
ETA-why: one job took 5 to 10 minutes, and the card is shared
Tier: normal
Kind: project
Conversation: auto-20270102145327
Lease-until: 2027-01-02 15:38 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 14:53 +0700
Branch: claude/muse-web-cases
Last commit: -
Plan: -

## Goal
User 2027-01-02: "ทุกงานเลยให้มันเขียนตรวจเองด้วยก็ได้แล้วก็ทำๆๆๆ", and a cloud AI reads the diff before it lands. The local model writes the web page tests that are still missing.

## Facts found
- Muse's reading job `cases-covered` said NONE for 24 of 24 cases. Wrong: 30 is in check_no_webgl, 32 in check_studio_bad_number, 34 in check_studio_library_audio:69, 24 in check_dialog_escape. Do not use it to search a whole folder.
- Jobs: `D:/local-ai/web_cases.py` (4 jobs, one after another, log `D:/local-ai/web_cases.log`), worktree `.staging/muse-web-cases`. Judge `D:/local-ai/judge_break.py`: green on the product and red after the product is broken on purpose.

## Next
1. Read the diff of each job, drop weak ones, full changed QC, one draft PR, a cloud AI reads it.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Objections
<before any code: what is wrong, unclear or missing in the ask, and what you checked, with a `file`, `command` or PR #>

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
