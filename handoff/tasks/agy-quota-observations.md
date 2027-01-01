# Record separate Claude-through-AGY quota observations

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
ETA: unknown
Left: Verify live Gemini deployment before AGY history, native Claude guards, replay, QC and draft review
ETA-why: PR 767 merged, AI Watch still runs a6498ed5. Other sessions own three conflicting paths in main.
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270101120657
Lease-until: 2027-01-01 12:51 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:06 +0700
After: gemini-quota-calibration
Branch: claude/agy-quota-observations
Last commit: 3cf0daaf
Plan: A53-5

## Goal
Keep durable local quota observations for the Claude and GPT models pool served by AGY and correct the demonstrated native Claude counter discontinuity. Also preserve native Claude reset timestamps from current CLI output. These changes share the calibration contract: pair observations only inside a known pool and reset window with a continuous counter.

## Requirements and decisions
- User chat, 2026-12-31: verify Claude, Codex and Gemini while the live observation opportunity exists. The calibration incident remains top priority. Start this follow-up only after verified delivery of gemini-quota-calibration.
- Use existing authorized quota reads. Record provider and pool, source observation timestamp, window, reset and remaining quota. Preserve history, avoid stale duplicates, keep telemetry local, and do not fabricate tokens or reuse Gemini calibration for Claude through AGY.
- Codex is a verification control. Do not change its production forecast absent a proven defect. For native Claude bring over only the proven discontinuity guard from the merged calibration if still missing. Keep sampling a separate concern from introducing a new scheduler estimate.
- User dispatch 2026-12-31: hard tier. Keep implementation PR a draft with auto-merge for independent AI Watch review. The live deployment requirement still applies even when the queue accepts Git merge evidence.

## Plan
1. Check the merged Gemini task and existing quota history format. Verify that AGY already reads both groups from one response, and that Claude AGY observations do not currently reach history.
2. Reuse the existing quota collection path for an observation-only row or an existing equivalent schema that does not train a fit. Test a mixed-pool fixture and repeated cached observation, verify no ordinary Claude or Codex state changes and no paid AI inference calls.
3. For native Claude, parse modern and legacy /usage reset formats and test explicit year, year boundary, timezone, intervening elapsed text and absent reset. Keep a genuine unknown reset explicit; do not pair Claude observations across an unverified boundary. Reproduce a fall in the token counter in an unchanged reset window and verify no slope is fit across the fall, including a drop below minimum quota delta. Compare before/after on the fixed local corpus and preserve Claude promo semantics.
4. Compare output with the concurrent live sample in the main checkout's ignored .local/ai_watch/gemini-quota-pool-observations.jsonl. Preserve the existing corpus. Build changelog, run changed QC and required mutation proof, then follow GitHub through merge.

## Facts found
- Existing quota_history held 2,004 Claude CLI and 3,199 Gemini snapshots at inspection, zero Claude-through-AGY snapshots despite seven worker usage rows. The temporary direct AGY sampler captures both separate pools now.
- Claude CLI strict historical replay matched one weekly observation from 13 timed rounds (0.745 forecast vs 1.0 observed) and no 5h brackets. Candidate Gemini patch preserves the Claude CLI fit on all 200 in-memory snapshot points; Claude AGY still has no fit. Local replay metadata is in .local/ai_watch/gemini-quota-replay/.
- Codex scan of 200 recent rollouts found 4,936 numeric samples per window, all main pool and expected window length. Seven matched rounds had median absolute error 4.11 points (5h) and 4.32 points (week); this alone does not identify an implementation bug.

- Native Claude confirmed same-class continuity issue: 8 counter decreases in 200 snapshots, five with 5h quota use rising before reset. Dec 31 18:41–18:43 +0700 fell 2,208,376 tokens while 5h usage rose by 4 points. In-memory guard isolation changed 5h token rate from 1,943,602 to 1,861,340 per %-point and weekly from 10,619,547 to 18,963,606 on the identical live snapshot set. No causal on-queue result yet; replay on same inputs before dispatch changes. Expected code overlap with Gemini patch requires the merge dependency.

