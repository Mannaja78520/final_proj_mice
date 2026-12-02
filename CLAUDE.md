# Mice — read this before doing anything

## Start here: HANDOFF.md (user 2026-10-21)

Read `HANDOFF.md` first, then your one task file in `handoff/tasks/`. Update
your own task file and push a WIP commit around EVERY step, not only at the
end: `## Doing now` before it, Done/Next/Last commit after it (user
2026-10-22: any AI can run out mid-task). One file per task, so parallel
agents never clash. Do not create any other handoff file.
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

Short on purpose (user 2026-09-24: weekly limit hit fast; this file is sent on
every turn). The long version with every incident story: `git show b89e7fa:CLAUDE.md`.
Detailed agent procedure: `docs/COORDINATION.md` — read it only when coordinating
or handing off.

## Find the subsystem first

`python tools/systems.py which <file>`, then read that ONE header in
`docs/systems/`. Stay in that system's files; the header lists its checks.
New file or system: add it to `docs/systems.json`, then `python tools/systems.py build`.

## The plan: docs/PLAN.html

* The STATE block is the only progress record. Update it at every step:

      python tools/plan.py session claude      once; then --agent or MICE_AGENT
      python tools/plan.py add <id> "<text>"   check the id is free first
      python tools/plan.py doing <id>          picked up
      python tools/plan.py qc <id>             waiting on the gate
      python tools/plan.py done <id>           landed
      python tools/plan.py running <text> | --clear
      python tools/plan.py handoff <id> "<next step>"   before a limit or stop

* Anything the user asks for goes into the STATE block the moment it is
  asked, in their own words, before the work starts.
* Timestamps come from the clock (plan.py stamps them). Never write one by hand.
* Decisions log and verified facts in the plan are settled. Do not re-ask.
* Work tasks in id order. Take the first `todo`; do not ask what next. Keep
  going without the user saying "next". Skip `[hw]` tasks unless boards are on
  the bench — then hardware tasks go FIRST, and write measurements into the plan.
* Stop only for: a new decision the plan does not cover (ask once, with a
  recommendation, then log it), risk to hardware or saved work, or the user.
* Three failed tries: set the task back to `todo` with a note on the suspected
  wrong theory, take the next one.

## Token budget (user 2026-09-24)

* Full QC, gates, promote and land go to the `qc-runner` agent (Sonnet): the
  long output stays out of the main session. It only reports; it never fixes.
* Quick suite and single checks run in the main session with `2>&1 | tail -8`.
  An agent run costs ~57k tokens of fixed overhead (measured 2026-09-24).
* A qc-runner verdict ("real bug", "flake") is a lead. Opus checks it before fixing.
* One task, or one batch landed together, per session. Then the user runs
  `/clear`; the plan and handoff notes carry the state.
* Search before reading, read line ranges, never re-read what is in context.

## Parallel work

* Several tasks may be `doing` at once. Model reviews and design questions can
  run in the background.
* Edits to `.staging` stay serial unless the files do not overlap.
* Only ONE QC-driven process at a time (`run_qc.py`, `promote.py`, measurement
  scripts share the fake serial port and `qc_marks`). Check `plan.py show` for
  `RUNNING:` first.
* Nothing heavy (GPU model, big download) while a gate runs: load-induced false
  failures cost a 7-minute gate each.
* Do not edit `.staging` while a gate runs: promote copies what is on disk at the end.
* Python on Windows: `write_text()` turns LF into CRLF. Use `write_bytes`,
  `open(..., newline="")` or the Edit tool.

## Other models

* Codex helps first; Gemini and others are fallback (docs/COORDINATION.md).
* Gemini: always `--model gemini-3.8-flash-high` (user 2026-09-17: no Pro).
* Every `agy` prompt starts with `tools/ai_brief.txt` and a line budget:
  `agy -p "$(cat tools/ai_brief.txt) <question> Answer in at most 25 lines." --mode plan --model <id>`
* `agy` prompt: no `"` character (truncates silently). Pass `--add-dir` for
  `.staging` or it reviews the promoted tree. Ask for FIND/REPLACE, not whole files.
  `agy models` lists exact ids.
