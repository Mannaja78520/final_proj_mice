# Per-category rules, triage before work, burn-rate handoff, dynamic parallel

Owner:
Conversation: 
Lease-until: 
Last commit: 050fb5c6
Plan: 
Baseline: 
Status: doing
Updated: 2026-12-11 01:23 +0700
Branch: claude/triage-router-1210

## Goal
User 2026-12-10: save tokens by reading only the rules a job needs; classify a request cheaply first and send it to
the right tier; hand work over by how fast quota burns, not a fixed percent; run more jobs together when they are
light and one when heavy; every AI may argue back when an instruction is weak or risky.
Starts after handoff/tasks/ai-failover-1210.md is merged.

## Work
1. Split the shared rules: a small always-on core (board first, safety, guard never bypassed, no needless questions)
   plus one part per category from docs/ai_rules and docs/systems. Safety rules are never category-gated.
2. Classify with words and file paths first (tools/systems.py already maps files); ask the cheapest tier only when
   unsure or when dispatching; escalate to a stronger tier when the cheap one is not sure.
3. Handoff trigger: time-to-empty = quota left / burn rate against the task size, 5 h and weekly windows separately
   (5 h: wait for reset or hand over short jobs; weekly: move the work), keep a 3-5% reserve to save work.
4. Parallel jobs: start low, raise while jobs burn little, drop to one when heavy; still one heavy QC at a time and
   never two writers on the same files.
5. Add the rule "argue once with the reason and a better way, then follow the user's decision" (user ordered it).
6. Measure tokens before and after on past tasks (max 3 rounds, stop if the gain is under 2%), record in
   docs/experiments/experiment-records.md.

User 2026-12-10, agreed additions:
- Item 3 also uses time to reset: a window that resets soon = park the work and take it back after the reset; move it
  only when the reset is far or the weekly window is empty. Give short jobs to an AI whose quota is about to expire
  unused. WIP commit per step, so a parked job loses nothing.
- Item 2 works like HR in a company: triage picks the category; the worker may send the task back with a reason
  (a re-route command), once; a second miss goes to a stronger AI. The board logs each re-route.

Later, plan and cost first (user 2026-12-10 asked what is possible):
- every repo gets a short entry file with the read order: board, core rules, department rules;
- one page in the ai-status app: who is free, quota and reset, send a task, read the reply, a connect button that runs
  the vendor's own CLI login. No own chat app, no driving a vendor's web chat with the user's subscription;
- test a machine move: pushed git holds code, rules, tasks and shared memory; logins and local settings do not move.

User 2026-12-11, do these first (right after ai-failover merges):
- Session start prints the short core rules and the brief board by itself (hooks and dispatch prompts of every AI),
  plus a 3-line check before answering: rules read, running work checked, disagree if wrong. Add `board --brief`.
- Session hygiene (watcher and rules): a long session or an off-topic question gets a NEW session with only the task
  file and Facts found; never close a session with a live process or lease (unsure = still running); the new
  side session is read-only while the job runs. Thresholds in config.
- Live quota on the board and the chat page: first measure whether each usage read costs quota, then pick the interval.
- Chat page: CLI chats do not show in Antigravity's app (proven), so history stays in our own private folder.

## Next
- Code writes what has a fixed rule (user 2026-12-11): header fields, status, times, branch, commit, PR, quota, model
  name come from hooks, wrappers and the watcher; AI writes only Doing now / Next / Facts and judgements. A daily check
  on the PC that header and board formats, model names, status values and usage-reader output still parse; a broken
  reader is marked on the board, not used for dispatch, alerted once. Version the header and board schema.

- Quota snapshots (user 2026-12-11): dispatch wrappers and session hooks (not the AI's memory) write time, percent and
  reset time at the start and end of each job. The reset time is the window id; never subtract across windows, split at
  the reset. Long gaps give totals only. Other PCs record the same way after a pull.

- External usage (user 2026-12-11): the watcher logs time and percent; compare with local tokens in credits. Percent
  moving with no local use = outside use for sure; with local use, count it only above 3% and above the error range.
  Show it per AI on the board, take it out of the remaining quota, calibrate only on windows without it. Add to the
  ai-calibration task when its first step is done.

- Calibrate tokens per 1% per AI and window from usage pairs (Codex done, see experiment records 2026-12-11); store
  in config with the error range; scheduler plans in tokens with a safety margin.

- Scheduler (user 2026-12-11), plain code, no AI calls: rank AIs by quota that would expire at reset, give queued work
  of the right tier that is expected to finish in time, charge a switch cost (re-reading, conflict risk). Never invent
  work to burn quota. Log success and cost per job; add a small learning layer later; compare with an MDP only after
  about 50 logged jobs, adopt it only if clearly better.

- Run work like a project (user 2026-12-11): estimate time and tokens at task start from actuals of similar tasks; the
  watcher (plain program) tracks burn rate against the estimate; a light-tier supervisor reads only board and task file,
  at step ends or when off plan, and picks continue / new session / more budget / stronger AI / ask the user. Log
  estimate against actual on the board. No history yet = do not switch. Claude on MICE work: new thread, close the old
  one only when idle with a handoff file; other topics get a new session.

- GPT tiers decided (user 2026-12-11): light = gpt-6-luna, mid = gpt-6.1-terra, hard = gpt-6.2-sol medium; a failed or
  unsure luna task goes up to terra. Change config and rule text after PR 404 merges.
- Session switch is a cost-benefit call, never a fixed token number (user 2026-12-11): finish if nearly done; switch only
  when the expected saving clearly beats a fresh start (task file, facts, re-reading); never mid-step; unsure = stay.
  Report cached and fresh tokens apart (measured on past terra sessions: 28.5M cached, 0.5M fresh, 0.04M out).

- Tier picking rule (user 2026-12-11): in each tier take the model with better measured quality at the same or lower
  quota cost; keep the picks of one tier close in quality across providers; same task set in the daily model check.

- GPT tiers stay as they are (mid = gpt-6.1-terra). Compare on a small fixed task set by measured quota use and
  quality before any switch: terra vs gpt-6.2-sol low (mid), terra vs gpt-6-luna (light). Blog prices are not evidence.

- Model freshness (user 2026-12-11): once a day the watcher lists what each CLI offers, compares with the tier config,
  runs one small fixed check for a newer model, then proposes the change to the user. Never change a tier silently.

1. Wait for ai-failover-1210, then work item 6 baseline and item 1.

## Doing now
none

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b573f2d2

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/handoff_fields.json` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-auto-headers.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-11-router-notes.md` | - | added | not run | 588d2c61 |
| `docs/experiments/experiment-records.md` | quota measurements, raw-data backup note | modified | quick QC | uncommitted |
| `docs/reports/automation-audit-2026-12-11.md` | - | added | not run | c77219c9 |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `handoff/TEMPLATE.md` | - | modified | not run | uncommitted |
| `handoff/tasks/auto-headers-1211.md` | - | added | not run | uncommitted |
| `handoff/tasks/chat-panel-spike-1210.md` | - | added | not run | 21127270 |
| `qc/checks/check_handoff_fields.py` | - | added | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_fields.py` | - | added | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |

## Facts found
none

## Done
none

## Blocked
none

- Raw data backup (2026-12-11 01:17): `D:\mice_backup\2026-12-11`, 58372 files, 10.38 GB, SHA-256 in SHA256SUMS.txt, 0 failed. Copy only; do not delete the originals.
