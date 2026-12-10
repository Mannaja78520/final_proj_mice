## Codex-specific rules & automatic model routing (user 2026-11-06)

- Read `CLAUDE.md` once per session for the full project workflow; use the current request to determine scope. Reusable communication skills live in `~/.codex/skills` or `~/.claude/skills` (`caveman`, `plain-speak`, `token-thrift`); preserve Caveman **full** mode.
- Provider-limit and resume: follow `docs/COORDINATION.md` (Codex helps first; fallback only when unavailable). Agent instruction and skill setup may be edited directly in this tree and verified without promoting unrelated source work.
- Automatic model routing (`config/ai_model_tiers.json`, user 2026-12-02; do not ask the user to pick a model per step; primary chat model unchanged):
  - Keep complex diagnosis, algorithm design, cross-system fixes, conflicting evidence, and safety decisions on `gpt-6.2-sol` (`--tier hard`, effort `medium`; never default to `high`/`xhigh`).
  - Route simple/routine work (reading logs, status checks, docs, small edits, specified scoped QC checks, file/link/SHA verification) to `gpt-6-luna` (`--tier simple`, effort `low` for mechanical work or `medium` for explicit-criteria checks; if it fails or is unsure, go up to `--tier normal` = `gpt-6.1-terra`, user 2026-12-11).
  - Take small scoped tasks one task file at a time and run only scoped QC for touched checks; leave full QC for the single pre-merge pass.
  - Run tiny deterministic checks and blocking job waits with scripts directly — never spawn a worker just to wait, poll, or validate these rules.
  - Escalate an ambiguous failure to `gpt-6.2-sol` (`medium`) once; never have a light worker guess a safety waiver, weaken tests, or repeat experiments. All ownership, mutex, QC-driver, review, and safety rules still apply.

<!-- restored verbatim from the pre-generator AGENTS.md so no rule is lost -->

# MICE coding instructions

Read `HANDOFF.md` first, then your one task file in `handoff/tasks/`.
Merging (user 2026-11-26): when full QC is green, mark the PR ready and add the label `auto-merge`;
`.github/workflows/auto-merge.yml` squash-merges it once CI `quick-qc` passes. Details: HANDOFF.md rule 5.
Mandatory Handoff-First & Force-Queue Reconciliation (user 2026-10-25, all AIs):
never write code without an active task in `handoff/tasks/` (`tools/handoff.py take/new`).
Update `## Doing now` before each step, `## Done`/`## Next` after each step, and
commit WIP around EVERY step. If interrupted or force-queued, check the task file,
compare and pair old work with the new demand — never blindly abandon in-flight tasks.
Per-file handoff (all AIs, user 2026-10-25): maintain `## File status` in your
task with one latest row per owned changed file: File | Change | State |
Verification | Commit. Include generated/tests/config/docs; mark uncommitted
and not run explicitly. Reconcile owned Git changes before each checkpoint;
keep it short and link evidence. Read HANDOFF.md for the full contract.
Tokens: run QC as `python qc/run_qc.py --quiet <check names>` for the files
you touched (full log in qc/last_run.log), full QC once before merge; grep or
tail big files (BRIDGE, PLAN.html, app.js, reports/), never read them whole.
Token rules (all AIs, same text): HANDOFF.md section "Save tokens" (short heartbeat, no polling,
experiment budget + stop rule, --done-file).
Change log (all AIs, user 2026-11-25): every change adds one entry file: `python tools/changelog.py new <slug> "<title>" --kind new|improved|fixed --area <area>`; one plain line (title), Problem/Method/Numbers only if notable, then `python tools/changelog.py build`. Short; group trivial fixes. QC `check_changelog` fails a branch that changes code without one. Internal-only changes need no Help update.
Shared memory (all AIs, user 2026-11-20): `python tools/memory.py list`; add durable facts with `tools/memory.py add`. Hard or stuck work goes to GPT Codex (`handoff/memory/gpt-overflow-rule.md`).
Leases (user 2026-12-02): on every resume or "continue" FIRST run `python tools/handoff.py check <task> --agent <you> --seen <sha>` and read only the board in HANDOFF.md: STOP = done, HANDS_OFF = another AI holds a live lease, NEWER_HEAD = `git fetch` and continue from the new head (never reset, force or overwrite), CLAIM = `handoff.py claim ... --push` first. Rules: HANDOFF.md.
Records (all AIs, user 2026-12-02): every test, experiment or measurement you run adds raw numbers + setup + date + verdict (raw files linked, paper comparison where relevant) to `docs/experiments/experiment-records.md`; every fix needs a QC check proven by `python tools/sabotage.py --check <name> --spec -`.