* Design questions (screens, data shapes, protocols): ask the panel before
  writing and again after QC is green:
  `python tools/ai_panel.py --ask "<q>" --dir <path> --out <report.md>`
* Every model finding is a shortlist, not a fact. Verify against the code.
* On a failure, ask another model whether the theory is wrong before grinding.

## Rules that already cost real work

1. The code is the source of truth — not the plan, a comment, or the user's description.
2. Work in `.staging/<task>` (default `.staging/main`; map: docs/LAYOUT.md). Promote with `python <root>/promote.py` (`<root>` = the repo folder on the PC, E:/final_proj/mice/mice_system, was `code`)
   (runs full QC, copies back only when green). Always the absolute path.
3. NEVER run `promote.py --init` while staging holds unpromoted work.
4. Every fix needs a QC check, proven by breaking the fix:
   `python tools/sabotage.py --check <name> --spec -` (always restores the file).
   `t.ok(cond, label, detail)` takes a detail; `t.eq` and `t.contains` do NOT.
5. Assert on what reached the module (`fake_serial.wire`), not on what the UI says.
6. `MiceHub.exe`, `promt.md`, `docs/PLAN.html` are in `promote.py` SKIP_FILES. Keep them there.
7. Finish with `python tools/land.py --done <ids>`: quick suite, gate, promote, plan.
   When full QC is green on the PC: mark the PR ready (not draft) and add the label `auto-merge`.
   `.github/workflows/auto-merge.yml` then squash-merges it once CI `quick-qc` passes (owner-added label, same-repo
   branch only; user 2026-11-26). Remove the label to stop it.

## Code style

* Comments keep the WHY: measurement + date, the reason, the hidden trap.
  About 6 lines per block, 1 per line comment. Long stories go in the QC
  check docstring.
* Nothing hardcoded: a list lives in DATA (registries), one source not copies,
  a new thing is a new file or entry. Test: can someone add the next one
  without opening this file?
* Shallow beats clever. No layers that exist only to be layers.
* Web pages: read `docs/web_style.md` first; build from `shared/web/mice-ui.js` parts.
* Strict OOP & modularity (user 2026-10-24): code MUST follow OOP and modularity. Do not dump code into monolithic files (main.py) — use classes/modules. Never edit built files (hub.html, help.html, app.js) directly; edit parts/ and run `tools/build_web.py`.
* Rule 11 Mandatory Help Parity & Sync (user 2026-10-25, all AIs): whenever any feature, UI, or setting is modified, `help.html` and its sources in `main_python/web/help/parts/` MUST be updated in the exact same step.
* Every formula has an entry in `docs/ref_data.js` (`check_ref` enforces it).
* Replies to the user: short, except warnings, destructive steps, and "why".

## Every screen is for a designer, not a programmer

On every page the hub serves: anything settable is clickable; plain words on
the surface; technical detail (addresses, ids, ports, errors, status codes)
behind the technical switch; simple on top, complete underneath (Home /
Modules). `check_designer_first` holds it; banned words are in
`qc/data/designer_words.json`.

Gemini designs visible surfaces; Claude builds and verifies logic.

## Verification

```
python qc/run_qc.py --quick        while iterating (~10 s)
pio run -e mice_nong -e mice_cam -e mice_lift -e mice_blank
python qc/run_qc.py                full, real browser (~8 min)
python <root>/promote.py
```

Rebuild the exe when `main_python/` or `config/` changed:
`python -m PyInstaller --clean MiceHub.spec` — always the spec. A bare script
build ships an exe with no pages and overwrites the spec.

## Cautions

* Almost nothing is tested on real hardware. Only A1-1 and A1-2 (nong id 85,
  2026-08-19). Say "tested against fakes" plainly.
* `MiceHub.exe` goes stale whenever hub code changes.
* Architecture is in `docs/architecture/` (with file:line evidence). Read it
  before exploring from scratch.
* `firmware/CLAUDE.md` and `nong/main_python_set_nong/CLAUDE.md` still apply.
