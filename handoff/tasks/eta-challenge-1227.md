# A missed finish time is challenged by another AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:rules
Left: plan review 2, QC, code review 3, merge, one real round
ETA-why: review 2 found seven real gaps; the PC restarted into Ubuntu 15:35-16:50
Late: missed 2026-12-27 16:30: review 2 found seven real gaps; the PC restarted into Ubuntu 15:35-16:50
ETA: 2026-12-27 17:45-18:05
Tier: hard
Kind: rules
Conversation: d3d82823
Lease-until: 2026-12-27 18:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 17:23 +0700
Branch: claude/eta-challenge-1227
Last commit: 2bae3004
Plan: -

## Goal
A finish time always says what is left, why, and one tight time. When that time passes and the work is not done,
AI Watch sends those three to another AI, which argues about them once. Today nothing reads a missed time but the board.

## Requirements and decisions
- 2026-12-27 14:18, user: a two hour range is far too wide.
- 2026-12-27 14:20, user: a finish time must say what still has to be fixed, why, and the expected time, so the
  challenger can be sent to the right thing when the time comes.
- 2026-12-27 14:22, user, yes to all three: add the missing part, after PR 748; make it run by itself; one challenge
  for each missed time, not more.
- Decided here: "tight" is 30 minutes from first to last clock time. How far away the time is does not matter, so a long
  training run is fine. `unknown` stays allowed (rule of 2026-12-25: say unknown rather than invent one).

## Doing now
1. `tools/handoff.py`: `eta <task> "<time>" --left "<what is left>" --why "<why it is left>"`. Both are needed for every
   time except `unknown`; each at least 10 characters. Refused: a range over 30 minutes, a time that is already past.
   When the old time has passed, `--why` is also kept in `Late:` as today. `renew`, `check` and `eta` print the answer of
   the challenger while it belongs to the current ETA, and only then.
2. `main_python/ai_status.py`: `eta_times()`, used by `eta_end()` (one parser, no second regex).
   `config/handoff_fields.json`: header fields `Left` and `ETA-why`. Old task files without them stay valid.
3. `tools/limitwatch/late_challenge.py` (new), called by `tools/limitwatch/lease_dispatch.py` at the end of
   `auto_dispatch()`, with the entries and quotas it already read. One small file per task,
   `.local/ai_watch/challenges/<task>.json`, holds the last time seen, what waits, what runs and the answer. It
   - keeps the last ETA, Left and ETA-why it saw, so a time that was replaced before the next pass is still challenged;
   - takes a task whose ETA passed at most 24 hours ago and whose lease is live or whose AI Watch job runs; never one that
     is done, paused, blocked, unsure, waits for anything (`Waiting-for`, quota, merge); reads the file again right before
     the start;
   - runs one challenge at a time, with the reviewer choice of `review_gate.py` (another vendor first, else the strongest in
     a fresh chat), `_launch(..., section="review")` (read only), 20 minutes, counted in `has_capacity()` and `hold_round()`;
   - saves the try before the start, so a crash does not start the same one twice; two tries, then it gives up with an event;
   - gives a short brief: the three fields, earlier misses, `## Tried`, last commits, changed files, and where to read more;
   - never writes the task file: the owner is writing it at the same time.
   - `tools/limitwatch/watcher.py`: AI Watch does not stop itself while a challenge runs. `tools/limitwatch/review_gate.py`:
     the reviewer choice takes the name to leave out of the capacity count; a challenge leaves out none.
4. `config/ai_agents.json`: prompt `late_challenge`. `tools/handoff_live.py`: the board shows Left and ETA-why with
   the time, and the LATE line says when an answer is there and shows the new command. `tools/ai_report.py`: the same two.
5. `docs/ai_rules/workflow_plan_qc.md`: the Finish time rule gets the three parts, the 30 minutes and the challenge; then
   `tools/build_ai_rules.py` (`AGENTS.md`, `AI_RULES.md`, `CLAUDE.md`, `GEMINI.md`) and `tools/shared_rules/checked.txt`.
6. `qc/checks/check_late_challenge.py` (new) and `qc/checks/check_ai_report.py`: a missing part, a wide range and a past
   time are refused; one challenge for each missed time; a new missed time gives a new one; done, waiting, unleased and
   old tasks give none; a provider that is OFF is not used; a failed start goes to another AI and stops after two; the
   answer is shown to the owner until a new time is written; the task file is not touched.

Limits, said openly: AI Watch must be running on this PC. A chat sees the answer when it runs `renew`, `check`, `eta` or
`board`; no script can push it into a running chat. A time said only in a chat, never written with `eta`, is not seen.

## Plan review
- Round 1, codex: CHANGES. Eight points: a replaced time lost its reason, no owner check in `eta`, no fresh read before the
  start, waiting tasks not all skipped, capacity, a crash could start it twice, board without the new fields, long prompt.
Plan decision: seven taken (step 3 and 4 above). Not taken: an owner check in `eta`. Every other header command has none
  either, `check` and `claim` guard the owner, and the user did not ask for it.