- `python tools/systems.py which <file>` -> read that ONE header first.
- `rg` the name, then read 40-100 lines around the hit. Never a whole file
  over 300 lines (main.py is ~38k tokens; one function is ~1k).
- Never re-read a file already read or just edited.
  Start with the active task Facts found / evidence pointers. Reopen only the relevant
  class or method when its inputs, source fingerprint, settings or dependencies changed,
  a check failed, or new evidence conflicts. Record that invalidation reason and the new proof.
- Keep reusable logic in focused OOP modules; reuse existing evaluators and interfaces.
  Do not refactor unrelated code or repeat whole-pipeline runs merely to recover context.
- Recurring prompts, when already authorized, point to the current task and next action;
  do not repeat experiment history. Latest human scope overrides stale automation text.
  This rule does not authorize creating or restarting an automation.
- Before a trial, state its hypothesis, fixed inputs, evaluation/time budget and stop rule.
  Reuse cached evidence; retain failures and regressions. Negligible gains end that approach
  rather than starting another parameter sweep. Required safety and final checks still apply.
- Logs: print the failing line only (tail / grep), never the full run.
- Moving code: write a script that moves exact lines; do not retype it.
- Strict OOP & modularity (user 2026-10-24, all AIs): code MUST follow OOP and modularity. Never dump features into monolithic main files (e.g. main.py) — create small, focused classes and modules (token-friendly). Never edit built web files (hub.html, help.html, app.js) directly; edit their sources in parts/ and run `tools/build_web.py`.
- Rule 11 Mandatory Help Parity & Sync (user 2026-10-25, all AIs): whenever any feature, UI, or setting is modified, `help.html` and its sources in `main_python/web/help/parts/` MUST be updated in the exact same step.

For simultaneous Codex, Antigravity and Claude sessions, read
`docs/COORDINATION.md` and the newest `docs/BRIDGE.md` entries before editing.
Claim files before writing; serialize bridge/plan updates with the shared
mutex. Existing sessions must reload these rules. Ownership and QC claims
apply across all working copies. Do not infer release from inactivity.
For limits or a new prompt, follow the provider-limit and resume procedure in
`docs/COORDINATION.md`: Codex help first; fallback only when unavailable.
The task file in handoff/tasks/ identifies the task, tree and next step.

User preference: Caveman **full**, plain-speak, and token-thrift. Replies stay
short; clarity, exact technical detail, and verified results outrank compression.
These preferences do not reduce implementation scope or required checks.
Any thrift rule against re-reading yields to final-diff inspection, changed
files, failed checks, or new evidence. Do not treat older context as immutable.

Read `CLAUDE.md` once per session for the existing project workflow. Use the
current request to determine scope; old unfinished tasks do not authorize
unrelated work. Read relevant entries and decisions in `docs/PLAN.html`, not
the entire historical STATE block. Update the real plan with `tools/plan.py`.
Use `--page robot` or `--page system` explicitly when task ids could overlap.

Load only relevant skills. The reusable communication skills live in the
host's user skill directory (`~/.codex/skills` or `~/.claude/skills`). Their names
are `caveman`, `plain-speak`, and `token-thrift`; preserve the user's full mode.
If unavailable, the first paragraph supplies the essential communication rule.

Project skills, shared by any agent that can read Markdown:

| When | Read |
| --- | --- |
| Bug, regression, build failure, timing or transport fault | `.agents/skills/mice-debugging/SKILL.md` |
| Commands, motion, configuration registries, transports, or calibration change | `.agents/skills/mice-contract-check/SKILL.md` |
| Hub, Studio, module page, or app UI change | `.agents/skills/mice-web-check/SKILL.md` |
| Before declaring a coding task complete or promoting changes | `.agents/skills/mice-verification/SKILL.md` |

