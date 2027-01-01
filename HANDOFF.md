# HANDOFF — read this first

Run `python tools/handoff.py board` BEFORE you report status or take work (user 2026-12-10, all AIs): live across every repo, PR, CI and lease; add repo: `board add owner/name`. Then `check <task> --agent <you>` | `claim ... --push` | `renew` every step | `release [--done]`.

The one place any AI (Claude, Codex/GPT, Gemini) starts from. Rules, where things are, how to hand off. Open work lives in one file per task under `handoff/tasks/`. History is in `docs/BRIDGE.md` and `docs/PLAN.html` (no need to read them to start).

## Another Claude account or another PC (user 2027-01-01, ADR 0002)

Open this folder and say "continue". Nothing to set up on the same PC.

- A new session runs `python tools/continuity.py show` before it takes work: the last
  sessions (what the user asked, what each last told them), scheduled tasks and how to go on.
  `python tools/memory.py list` also shows the notes older accounts saved.
- It saves by itself: at Claude session start and end, and on every `memory.py list`.
- It is private and stays in `.local/continuity/` (git ignores it). To move to another PC,
  copy the whole project folder; a `git clone` does not carry it.
- Not carried: chat history, connectors and sign-ins, permissions, scheduled task timers.

## How to pick up

1. Open work = the files in `handoff/tasks/` on main, plus open PRs and
   unmerged branches (each branch carries its own task file).
   `python tools/handoff.py list` shows both; no tool needed to read the files.
2. Take the task the user named. Otherwise take a file whose `Owner:` line is
   empty or whose `Updated:` is old and has no open PR. Either way run
   `handoff.py check`, then `claim` (it writes `Owner:`; do not write it by hand).
3. Read that one task file, then work.

## How to hand off (every AI, every time)

- Your task, your file: `handoff/tasks/<task-or-branch>.md`
  (`python tools/handoff.py new <name> "<title>"`, or copy `handoff/TEMPLATE.md`;
  `take <name> <agent>` claims it). Edit only your own file, on your own branch.
- WHILE you work, not only at the end (user 2026-10-22: any AI can run out
  mid-task). BEFORE meaningful stages write `## Doing now` (what you are about to do,
  the files, the approach) and push; AFTER it move that to Done, update Next,
  Blocked, Last commit and Updated, and push a WIP commit to your branch.
  Before you end, stop for any reason, or when usage runs low: the same.
- Per-file handoff is mandatory for every AI (user 2026-10-25). In your task,
  maintain `## File status` with columns `File | Change | State | Verification | Commit`.
  One current row per exact repo-relative path: what changed, done/pending/blocked,
  verification result + evidence link (or `not run`), and SHA (or `uncommitted`).
  Include owned source, generated output, tests, config, docs, additions/deletions
  and renames. A task summary or a directory name does not replace file rows.
  Before edits, list planned files as pending; after each step refresh the rows.
  Before every checkpoint/interrupt/limit, compare your baseline-to-HEAD diff,
  tracked working diff and untracked files with the table. Do not claim or
  overwrite pre-existing/other-owned edits; identify uncertain ownership.
  On resume migrate your active task to this format before the next code edit.
  Keep only latest status; link commits/logs rather than pasting code or history.
  Label quick/full and simulated/hardware evidence; stale tests do not cover
  newer edits. For the handoff file's own SHA use `this checkpoint` (Git resolves
  it) to avoid a self-referential commit hash. No edits yet: say so explicitly.
- Write down what you LEARNED from reading code, not only what you did
  (user 2026-10-22: stop paying tokens to read the same code twice): under
  `## Facts found`, file:line and what it does / why it matters. The next AI
  reads that and skips re-reading those files.
- Usage about to run out: stop the step, bring the task file up to date, push,
  and say in the thread "ChatGPT/Codex can continue from handoff/tasks/<file>"
  (they have no auto-resume; a Claude session checks back after its reset).
