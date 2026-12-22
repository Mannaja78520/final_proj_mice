# Faces page: sign-up QR and Sheet backup switch

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: 14ecdf09-8c40-4dfa-9bfc-288a5b5fff9a
Lease-until: 2026-12-23 05:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 04:41 +0700
Branch: claude/faces-enroll-ui
Last commit: -
Plan: -

## Goal
Guests can sign up their face from a QR on the Reconize (faces) page, and staff can turn the Google Sheet backup on or off without editing a file. User (2026-12-21, thread): fix everything so it can be used.

## Requirements and decisions
- Tier: normal. Role: implementer.
- 2026-12-23 (agent choice, reversible): the Sheet URL and secret are saved per PC in `.local/` (gitignored), never in `config/faces.json` (public repo). Only https://script.google.com/ addresses are accepted. Saving needs the hub login. Reading never returns the secret or the address.
- Acceptance: faces page shows a QR and link with this PC's LAN address; switch saves, survives a restart and controls the backup; four-language words; QC --changed green; checked headless at 360/768/1440.
- File ownership: apps/faces/{index.html,enroll.py,service.py,lang,help}, main_python/{hub_api_faces.py,hub_auth.py}, qc/checks/check_face_enroll.py.

## Doing now
Add enroll link and backup routes (hub -> watcher, one writer), the page tab, words, test.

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