- Native Claude reset parsing is also reproduced against real current output (Dec 31 19:xx +0700): the CLI emits "Current session: 42% used · 1h 3m of 5h · resets Dec 31, 11:30pm (Asia/Bangkok)" and "Current week (all models): 13% used · day 2 of 7 · resets Jan 5, 2027, 8pm (Asia/Bangkok)". The unmodified QuotaReader returned ok with 58%/87% left but both reset_at values None. The existing regex expects a single delimiter immediately followed by resets and no explicit year. Add real-format fixtures, preserve legacy behavior, and compare parsing outcomes. Do not reconstruct historical reset times that were never recorded.

- 23:54-23:58 +0700, Codex auto-20261231235232. Lease CONTINUE, fetched branch d1962d87 matches origin and contains fef0b2f9. All 11 checks on #767 passed. #776 is a record-only PR. Shared main a6498ed5 lacks the marker in tools/limitwatch/calibration.py. AI Watch PID 11404 started 22:53 there, and its 23:53 calibration.json has no gemini_basis. No live delivery evidence.
- Three paths collide with a pull: modified docs/PLAN.html and docs/plan_state.js, untracked handoff/tasks/gemini-quota-calibration.md. The dependency got a separate Gemini lease at 23:56. No changes to those files in main, no restart. tools/limitwatch/lease_dispatch.py:938 checks Git delivery, which does not verify the running process. Repeated claims cannot clear this gate.
- Skills used for triage: mice-debugging, mice-contract-check, mice-verification and token-thrift. Generated AI rules match. Literal JS comparison missed the escaped dash. A53-5 matches decoded plan state exactly. Implementation, replay and mutation tests deferred until delivery.

- 2027-01-01 00:04 +0700: added the missing plan changelog. Changed QC on 3cf0daaf passed 259/259 in 49.7s (qc/last_run.log). Eight generated web files matched HEAD byte for byte. Excluded QC running stamps. The live 00:03:36 calibration.json still lacks gemini_basis and main is still a6498ed5. Automatic failure tracking raised the tier to architect. No implementation PR yet.

## Blocked
- Codex auto-20261231235232, claude/agy-quota-observations at 3cf0daaf. Runtime prerequisite pending. A53-5 and handoff only. No shared main checkout edits or service restart under this lease.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/agy-quota-observations.md | Requirements, evidence and delivery blocker | recorded | PR #767 checks and runtime comparison | this checkpoint |
| docs/PLAN.html | A53-5 dependency and next step | recorded | A53-5 matches published state | 2d9c6232 |
| docs/plan_state.js | Publish A53-5 | recorded | A53-5 matches published state | 2d9c6232 |
| docs/changelog/entries/2027-01-01-agy-quota-observations.md | A53-5 prerequisite | recorded | changelog.py check passed | 3cf0daaf |
| docs/CHANGELOG.md | Generated entry | recorded | changelog.py check passed | 3cf0daaf |

## Next
- 2027-01-01 production prerequisite satisfied: watcher restarted on 42fe4fab, containing #767 and #784; live calibration.json records gemini-pool-v1. Begin native reset parsing, counter continuity, and observation-only AGY history. User says AGY Claude is a small backup pool; do not spend paid calls just to calibrate it.
1. Wait for the gemini-quota-calibration owner to reconcile the three main paths, update main safely, restart AI Watch and verify a new calibration.json with gemini_basis = gemini-pool-v1. Confirm the running checkout includes #767 and inspect the first Gemini dispatch. A merged PR or a new lease alone is insufficient.
2. After verification, resume A53-5 on this branch, confirm lease and review the plan before code. Check pool history producers, then run the fixtures, fixed replay, mutation proof and changed QC above. AI Watch handles draft review and readiness.

## Tried
- Tried 2027-01-01 00:01:48 codex (hard): Checked A53-5 plan and handoff without a changelog at 2d9c6232 - failed: Changed QC 258 passed, 1 failed in 101.0s. check_changelog counts docs/plan_state.js as code. Add an entry describing only the deployment prerequisite.