These skills complement the existing staging, QC, and review workflow; they
do not introduce a second planning system or replace required model reviews.
Use the existing review workflow once for the applicable change. Do not add
extra panels or paid model comparisons just to select skills. Skills do not
authorize subagents, hardware actions, or external publication by themselves.

For source changes, preserve unpromoted `.staging` work and unrelated user edits.
Never initialize staging blindly. Only one QC/fake-module driver may run at a
time; do not edit its tree while its gate runs. Preserve line endings on Windows.
Agent instruction and skill setup may be edited directly in this tree; verify
those files and update the real plan without promoting unrelated source work.

Continue authorized work through verification. Report what changed, evidence,
and any remaining limits. A failed model call is not an approving review, and
a simulated module check is not a hardware measurement.

## Automatic model routing in Codex (user 2026-11-06)

The user requests automatic task-based delegation; do not ask them to pick a
model for each step. The primary chat's model is not changed by this policy.

- Keep complex diagnosis, algorithm design, cross-system fixes, conflicting
  evidence and safety decisions with GPT-6.1 Sol. If the primary is already Sol,
  do that work directly rather than spawning another Sol to repeat it.
- Delegate a bounded batch of clear checks, specified QC commands, file/link/SHA
  verification, or report extraction to one GPT-6 Luna worker when the batch
  justifies worker startup cost. Use low effort for mechanical extraction and
  medium for checks with explicit criteria; provide exact paths and stop rules.
- For model overrides use a fresh worker context (`fork_turns="none"`) with a
  compact brief, current task/evidence pointers and applicable repository rules;
  do not copy the whole chat or launch a worker per command. Reuse that worker
  for the same bounded batch. Report only failures, evidence paths and a summary.
- Run tiny deterministic checks and blocking job waits with scripts directly;
  do not create a model worker merely to wait, poll, or validate these rules.
- Escalate an ambiguous failure to Sol once; do not have Luna guess a safety
  waiver, weaken tests, or repeat experiments. All ownership, mutex, QC-driver,
  review and safety rules still apply. Other AI providers use their own models.
- This does not authorize new user-owned chats, scheduled automations, global
  model/config edits, hardware motion or extra experiment budgets.

## Plan ownership, every agent and session (user 2026-09-16)

Every task goes into the plan the moment it is asked, owned by
provider:session (`python tools/plan.py session <provider>`, then
`--agent` or MICE_AGENT). Never a provider alone. Before a limit or stop,
`python tools/plan.py handoff <id> "<next step>"` so any agent can continue.
Full rule: docs/COORDINATION.md, *Every task is in the plan*.

## Handoff at every work stop (user 2026-10-21)

Before ending every work round, update your task file in `handoff/tasks/`
(see HANDOFF.md): task ids, owner, branch and HEAD, done and evidence, next
concrete action, blockers. For unfinished owned work, also use
tools/plan.py handoff; completed tasks stay done. `docs/BRIDGE.md` is only
for live file/QC claims between agents running at the same time on the PC.
Never transfer another active agent's task or infer its resource release.

## Put delivered work where the user can find it (user 2026-11-05)

After a verified fix or deliverable, update its normal user-facing entry and the
selected current version. On this PC use the Hub Home app “ผลงานล่าสุด”
(`E:/final_proj/mice/mice_system/results/index.html`) for saved results;
keep editable files, audio/motion pairs, previews and reports reachable there.
For Nong Studio use portable `.nong.json` projects containing their source song.
Register a checked version explicitly with its status/limitations; do not infer
best quality from filename or modification time. Preserve earlier versions and
private media/models outside public Git. Complete the existing promotion/build
workflow so the app the user opens contains the fix, and verify that entry.
A deep `.local` path or a staging-only fix is not the sole delivery destination.

User clarification 2026-11-05: keep one organized results/ folder inside mice_system. Do not create Desktop shortcuts unless explicitly requested. Keep the root free of loose delivery files; results/index.html is the common entry.
