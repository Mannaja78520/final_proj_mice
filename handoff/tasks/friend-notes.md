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
- `config/partners.json`: comments only (testedWith unchanged: c847deb not run live); QC reads the file.
- `apps/voice/face_link.py`, `qc/checks/check_voice_identify.py`: the same stale `persist=false` words; docstrings only.
- `apps/faces/README.md`: what their main and branch offer; read from both branches.
- `docs/changelog/entries/2027-01-01-friend-notes.md`, `docs/CHANGELOG.md`: entry; check_changelog.

## File status
Baseline: origin/main c4f1c2c1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/friend_api.py` | docstring | done | read their c847deb | this checkpoint |
| `config/partners.json` | comments | done | static read, not run live | this checkpoint |
| `qc/lib/fake_friend.py` | docstring | done | QC | this checkpoint |
| `apps/faces/README.md` | route status table | done | read both their branches | this checkpoint |
| `docs/changelog/entries/2027-01-01-friend-notes.md` `docs/CHANGELOG.md` | entry | done | check_changelog | this checkpoint |
| `apps/voice/face_link.py` `qc/checks/check_voice_identify.py` | docstrings | done | QC | this checkpoint |

## Facts found
- Their feature/visitor-codename (PRs 9, 10, 15 merged into it) is 43 commits ahead of and 15 behind their main. This PC runs their main.

## Done
- nothing merged yet

## Next
1. QC, PR with auto-merge, follow to merge.

## Blocked
- Merging their branch into their main: user decision.

## Plan review
Answer to round 1: all four points checked and done (two more files, fake_friend wording, c847deb taken out of testedWith).
- Round 1, claude: CHANGES
  - I found four problems with the plan:
  - 1. **Missed file:** `apps/voice/face_link.py:220` still says `persist=false` "was a local patch to their code, never theirs". That is now wrong. Their main has `persist` on `/upload` (see `Face_Regonize/backend/app/api/recognition.py:179,340`), and `partners.json:166` already says so.
  - 2. **Missed file:** `qc/checks/check_voice_identify.py:9` has the same wrong line: "a LOCAL PATCH to their code, never theirs".
  - 3. **Still wrong in `qc/lib/fake_friend.py:11-12`:** the plan edited this docstring but kept "their app today (nothing new)". Their main now has look and present.
  - 4. **`testedWith` is not a note:** adding `c847deb` changes what the Reconize screen says. `main_python/partner_version.py:82-88` will then show "the version MICE was tested with". But the plan's own comment says the code was "not run live", and the changelog says "notes only". Test `c847deb` live first, or leave `testedWith` as it was.
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: APPROVE
  - `testedWith` is still `["46e958b", "cca7b86"]`, and `config/partners.json:231` says why c847deb is not in it.
  - The new claims match their checkout, which is on `main`:
  - `persist` is at `recognition.py:179,340`, and `nodes.py:432` also has it.
  - `/api/look` is at `look.py:49`, and `/{node_id}/present` is at `nodes.py:399`.
  - `call_as` is in `look_service.py` and `presence_service.py`.
  - Their main has no `visitors` or `zones` routes.
  - So the `apps/faces/README.md:59-63` table is correct for main.
  - The only changes are docstrings, comments and the README. No code path or data changes, so nothing can be lost.
  - One small problem: the blank line at `handoff/tasks/friend-notes.md:41` splits the File status table. The `face_link.py` row then shows outside the table. Delete that blank line.
  - (a fresh chat of the writer's own AI: no other one was free)