- Round 2, codex: CHANGES
  - A first miss disappears if the owner updates the ETA before AI Watch first sees it. Save the old ETA, Left, and ETA-why when `eta` replaces it. The existing test primes `seen` first. [late_challenge.py](tools/limitwatch/late_challenge.py#L123)
  - A live task with only a remote branch sends the reviewer to the main checkout. Give the reviewer the task branch’s files so it can verify the right code. [late_challenge.py](tools/limitwatch/late_challenge.py#L159)
  - `handoff split` leaves the parent’s lease live while it waits for `After` dependencies. Reuse `deps_met()` so the challenger skips that parent. [handoff.py](tools/handoff.py#L952) · [late_challenge.py](tools/limitwatch/late_challenge.py#L109)
  - After one reviewer fails, the miss silently expires if no second reviewer becomes available. Record that outcome when the pending miss expires and test it with one eligible reviewer. [late_challenge.py](tools/limitwatch/late_challenge.py#L137)
  - The board hides the answer once the owner follows the rule and sets a new ETA. Show the latest applicable answer on the working row, and include the required `--agent` in the suggested `check` command. [handoff_live.py](tools/handoff_live.py#L754) · [handoff.py](tools/handoff.py#L519)
  - The ETA parser accepts a newline before the range dash, and `eta` writes it verbatim, breaking the task header. Reject line breaks before writing and test that the file stays intact. [ai_status.py](main_python/ai_status.py#L37) · [handoff.py](tools/handoff.py#L206)
Plan decision: all six taken, the second in a smaller form. What was left at the missed time is kept in `Late:`; a task
  without a worktree on this PC is not challenged here (the AI Watch of the PC that has its files does it); a split parent
  that waits for its parts is skipped; a miss nobody could answer ends with an event; the board still shows the answer after
  a new time; a line break in the time is removed.

## Acceptance
- The checks above are green, and each new guard turned off makes its test fail.
- One real round: a throwaway task with a time that has passed gets one real answer from another AI, and no second one.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 80f3e7c4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | eb46dd6c |
| `AI_RULES.md` | - | modified | not run | eb46dd6c |
| `CLAUDE.md` | - | modified | not run | eb46dd6c |
| `GEMINI.md` | - | modified | not run | eb46dd6c |
| `config/ai_agents.json` | - | modified | not run | eb46dd6c |
| `config/handoff_fields.json` | - | modified | not run | eb46dd6c |
| `docs/CHANGELOG.md` | - | modified | not run | eb46dd6c |
| `docs/ai_rules/workflow_plan_qc.md` | Finish time rule | modified | built | eb46dd6c |
| `docs/changelog/entries/2026-12-27-eta-challenge.md` | - | added | not run | eb46dd6c |
| `docs/systems.json` | - | modified | not run | eb46dd6c |
| `docs/systems/agents.md` | - | modified | not run | eb46dd6c |
| `docs/systems/ai-watch.md` | - | modified | not run | eb46dd6c |
| `docs/systems/installer.md` | - | modified | not run | eb46dd6c |
| `docs/systems/motion-smooth.md` | - | modified | not run | eb46dd6c |
| `docs/systems/qc.md` | - | modified | not run | eb46dd6c |
| `main_python/ai_status.py` | `eta_times()`, fields Left and ETA-why | modified | check_ai_report 30/0 | eb46dd6c |
| `qc/checks/check_ai_dispatch.py` | - | modified | not run | 3a30aef2 |
| `qc/checks/check_ai_report.py` | - | modified | not run | uncommitted |
| `qc/checks/check_handoff_live.py` | - | modified | not run | uncommitted |
| `qc/checks/check_late_challenge.py` | - | added | not run | uncommitted |
| `tools/ai_report.py` | - | modified | not run | eb46dd6c |
| `tools/handoff.py` | `eta` needs three parts; shows the answer | modified | check_ai_report | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/late_challenge.py` | finds missed times, asks one other AI once | added | check_late_challenge 26/0 | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | runs it each round, counts it as a job | modified | check_late_challenge | a5b2553b |
| `tools/limitwatch/review_gate.py` | - | modified | not run | a5b2553b |
| `tools/limitwatch/watcher.py` | - | modified | not run | a5b2553b |
| `tools/shared_rules/checked.txt` | - | modified | not run | eb46dd6c |

## Facts found
- `tools/limitwatch/review_gate.py` picks a reviewer, starts it read only and reads its answer; the pattern to follow.
- `tools/limitwatch/lease_dispatch.py` `has_capacity()` counts jobs and reviews; a challenge must be counted there too.

## Done
- 15:14 code and tests written. Ten guards switched off one at a time: each made its test fail.
- Code review 1, codex on eb46dd6c: CHANGES, eight points. Taken: a task that waits for a person, a task file removed
  before the start, the board showing an older answer, ending a hung challenger while GitHub is away, a handle name a task
  could have, the test clock on a UTC runner. Not taken, with reason:
  - every replaced time in its own queue: the newest miss is asked and its brief lists the earlier ones with their reasons;
    the user wants few challenges, not a backlog of old ones;
  - the moment between start and saving the process id: every AI Watch job has it, it is milliseconds, the challenger only
    reads, and the next pass waits 20 minutes before a second try.

- Code review 2, codex on 3a30aef2: CHANGES, nine points (two repeat what was argued above: own queue, start moment).
  The other seven are in the code: fresh read after the brief, a ready open pull request is left alone, handle
  `@late/<task>`, AI Watch waits for a running challenge, an older answer is not shown for a new miss, no wrong
  capacity exclusion, a test of the board line. Each switched off once: its test fails.
- Code review 3, codex on a5b2553b: CHANGES, five points, all in the code: a miss AI Watch never saw, a pull request found
  by the branch of the task, an owner out of quota, an answer cut off while AI Watch started again, a task without files here.

## Next
1. `--changed` QC, PR, merge.
2. The real round: a throwaway task with a time that passed gets one real answer, and no second one.

## Blocked
- nothing
