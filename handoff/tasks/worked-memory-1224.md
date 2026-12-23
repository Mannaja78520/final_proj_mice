# Remember what worked and what did not, and show it before the work is repeated

Owner:
Queue-reason:
Queue:
Conversation: auto-202612231921
Lease-until:
Status: blocked
Waiting-for: person
Updated: 2026-12-24 02:27 +0700
Branch: claude/worked-memory-1224
Last commit: d677979a
Plan:
Tier: hard
Kind: project

## Goal
Every AI (Claude, Codex, Gemini) sees, before it starts on some files or an error, what was already tried there, what came of it and what it cost, so nobody repeats a failed way without a reason.

## Requirements and decisions
- 2026-12-23 23:28 (user, project thread): yes to a memory of what worked and what did not; make it smarter than a plain list.
- 2026-12-23 23:34 (user): yes to this design: match by file, subsystem and error text; captured by itself from real results, with evidence and tokens spent; trust goes up or down with later outcomes; "may be old" when that code changed; advice, never a ban.
- Not this task: the AI Watch side (`tools/limitwatch/`). It calls `worked.record()` in a later PR, after the token-limit PR has merged.
- The repo is public: records stay on this PC, in the main checkout's `.local/`, never in git.

## Doing now
Files: `tools/worked.py` (new), `tools/ai_advisor.py`, `tools/handoff.py`, `tools/handoff_brief.py`, `qc/checks/check_worked.py` (new), `docs/systems.json` plus the built `docs/systems/`, one change-log entry plus the built `docs/CHANGELOG.md`.

1. `tools/worked.py`, standard library only, under about 300 lines.
   - Store: `.local/worked/records.jsonl` of the MAIN checkout (`memory.main_root()`), one JSON object per line, appended under a lock file (same way as `dispatch_lock` in `tools/limitwatch/worktrees.py`), because one write is not safe between processes on Windows. Unreadable lines are skipped, never deleted.
   - Record: `at, task, agent, way` (one plain sentence: what was tried), `outcome` ("worked" | "failed"), `why` (one sentence), `evidence` (PR, commit or check name; required), `files` (repo paths), `systems` (from `tools/systems.py`), `error` (raw, at most 400 characters), `units` (tokens, or null when not reported; never a guess), `blobs` ({file: git blob hash at HEAD}).
   - Refuse a record with no evidence, or whose text matches `memory.SECRET`.
   - `error_key(text)`: lower case; paths, hex, numbers, times and quoted values replaced by a placeholder, so the same fault on another line or PC still matches.
   - `group(records)`: records with the same way (normalised words) on the same files are one lesson. Trust = (worked + 1) / (worked + failed + 2). A later opposite outcome lowers it.
   - `old`: true when one of its files has another blob hash now, or is gone.
   - `match(files, error, systems, limit=3)`: same error key 5, same file 3 each (at most 6), same subsystem 1; nothing below 3 is shown; ties go to the newer. An old lesson is shown last, with "may be old: <file> changed since".
   - `advice(...)`: at most 3 lessons and 900 characters. Wording follows the counts, never one flag: only failures = the failed text; only successes = the worked text; mixed = "Mixed (1 worked, 2 failed, trust 40%), last time it <worked|failed>: <way>". Lessons with the same match score are ordered by how far trust is from one half. A failed way reads: "Tried before and failed (2 times, <evidence>): <way>. Why: <why>. Not a ban: do it again only with a new reason." A way that worked reads: "Worked before (<evidence>): <way>." Empty string when nothing matches.
   - Command line: `record --task --agent --way --outcome --why --evidence [--files ...] [--error ...] [--units N]`, `for [files ...] [--error "..."]` (no files: the files changed on this branch), `list [--task X]`.
2. Capture without anybody remembering to do it:
   - `handoff.py yield`: the task goes to a stronger AI because this way did not work. Record "failed" only when the new option `--failed-way "<what was tried>"` is given, with `--reason` as the why, the branch's last commit as evidence and its changed files. A yield for quota or a limit records nothing.
   - `handoff.py release --done`: record "worked", with the PR or last commit as evidence and the task title as the way.
   - Every call passes the caller's `root` on, so checks that replace `handoff.ROOT` never write into the real store. A capture that fails prints one line and never stops the command it is attached to.