- Task fully done: archive acceptance evidence; track PR to merge and verify the outcome. Remove the active task file only with evidence of completion.
- PC assistant (user 2026-11-27): when you start a task run `python tools/pc_assistant_ensure.py` (idempotent, no questions; it turns the keep-running check on unless the user stopped it); after a PC restart the user's first message means "continue": read this file and handoff/tasks, resume, do not ask. How it works: docs/pc_assistant.md.
- Do not create other handoff files (the change log, `tools/changelog.py`, is the one exception: CLAUDE.md). Edit this file only when a rule or a
  path below changes, or a big feature lands (Built so far).
- Plan rows still apply: `python tools/plan.py doing|done|note <id> ...`.

## Shared memory + GPT overflow (user 2026-11-20, all AIs)

- One memory for Claude, GPT, Gemini: `handoff/memory/` (`python tools/memory.py list`).
  Write each durable fact yourself (`tools/memory.py add <slug> "<line>" <type> "<body>"`),
  no secrets (public repo; private facts: `add --pc`, kept on this PC and shown by `list`); `tools/memory.py stale` lists dead paths.
- If a method fails twice or evidence disproves it, record the failed approach and
  take a different next step or escalate via the same task file to an eligible
  provider (`gpt-overflow-rule`). Do not treat yield as completion.
  Rule files change only when the user orders it (`rule-files-need-user-order`).

## Save tokens (user 2026-10-21)

Every line printed stays in the context and is paid again on every later call.
- QC: `python qc/run_qc.py --quiet <check names>` while working (only the
  checks for the files you touched; failures + one summary line on screen,
  full log in `qc/last_run.log`, read it with grep/tail). Full QC runs on GitHub before merge.
