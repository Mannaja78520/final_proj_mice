# Customer show mode on the NUC + real all-app test

Owner:
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: <doing | done (done counts only when the Last commit is on origin)>
Updated: 2026-12-03 21:51 +0700
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
<the user's ask, in their words if possible>

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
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

## 2026-12-03 state (claude, NUC thread)
- Done (commit efdcc46c + follow-up): customer show mode on PR 353's /guest/ (main_python/show_mode.py, guest page th/en/zh/ja, /admin), STT retry fix, tools/cam_day.py, face autotest picks the fastest device pair.
- QC: extensions/stt_openvino/changelog/language/visual_language/systems 661 passed 0 failed; sabotage 3/3 caught. Full QC not run.
- Facts: NUC face verdict det=GPU rec=NPU; Thai STT verdict GPU beam 5; Face_Regonize main has NO OpenVINO hook, so Reconize still runs on CPU.
## Next
1. Open PR; after the laptop's web-fix thread lands, merge main and re-test every app x entry route on the NUC.
