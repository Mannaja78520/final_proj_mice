# Voice page waits 10 s for the face app that is off

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation: 49d1bb94-f304-4329-be0f-cda5fd6d108e
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-31 22:54 +0700
Branch: claude/voice-camera-wait-1231
Last commit: -
Plan: -

## Goal
Owner (2026-12-31, project thread): make our apps fast as well as pretty. Measured: the Voice page's camera question took 9.75 s with the face app off.

## Requirements and decisions
- 2026-12-31 owner: only our own apps; fast and easy to edit (project thread).

## Doing now
apps/voice/face_link.py: test whether a loopback app listens (0.3 s) before asking it. Check: qc/checks/check_voice_view.py.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/face_link.py` | fast check before asking local apps | pending | voice checks pass | uncommitted |
| `qc/checks/check_voice_view.py` | test for the fast check | pending | pass | uncommitted |
| `docs/changelog/entries/2026-12-31-voice-camera-wait.md` | change log | pending | check_changelog | uncommitted |
| `docs/CHANGELOG.md` | generated | pending | check_changelog | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- A refused connect to a closed localhost port takes about 2 s on this Windows.


## Done
- Camera question 9.75 s -> 1.3 s with face app and watcher off (in-process timing, 2 runs each).


## Next
1. Merge the PR.


## Blocked
- nothing


## Status check
- 2027-01-01 00:02 +0700 (claude): Step: PR 773 (commit 6e74ca8c) is open, but GitHub marks it DIRTY, so it has a merge conflict with main and auto-merge is blocked. Blocker: that conflict, which I have not resolved yet. / Pushed: yes, the branch matches origin, so 6e74ca8c 
- 2026-12-31 23:46 +0700 (claude): Step: PR 773 (commit 6e74ca8c, "voice: do not wait for a face app that is switched off") is open, but GitHub reports it DIRTY (merge conflict with main), so auto-merge is blocked. Blocker: the conflict. I have not resolved it yet. / Pushed:
- 2026-12-31 23:30 +0700 (claude): Step: PR 773 (voice wait fix, commit 6e74ca8c) is open and pushed, but GitHub marks it DIRTY, so it has a merge conflict with main and will not auto-merge. Blocker: I have not resolved that conflict yet; I need to merge or rebase onto curre
- 2026-12-31 22:55 +0700 (claude): Step: PR #773 checks all pass, but GitHub reports merge state DIRTY, so auto-merge cannot run. Blocker: a merge conflict with main, which I have not resolved yet. / Last commit `6e74ca8c` is pushed to `origin/claude/voice-camera-wait-1231`.
- 2026-12-31 20:18 +0700 (claude): Step: PR #768 is open with auto-merge; CI is mostly green (quick-qc, linux 5–8, windows pass; linux 1–4 still pending). No blocker. / Last commit `6e74ca8c` is pushed to origin; the branch matches origin with nothing left to push.
- 2026-12-31 20:02 +0700 (claude): status query failed: Command '['claude', '--resume', '49d1bb94-f304-4329-be0f-cda5fd6d108e', '-p', '--model', 'haiku', 'Status check on voice-camera-wait: what step are you on, any blocker, and is your last commit pushed? Reply in 2 short l
