# A missed finish time is challenged by another AI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:rules
ETA: 2026-12-27 16:30
Tier: hard
Kind: rules
Conversation: d3d82823
Lease-until: 2026-12-27 17:37 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 16:52 +0700
Branch: claude/eta-challenge-1227
Last commit: -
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

## Acceptance
- The checks above are green, and each new guard turned off makes its test fail.
- One real round: a throwaway task with a time that has passed gets one real answer from another AI, and no second one.

## File status
Baseline: 1dc0cabf

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| tools/limitwatch/late_challenge.py | finds missed times, asks one other AI once | new | check_late_challenge 26/0 | this checkpoint |
| tools/limitwatch/lease_dispatch.py | runs it each round, counts it as a job | changed | check_late_challenge | this checkpoint |
| main_python/ai_status.py | `eta_times()`, fields Left and ETA-why | changed | check_ai_report 30/0 | this checkpoint |
| config/handoff_fields.json, config/ai_agents.json | two fields, one prompt | changed | both checks | this checkpoint |
| tools/handoff.py | `eta` needs three parts; shows the answer | changed | check_ai_report | this checkpoint |
| tools/handoff_live.py, tools/ai_report.py | board and report show the two fields | changed | check_ai_report | this checkpoint |
| docs/ai_rules/workflow_plan_qc.md | Finish time rule | changed | built | this checkpoint |
| AGENTS.md, AI_RULES.md, CLAUDE.md, GEMINI.md, tools/shared_rules/checked.txt | generated | changed | build_ai_rules, share_rules confirm | this checkpoint |
| qc/checks/check_late_challenge.py, qc/checks/check_ai_report.py | tests | new, changed | 10 guards switched off, each fails | this checkpoint |
| docs/systems.json, docs/systems/, docs/changelog/, docs/CHANGELOG.md | registry, change log | generated | built | this checkpoint |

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
- `--changed` QC on 3a30aef2: 2558 passed, 1 failed: this plan needs a second review round (`plan_gate.py review`).

## Next
Paused 2026-12-27 15:35, the laptop restarts into Ubuntu. Nothing of review 2 is in the code yet. No PR yet.
1. `late_challenge.py`: read the task file again after the brief is built, right before the start; skip a ready open PR
   (`d._open_prs`, not `pr_needs_repair`); own handle and log name `@late/<task>` (`demo@late` is a valid task name).
2. `watcher.py` `has_active_work()`: a running challenge counts, so it is ended before AI Watch stops itself.
3. `answer_for()`: once the current time passed, only an answer about exactly that time.
4. `review_gate.py` `_reviewer()`: the challenge must not exclude `<task>-review` from the capacity count.
5. `check_handoff_live.py`: test the rendered LATE line with a stale answer; a test for each point above, switched off once.
6. `python tools/plan_gate.py review eta-challenge-1227`, `--changed` QC, PR, merge, then the real round.

## Blocked
- nothing
