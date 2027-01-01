# Notes match what Face_Regonize really has

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 12:47 +0700
Branch: claude/friend-notes
Last commit: -
Plan: -

## Goal
"แก้ แก้ readme แก้ comment แก้ให้ตามโค้ดให้หมด ... ลิซปัญหาที่จะเกิดแล้วแก้ไขปัญหาต่างๆ นั้นจนเสร็จไปเลยนะ" (user, 2027-01-01).

## Requirements and decisions
- 2027-01-01, thread: make comments and READMEs match the code; list the problems this causes and fix them.
- Friend repo is read only here: merging their feature branch needs the user's yes.

## Doing now
Why: comments and README must match Face_Regonize as it is (user 2027-01-01). Files and checks:
- `apps/faces/friend_api.py`, `qc/lib/fake_friend.py`: docstrings only; QC face checks still pass.
- `config/partners.json`: comments and testedWith; QC reads the file.
- `apps/faces/README.md`: what their main and branch offer; read from both branches.
- `docs/changelog/entries/2027-01-01-friend-notes.md`, `docs/CHANGELOG.md`: entry; check_changelog.

## File status
Baseline: origin/main c4f1c2c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/friend_api.py` | docstring | done | read their c847deb | this checkpoint |
| `config/partners.json` | comments, testedWith + c847deb | done | static read, not run live | this checkpoint |
| `qc/lib/fake_friend.py` | docstring | done | QC | this checkpoint |
| `apps/faces/README.md` | route status table | done | read both their branches | this checkpoint |
| `docs/changelog/entries/2027-01-01-friend-notes.md` `docs/CHANGELOG.md` | entry | done | check_changelog | this checkpoint |

## Facts found
- Their feature/visitor-codename (PRs 9, 10, 15 merged into it) is 43 commits ahead of and 15 behind their main. This PC runs their main.

## Done
- nothing merged yet

## Next
1. QC, PR with auto-merge, follow to merge.

## Blocked
- Merging their branch into their main: user decision.