- Reading: never whole big or generated files (docs/BRIDGE.md, docs/PLAN.html,
  app.js, reports/*.json, logs). grep/rg, then a line range; `head`/`tail`.
  Status: `python tools/handoff.py list`, `python tools/plan.py show`.
- Talk (user 2026-11-05, Claude + GPT + Gemini): heartbeat = one short line
  pointing to the status/task file, no history repeat. Write the user's newest
  order (stop, "take what we have") into the status file at once.
- Read pointers/summaries first, open only the needed class/method, reuse
  modules and earlier results.
- Experiments: numeric budget + stop rule before starting (default max 3
  rounds). It ends that trial, not a requested fix/delivery. Any real gain
  without a quality loss counts, even 1%; the 2% stop limit is only for RL we
  train ourselves (user 2027-01-01).
- No polling: wait in one call, `python tools/wait_for.py -- <command>` (or
  `--pr N`, `--file f`, `--pid N`); run it blocking or in the background.
  Without that tool: `--done-file`, and check every 5-10 min, tail only.
- Size: this file and each task file stay under 150 lines
  (check_handoff_first holds it). BRIDGE over ~400 lines: move old entries to
  docs/bridge_archive/.
- Sessions: start a fresh task session at the tier justified by difficulty, using
  current configured model/effort. Wide bounded searches may go to a subagent;
  no repeated reads or blind retries. A harder tier is appropriate when evidence
  warrants it; compare cost/time to verified completion.

## Several agents in one tree at once (the PC)

Claims, mutex, one QC driver: `docs/COORDINATION.md`; `docs/BRIDGE.md` is the claim log, not the state.

## Where things are


- Repo: https://github.com/Mannaja78520/final_proj_mice (PUBLIC). PC copy: `E:\final_proj\MICE\mice_system` (the folder was `code` until A51-3 renames it). Docs write it `<root>`; `python tools/layout.py where` prints it.
- Folder map: [docs/LAYOUT.md](docs/LAYOUT.md) (from `config/layout.json`; paths in code via `tools/layout.py` RepoLayout). Working copies `.staging/<task>`, tool output `_out/`; nothing new loose at the root (check_root_tidy).
- Apps per PC (extensions): [docs/extensions.md](docs/extensions.md) (`mice-app.json`, add/remove/update, code `main_python/extensions.py`); client-PC install guide [docs/INSTALL.md](docs/INSTALL.md).
- Hub (MiceHub) http://127.0.0.1:8642, log in yourself with `tools/board_login.py`. Exe: `python -m PyInstaller --clean --noconfirm MiceHub.spec` (always the spec). After a pull: `python tools/systems.py build`.
- Nong Studio http://127.0.0.1:8642/studio/. Web sources `nong/main_python_set_nong/web/app_parts/*.js` -> `python tools/build_web.py`.
- Voice helper port 8767, our faces watcher 8769 (`python -u apps/faces/service.py --partner reconize --port 8769`). VirtualBox: `C:\Program Files\Oracle\VirtualBox\VBoxManage.exe` (not on PATH). Clean Windows 11 for the on-demand deploy test (`python tools/deploy_qc.py`, docs/deploy_test.md): snapshot `clean-win11` of `mice-win11-test`; never start or change it. Memory: `virtualbox-on-pc`.
- Friend's Face_Regonize: backend 8000 (start with `E:\final_proj\MICE\Face_Regonize\Start Reconize.vbs`), web 5173.
- Robot nong: ESP32, RS485 on COM21 (bus id 67), joins the PC hotspot "manny", flashed over WiFi. Firmware `pio run -e mice_nong`. Module page http://nong.local/ (type the http://).
- QC: `pip install pyserial psutil platformio`, `pio run -e mice_nong`, then `python qc/run_qc.py --quick` / full `python qc/run_qc.py`. QC rewrites reports/*.json: never `git add -A` after QC.

## Hard rules

1. Work in your task worktree and authorized paths. Friend repos follow their own rules and the friend/public pack (standing-approved scoped fixes are allowed).
2. Public repo: never commit API keys (`main_python/voice_keys.json` stays git-ignored), passwords, thesis files, model files, videos or the friend's code.
3. No thesis work (dropped).
4. No manual steps for the user: log in, rebuild, start the friend's backend yourself.
5. Never skip or disable a test. Run changed QC before push and PR; GitHub runs full QC. Report actual hardware evidence. When changed QC is green, mark PR ready and add auto-merge.
   `.github/workflows/auto-merge.yml` then squash-merges it once `quick-qc` and `full-qc` pass (owner-added label, same-repo
   branch only; user 2026-11-26). Remove the label to stop it.
6. Leave the PC's git stashes and the friend's backup branch/stash alone. Never delete `E:\final_proj\MICE\_to_delete_2026-10-10` unless the user writes "ลบ".
7. No service fixed to one provider: hear/think/speak each choose cloud or local per situation; the next is used only when the chosen one fails. Thai first, main language changeable per event.
8. Dynamic and easy to change (user 2026-10-21): settings, lists and choices
   live in config/data files (`config/*.json`, registries), not in code, so the
   next one is added or changed without a code edit. One source, no copies.
   Applies to new work; do not refactor old code only for this.
9. Strict OOP & modularity — no monolithic dumping (user 2026-10-24, all AIs):
   code MUST follow OOP and modular design. Never append hundreds of lines into
   monolithic main files (main.py, etc.) — separate into small, focused classes
   and modules (token-friendly). Never edit built web files (hub.html, help.html,
   app.js) directly; edit their sources in parts/ and run `python tools/build_web.py`.
10. Mandatory Handoff-First & Force-Queue Reconciliation (user 2026-10-25, all AIs):
    every AI (Gemini, Claude, Codex) MUST prioritize handoff before touching code.
    Before writing code, claim or create your task file in `handoff/tasks/<task>.md`
    (`python tools/handoff.py new/take`). Set `## Doing now` before each step, update
    `## Done`, `## Next`, `## Facts found` after each step, and commit WIP.
    When a message interrupts or force-queues new work, NEVER blindly abandon
    in-flight work or chase only the forced task. Check the handoff task file,
    compare existing work with the new forced request, reconcile both together,
    update the task file, and proceed without dropping prior state. Unclaimed work
    causes other agents to audit and block changes.
11. Mandatory Help Parity & Sync (user 2026-10-25, all AIs):
    whenever any feature, UI, workflow, or setting is modified, created, or reorganized,
    `help.html` and its sources in `main_python/web/help/parts/` MUST be updated in the
    exact same step to match the current system. No changes may be left undocumented or
    out-of-sync with the help manual. The user relies on Help as the single source of truth.

## Built so far

The status log moved to [handoff/tasks/built-so-far-2026-10.md](handoff/tasks/built-so-far-2026-10.md) (this file stays under 150 lines).