3. Show it where work starts: `handoff.py claim` and `check` print `advice()` to stderr after the verdict (stdout keeps starting with CLAIM/CONTINUE), only on CLAIM and CONTINUE. Files and subsystems come from `tools/handoff_brief.py` (`_extract_paths`, `_match_systems`), and the brief itself carries the same text, so dispatched workers get it. `ai_advisor.py` gets optional `--files` and `--error`; the text goes above the question only when one of them is given and `--raw` is not.
4. `qc/checks/check_worked.py` in a temporary folder, each item proven by a case that must fail: no evidence is refused; a secret is refused; the same error with other numbers and another path matches; an unrelated error and an unrelated file match nothing; two failures then a success move the trust; a changed file marks the lesson old; the text never exceeds its limit; two writers at once lose nothing; claim still works when the store is broken; one real run each of yield with and without `--failed-way`, `release --done`, `check`, `claim`, the brief and the advisor question, on a temporary folder. Every git call uses CREATE_NO_WINDOW.

5. After round 2: files nearly every change touches (change log, `docs/systems/`, handoff) never count; the same way on overlapping files is one lesson; the brief shows the advice before the task's sections, so the cut never drops it; `release --done --way` writes what worked; `docs/ai_rules/start_here.md` and the STALL line tell every AI to use `--failed-way` (built files: `AI_RULES.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`).

Look first at: `tools/memory.py` (main_root, SECRET), `tools/systems.py which`, `tools/ai_advisor.py` main, the claim/yield/release functions, one short existing check for the style of `run(t)`.

## Plan review
- Round 1, gemini: CHANGES
  - `handoff.py yield` is used for quota/handover too (`qc/checks/check_ai_failover.py:338` passes `--reason "low quota"`) and has no `--evidence`; recording every yield as `failed` will poison memory with false failures or trip the required-evidence rule—only record failed-approach yields (not quota/limit yields) and define where evidence comes from.
  - `handoff.py check` stdout starts with `CLAIM`/`CONTINUE` (`qc/checks/check_handoff_lease.py:109` asserts `out.startswith("CLAIM")`, which is why `start_note` at `tools/handoff.py:730-732` uses `sys.stderr`); print `advice()` to `stderr` (or after the verdict, only on `CLAIM`/`CONTINUE`).
  - Existing `handoff.py` QC tests (`check_handoff_lease.py:84`, `check_ai_failover.py:331`, `check_handoff_fields.py:121`) monkeypatch `handoff.ROOT` to a temp dir, while `memory.main_root()` (`tools/memory.py:42`) defaults to the real repo; every `handoff.py`/`ai_advisor.py` call must pass `root=ROOT`/`cwd` so QC never writes fake records into real `.local/worked/records.jsonl`.
  - `tools/ai_advisor.py:93-99` has no `--files`/`--error` flags, and `tools/plan_gate.py:242` calls it with `--raw`; specify how `ai_advisor.py` discovers files/error (e.g. optional `--files` or paths in `--ask` + `cwd` diff) and do not inject advice when `--raw` is set.
  - Missed simpler path: `tools/handoff_brief.py` already parses `File status`/backtick paths (`_extract_paths`) and subsystems (`_match_systems`) and feeds dispatched workers via `handoff.py send` (`tools/handoff.py:471`); reuse it and include `advice()` in briefs instead of duplicating parsing in `handoff.py` (and drop `tools/handoff_lease.py`—it is pure logic with no CLI).
  - `trust` is computed in `group()` and tested in step 4, but neither `match()` nor `advice()` uses it; define how mixed lessons (e.g. 2 failed then 1 worked) choose their wording and show trust/counts instead of a binary failed/worked template.
  - On Windows NTFS, a single buffered `write()` is not cross-process atomic for concurrent writers—lock appends (like `dispatch_lock` in `tools/limitwatch/worktrees.py:76`), and add `check_worked.py` integration tests for the `handoff.py` (`yield`/`release --done`/`check`/`claim`) and `ai_advisor.py` hooks (keeping `creationflags=CREATE_NO_WINDOW` on all `git` subprocess calls for `check_no_window`).

