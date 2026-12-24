# Problem report: send to AI to fix (draft PR only)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:33 +0700
Branch: claude/report-fix-1224
Last commit: -
Plan: -
Tier: hard

## Goal
On the Problem reports screen, a signed-in person can send one report to the AI queue. The AI opens a DRAFT PR; only a person merges it.

## Requirements and decisions
- Button on the report detail, "send to AI to fix"; signed-in people only; draft PR, no auto-merge, no real robot (user 2026-12-24, picked option 1).
- Only on a PC that has Prasan (user 2026-12-24). Read as: the PC running the hub has Prasan settings (%LOCALAPPDATA%\prasan\settings.json) and the hub runs from a checkout with tools/new_job.py.
- The repository is public and a report is untrusted text: the person reads and edits the words before sending; no pictures, diagnostics, IP or browser name are sent (Claude 2026-12-24).

## Plan
1. `tools/limitwatch/draft_only.py`: task name and branch `draft-report-` mean "a person merges". `tools/new_job.py` takes draft_only, prefixes the name (split child branches keep it) and writes the rules into the task.
2. Guards that do not trust the worker AI: `.github/workflows/auto-merge.yml` and `tools/batch_land.py` skip the prefix; `tools/limitwatch/review_gate.py` holds it as draft and never runs `pr ready`; `lease_dispatch.py` (no review_hold prompt, healthy draft is not broken, tick skips it), `completion.py` (job ends, waits for a person) and `watcher.py` (not active work).
3. `main_python/report_fix.py` (in-flight lock, hub report lock + write_atomic, not when frozen, no console window) + GET/POST `/api/report/fix` in `main_python/hub_api_support.py`; `main_python/hub_auth.py` gates the POST, which also needs an Origin header; GET /api/reports shows `sent`.
4. Button: `main_python/web/home/parts/complaints.js`; words in `shared/web/lang/{th,zh,ja}.json` and `shared/web/lang/help/`; Help line in `main_python/web/help/parts/hub.html`; generated `main_python/web/hub.html`, `help.html`, `main_python/api_index.json`, `docs/HUB_API.md`; `docs/systems.json`, `docs/systems/`; changelog.
5. `qc/checks/check_report_fix.py`; browser look at 360 and 1280; independent review.

## Plan review
- Round 1, gemini: CHANGES
  - Plan omits real code files (`main_python/web/home/parts/complaints.js`, `dialogs.html`, `main_python/web/help/parts/hub.html`, `shared/web/lang/`, `main_python/hub_api_support.py`, `main_python/hub_auth.py`, `tools/limitwatch/completion.py`, `lease_dispatch.py`, `review_gate.py`, `watcher.py`, `tools/batch_land.py`): `hub.html` is generated (`tools/build_web.py`), `tools/api_index.py:21` only scans `main.py`/`hub_api_*.py`, and `tools/plan_gate.py` will fail `check_plan_first` if the reviewed plan does not name every changed source file.
  - Stopping `awaiting_merge` alone leaves `Queue: auto` open while `LeaseDispatcher.is_done()` (`lease_dispatch.py:135`) returns `False` for open PRs: `LeaseDispatcher.tick()` (`lease_dispatch.py:301-320`) ignores `_open_prs` and will re-dispatch/reassign the task, and `Watcher.has_active_work()` (`watcher.py:144`) will stay `True` forever; AI Watch must clear `Queue` and set `Waiting-for: person` (or skip healthy draft-report PRs in both).
  - `ReviewGate.step()` (`review_gate.py:124-130`) runs `gh pr ready` after approval (hit if a task is `hard` or escalates `normal -> hard` in `completion.py:766`), `hold()` only runs for `hard`/`architect` (missing `normal`-tier workers that un-draft), `lease_dispatch.py:654` appends `review_hold` asking for `auto-merge`, and `tools/batch_land.py:245` does not skip `claude/draft-report-`; guard all four and never run `pr ready` on that prefix.
  - Prefix the task `name` itself with `draft-report-` in `tools/new_job.py`, not only the branch: `tools/limitwatch/planner.py:143` builds split child branches as `claude/<parent>-<slug>`, which would silently drop a branch-only prefix.
  - `main_python/report_fix.py` needs an in-flight lock before running `new_job.py` (which takes seconds for `git fetch`/`push`, allowing double-click duplicate jobs), must read/write the report JSON under `_hub._reports_lock` with `write_atomic` (to avoid racing `_translate_report_later` in `hub_api_support.py:163`), expose the sent flag in `GET /api/reports`, guard `not getattr(sys, "frozen", False)` so `MiceHub.exe` in a checkout never spawns itself as Python, and pass `CREATE_NO_WINDOW`.
  - Put `/api/report/fix` in `main_python/hub_auth.py` (`GATED` if GET also requires login, else `GATED_POST`) so `main.py:2169` enforces login centrally, and note `origin_is_hub()` (`main.py:2504`) returns `True` when `Origin` is absent—require `bool(self.headers.get("Origin")) and self.origin_is_hub()` on POST if non-browser callers must be blocked.
  - The new check must set `MICE_NO_AUTO_WATCH=1` and isolate git origin so `tools/new_job.py:107` never starts real AI Watch or pushes to GitHub, and should assert `ReviewGate` never calls `pr ready` and `tick()`/`has_active_work()` stay quiet on a green draft-report PR.
- Round 2, gemini: CHANGES
  - `LeaseDispatcher.tick()` (`tools/limitwatch/lease_dispatch.py:296-320`) still does not skip `self.waits_for_person(task.branch)` despite Plan #2: after `completion.py:515-522` pops `auto_jobs` with `Queue: auto` still in the task file, `tick()` sees `is_done()==False`, `_busy()==False`, `owner_stopped()==True` and re-dispatches the finished draft PR via `_try_reassign()`/`_try_return()` in a loop.
  - `waits_for_person()` (`lease_dispatch.py:839-843`) treats pending/unstarted CI and non-draft PRs as done: `pr_needs_repair()` is `False` while `quick-qc`/`full-qc` are `RUNNING`/`NONE` and ignores `isDraft=False`, so `_follow_merge()` (`completion.py:515`) pops `auto_jobs` and `Watcher` auto-stops before CI finishes (missing red CI) and even when `hold_running()` fails or is 5m-throttled (`review_gate.py:95-99` sets `hold_at` even on `ok=False`). Require `isDraft`, `mergeable=="MERGEABLE"`, and `HL.ci_state(commit, HL.REQUIRED)[0]=="GREEN"`, keep calling `hold()` in `_follow_merge()` while non-draft, and only set `hold_at` when `ok` is `True`.
  - Plan #4 omits `en.json` (`shared/web/lang/{th,zh,ja}.json` and only `{th,zh,ja}.json` in `shared/web/lang/help/`), which will fail `qc/checks/check_ui_needs_lang.py:11,53-55` in CI (requires all four `en`/`th`/`ja`/`zh` files in the diff under `shared/web/lang/` or `shared/web/lang/help/`).
  - The new Help line (`main_python/web/help/parts/hub.html:4`) puts `<b>...</b>` inside `<p>` and the `shared/web/lang/help/{th,zh,ja}.json` keys include `<b>`, which will never match at runtime because `shared/web/MICE-lang.js:41` (`nodeType === 3`) and `tools/help_texts.py:21` (`>([^<>]+)<`) only match plain text nodes; drop `<b>` in that `<p>` or translate each text segment.
  - `qc/checks/check_report_fix.py` never exercises `LeaseDispatcher.tick()`, `Watcher.has_active_work()`, `_follow_merge()` (pending CI and non-draft hold), `tools/batch_land.ready_prs()`, or `/api/report/fix` HTTP auth/Origin checks, and only checks `"draft-report-" in yml` instead of adding a `draft_report` scenario to `qc/checks/check_auto_merge_rules.py` (also remove duplicate `from limitwatch.draft_only import PREFIX` at `tools/new_job.py:23-24`).
Plan decision: claude - both rounds taken. Round 2: tick already skips a healthy open PR (pr_needs_repair); waits_for_person now needs draft + mergeable + green required checks; en words added; Help line is plain text; draft_report case added to check_auto_merge_rules. Not added: an HTTP test of /api/report/fix in QC (tried by hand on a demo hub: anonymous 401, signed in works).

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| main_python/report_fix.py | send one report to the queue | done | QC --changed | 534dc83c |
| main_python/hub_api_support.py, main_python/hub_auth.py | route, sign-in, sent flag | done | QC --changed | 534dc83c |
| main_python/web/home/parts/complaints.js, main_python/web/help/parts/hub.html | button, Help line | done | QC --changed | 534dc83c |
| shared/web/lang/ | words, four languages | done | QC --changed | 534dc83c |
| main_python/web/hub.html, help.html, api_index.json, docs/HUB_API.md, docs/systems*, docs/CHANGELOG.md, docs/changelog/ | generated and records | done | QC --changed | 534dc83c |
| tools/new_job.py, tools/limitwatch/, tools/batch_land.py, .github/workflows/auto-merge.yml | a draft-report PR waits for a person | done | QC --changed | 534dc83c |
| qc/checks/check_report_fix.py, qc/checks/check_auto_merge_rules.py | checks | done | QC --changed | 534dc83c |

## Checkpoint 2026-12-24 (stopped: the user is shutting the PC down)
- Added an HTTP test of /api/report/fix to qc/checks/check_report_fix.py: `run_qc.py --only report_fix` 28 passed. `--changed` not run on this commit.
- PR 683 is open: GitHub Full QC shard linux (3) failed in check_local_program (config/partners.json read as invalid). Passes alone locally (21/0). Cause not found; some checks edit real repo files, so a second check in the shard may be rewriting partners.json (guess). Next: read this push's CI run.
- Help All-Jao Thai words (en/zh/ja): not found on origin/main 647c5849 (rendered /help); fixed earlier by PR 535.
- After merge: one real test send, close its draft PR, check no AI picks it up again.