- Round 2, claude: CHANGES
  - 1. **Generated files break matching and "old".** `branch_files()` (`tools/worked.py:274`) drops only `handoff/tasks/`. Rule 4 rebuilds `docs/CHANGELOG.md` in every code PR, so auto-captured lessons will usually include it. One shared file scores 3, which is enough to show unrelated lessons. The next merged PR then marks them all "may be old: docs/CHANGELOG.md changed". Exclude `docs/CHANGELOG.md`, `docs/changelog/` and `docs/systems/` in both capture and match, and add a test.
  - 2. **Dispatched workers often never see the advice.** `build_task_brief` puts "Tried before" after seven sections (six capped at 450 characters, File status at 10 lines), then cuts everything at 2400 (`tools/handoff_brief.py:130-162`). This task file alone passes 2400 before that point. The test uses a tiny `TASK`, so it stays green. Put the advice before the sections or reserve room for it, and test with a full-size task.
  - 3. **Trust will almost never move from automatic capture.** `group()` needs the same way words and the exact same file set (`tools/worked.py:179`). `yield` stores the `--failed-way` text, but `release --done` stores the task title (`tools/handoff.py:472`), so a failure and a later success do not meet. The trust test passes only because it calls `record()` by hand with identical values. Group on overlapping files, let `release --done` take the real way, and test yield, then done, through the commands.
  - 4. **Failures will rarely be captured, because no AI is told about `--failed-way`.** It is missing from `docs/ai_rules/start_here.md`, the built rule files, the usage line (`tools/handoff.py:15`) and the STALL message (`tools/handoff.py:466`), which prints a plain `yield`. Add it there. When `--failed-way` is absent, print a one-line hint.
  - 5. **Eight modified web pages are not in the plan.** The session's git status lists uncommitted changes in `apps/camera/index.html`, `main_python/web/hub.html`, `nong/.../app.js` and others, but File status and Next do not. `branch_files()` diffs the working tree, so `release --done` would record them as this task's files, and a broad `git add` would ship them. Next must say who owns them before the merge and PR.
  - (a fresh chat of the writer's own AI: no other one was free)

Plan decision: claude - round 1 (7 points) and round 2 (points 1 to 4) were right and are built, each with a case in check_worked; point 5 is line-end noise a QC run leaves in the working tree, never committed.

## Review of the code (gemini, 2026-12-24 01:45): fix all seven
Steps 1 to 4 are built. The only work left: check each finding against the code, fix the real ones, add for each one a case to `qc/checks/check_worked.py` that fails without the fix, run `check_worked`, `check_handoff_lease`, `check_ai_failover`, commit and push. If a finding is wrong, write why under it. Do not open the PR and do not mark the task done: the owner reads the diff first.
Status (2026-12-24 02:20, gemini): all 7 confirmed real, proved failing pre-fix (11 failing assertions in `check_worked`), fixed in `d677979a`, and verified green (`412 passed, 0 failed` across 9 checks).
- tools/worked.py:138, `record()` truncates raw `error` to 400 chars while `error_key()` reads up to 4000 chars so any error over 400 chars produces a different key in `group()` than in `match()` and never matches itself, store `"error_key": error_key(error)` before truncating `error` and read `r.get("error_key") or error_key(r["error"])` in `group()`.
- tools/worked.py:170, `_way_key()` uses `[a-z0-9]+` which strips all non-ASCII characters (including Thai task titles captured by `release --done`) so unrelated Thai lessons on the same files hash to `""` and merge with wrong counts and trust, keep Unicode/Thai characters in `_way_key()` (e.g. `r"(?:[^\W_]|[\u0e00-\u0e7f])+"`).
- tools/worked.py:276, `branch_files()` includes `handoff/tasks/<task>.md` so `_capture()` skips its `_extract_paths` fallback when only the task file changed on the branch and records the task file in `blobs` causing the next `claim --push` or post-merge deletion to immediately flag every captured lesson `(may be old: handoff/tasks/... changed since)` even when no code changed, exclude `handoff/tasks/` in `branch_files()`.
- tools/handoff.py:360, `print(tried, file=sys.stderr)` is outside `try/except` without UTF-8/replace stderr handling so any Thai or non-codepage character in a matched lesson raises `UnicodeEncodeError` on piped Windows stderr and crashes `handoff.py check` and `claim` (after `claim` already wrote and pushed the lease), move the print inside `try` and reconfigure or encode `sys.stderr` with `errors="replace"` (also in `_capture` at `:343`).
- tools/handoff.py:356, `_show_tried(path)` reads `path.read_text()` instead of `task.text` resolved by `_truth()` so `handoff.py check` on a branch-only task run from `main` hits `FileNotFoundError` and hides all worked-memory advice, pass `task.text` from `check` (and the read text from `claim`) into `_show_tried(text)`.
- tools/ai_advisor.py:124, `main()` omits `a.cwd` when calling `with_tried()` so `worked.advice()` checks `HERE.parent`'s `HEAD` blobs instead of the `--cwd` worktree (wrong `may be old` status) and reads MICE's store even when `--cwd` is another repo or temp folder, pass `a.cwd` as the `root` argument to `with_tried()`.
- qc/checks/check_worked.py:97, `tmp / "b"` has no `docs/systems.json` so every recorded lesson in `_match` has `systems == []` and scores 0 instead of 1 for `systems=["agents"]` allowing this test to pass even if subsystem scoring or the threshold of 3 is broken, add a minimal `docs/systems.json` in `root` (or pass `records=` containing `"systems": ["agents"]`) so the lesson actually matches the subsystem with score 1.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f4d07146

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Built changelog with worked-memory entry | modified | PASS (`check_changelog`) | 8e285d6c |
| `docs/changelog/entries/2026-12-24-worked-memory.md` | New changelog entry | added | PASS (`check_changelog`) | 8e285d6c |
| `docs/systems.json` | Added `tools/worked.py`, `check_worked.py` | modified | PASS (`check_systems`, `systems.py verify`) | 8e285d6c |
| `docs/systems/agents.md` | Rebuilt subsystem header | modified | PASS (`check_systems`) | 8e285d6c |
| `docs/systems/job-scheduler.md` | Rebuilt subsystem header | modified | PASS (`check_systems`) | 8e285d6c |
| `docs/systems/qc.md` | Rebuilt subsystem header | modified | PASS (`check_systems`) | 8e285d6c |
| `qc/checks/check_worked.py` | Regression tests for steps 1-4 + all 7 review fixes | added | PASS (`check_worked`, 412/412 in 9-check run) | d677979a |
| `tools/ai_advisor.py` | `--files`/`--error` advice hook; pass `a.cwd` as `root` | modified | PASS (`check_worked`, `check_no_window`) | d677979a |
| `tools/handoff.py` | Auto-capture, advice on check/claim, safe `_stderr`, `task.text` | modified | PASS (`check_worked`, `check_handoff_lease`, `check_ai_failover`) | d677979a |
| `tools/handoff_brief.py` | Include `worked_advice` in worker briefs | modified | PASS (`check_worked`, `check_handoff_brief`) | 2dbf568c |
| `tools/worked.py` | Worked store/match/advice + `error_key`, Thai `_way_key`, exclude `handoff/tasks/` | added | PASS (`check_worked`, `check_no_window`) | d677979a |

## Facts found
- `t.ok(cond, label, detail)` takes a detail; `t.eq` and `t.contains` do not.
- Checks must not write into the real `.local`: pass the folder as an argument.
- `check_systems` matches `motion-smooth` needle `pass` as a substring in `qc/checks/`; avoid `pass`/`passes` in non-motion check text.
- `origin/main` advanced with PRs #645/#646/#648: dry-run merge shows only generated `docs/systems/agents.md` and `docs/systems/qc.md` conflict (zero code conflicts; rebuild with `systems.py build` when opening PR).

## Done
- Steps 1-4 built (`0a3b5b78`, `7c24285b`, `2dbf568c`, `8e285d6c`).
- All 7 review findings verified, proved failing pre-fix (11 failing assertions in `check_worked`), fixed in `d677979a`, and verified green (`check_worked`, `check_handoff_lease`, `check_ai_failover`, `check_handoff_brief`, `check_handoff_fields`, `check_handoff_first`, `check_changelog`, `check_systems`, `check_no_window`: 412 passed, 0 failed; `tools/systems.py verify` OK; real `.local/worked/` untouched).
- Skills used: `mice-debugging`, `mice-contract-check`, `mice-verification`.

## Next
1. Owner reads diff on `claude/worked-memory-1224` (do not open PR or mark done yet), merges `origin/main` + `tools/systems.py build` if needed, opens draft PR with `auto-merge`, and follows through merge.

## Blocked
- Waiting for owner (Claude) to read diff on `claude/worked-memory-1224` (`d677979a`) before opening PR (`## Review of the code`: "Do not open the PR and do not mark the task done: the owner reads the diff first"). Set `Status: blocked` and `Waiting-for: person` to stop AI Watch resend loop (`a29051f3`).
