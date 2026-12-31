# Hook: classify a request and hand the AI its files, skills, steps and reminders

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA3N3sdJkbc3JJspeEPCjTp8Z
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 01:32 +0700
Branch: claude/task-route
Last commit: 0838516c
Plan: -

## Goal
A hook that sees what kind of work a request is, sends it to the matching department, and tells the AI the file locations, skills, steps and reminders (user 2027-01-01).

## Requirements and decisions
- 2027-01-01 user (project chat): do not let forced skills waste tokens; require by kind of work.
- 2027-01-01 user: web bug fixes and web checks use the web check skills (agent-browser, break-ui, fix-layout-shift); the table covers all installed web skills.
- must_run in config/skills_packs.json is not changed here (user rule 2026-12-18). Branch claude/web-skill-gate-0101 owns tools/skill_use.py, check_web_skills.py and new_look_skills.
- Related, not started: triage-router-1210 (re-route command, cheap-tier triage). Out of scope here.

## Doing now
Files: config/task_types.json (table); tools/task_route.py (classify, brief, hook); tools/gemini_guard.py (Gemini PreInvocation, Claude and Codex UserPromptSubmit); .claude/settings.json (same hook for chats in the repo); tools/limitwatch/lease_dispatch.py (brief in AI Watch worker prompts); docs/systems.json (ownership). Why: one table, and every AI and AI Watch worker reads the same brief. Checked by qc/checks/check_task_route.py and check_gemini_guard.py; risk: a hook that errors must never stop a chat (tested).
QC --changed, then PR with auto-merge. After merge: pull main on the PC and run `python tools/gemini_guard.py install`; Codex asks to trust the new hook once (/hooks).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 24088360

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.claude/settings.json` | - | modified | not run | 891c9838 |
| `config/task_types.json` | - | added | not run | 891c9838 |
| `docs/CHANGELOG.md` | - | modified | not run | ba599b35 |
| `docs/changelog/entries/2027-01-01-task-route.md` | - | added | not run | 424d036d |
| `docs/systems.json` | - | modified | not run | 31905000 |
| `docs/systems/agents.md` | - | modified | not run | ba599b35 |
| `docs/systems/ai-watch.md` | - | modified | not run | 31905000 |
| `docs/systems/full-test.md` | - | modified | not run | 31905000 |
| `docs/systems/hub-web.md` | - | modified | not run | 31905000 |
| `docs/systems/installer.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | ba599b35 |
| `qc/checks/check_task_route.py` | - | added | not run | 31905000 |
| `tools/gemini_guard.py` | - | modified | not run | 31905000 |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | 31905000 |
| `tools/task_route.py` | - | added | not run | 31905000 |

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

## Plan review
- Round 1, gemini: CHANGES
  - `.claude/settings.json:33,73` defines `"UserPromptSubmit"` twice in `"hooks"`, so JSON parsers discard the first key (`tools\task_route.py`) and the in-repo Claude hook never runs; merge both hooks into one `"UserPromptSubmit"` array.
  - `config/task_types.json:15` maps web `motion` to `"systems": ["motion-smooth"]`, which is the robot servo keyframe smoother (`docs/systems/motion-smooth.md`, `main_python/motion_smooth.py`), not web CSS animation; use `shared-web`/`hub-web` or `[]`.
  - `tools/gemini_guard.py:543` shares the `stop` branch's `FRIENDS` exclusion with `route`, silently disabling `task_route` for Claude/Codex in friend repos even though `task_types.json` has a `friend` row and Gemini `PreInvocation` allows them.
  - `tools/gemini_guard.py:546-550` runs `task_route.py` for Claude/Codex without `try/except` or `timeout` (unlike Gemini's `route()` at line 269), so an error or hang can break the chat despite the stated safety guarantee.
  - `config/task_types.json:5-13` has no separate web-check row, so read-only web check prompts still force `webapp-design`, `impeccable` and `mice-web-check` alongside `agent-browser`, `break-ui`, `fix-layout-shift`, contradicting Requirement #2.
  - Missing tests in `qc/checks/check_task_route.py` and `check_gemini_guard.py`: neither validates `.claude/settings.json` for `task_route.py`, runs `gemini_guard.py route`/`hook PreInvocation` as a subprocess, nor tests `lease_dispatch.py` `task_prompt()` injecting/skipping the route brief.
  - Answer (claude): 1 fixed, one UserPromptSubmit array and a duplicate-key test. 2 fixed, shared-web. 3 fixed, only stop skips friend repos. 4 fixed, 10 s limit, errors and exit codes never refuse a prompt. 5 kept: all web work runs must_run (user rule 2026-12-18); the three checks are the user's minimum, not a replacement. 6 added: settings.json, the route subprocess, task_prompt with and without the brief. Gemini PreInvocation is tested through answer().
- Round 2, gemini: CHANGES
  - Double-routing and false departments on workers: [lease_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/limitwatch/lease_dispatch.py#L712-L714) injects the brief, then hooks re-route the worker prompt; [gemini_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/gemini_dispatch.py#L37-L39) `RULES` (`APOE`, `benchmark`, `handoff`) makes `PreInvocation` inject false `friend`/`sim-rl`/`ai-tools` into every Gemini worker, and [ai_agents.json](file:///E:/final_proj/MICE/mice_system/.staging/task-route/config/ai_agents.json#L87-L90) (`handoff.py`) triggers `ai-tools` on every Claude/Codex worker.
  - Read-only advisors and reviewers get edit routes: [ai_advisor.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/ai_advisor.py#L67-L70) (`MICE_ADVISOR=1`) review/plan prompts (`handoff/tasks/...`, `skill`) trigger `ai-tools` in hooks, and [lease_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/limitwatch/lease_dispatch.py#L712-L718) appends edit steps to `Role: reviewer` tasks; skip hooks when `MICE_DISPATCH_TASK`/`MICE_ADVISOR` is set (like [end_guard.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/end_guard.py#L114)) or `MICE task route` is already present, and skip `task_route` for `Role: reviewer`.
  - [gemini_guard.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/gemini_guard.py#L548-L556) `route` only catches `TimeoutExpired` (not `OSError`, unlike lines 521/529) and writes `r.stdout` even when `r.returncode != 0`, risking non-JSON stdout to Claude/Codex; catch `(OSError, subprocess.TimeoutExpired)` and emit `r.stdout` only when `r.returncode == 0`.
  - [task_route.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/tools/task_route.py#L63) uses `^## Goal\n`, which silently drops `## Goal` on CRLF task text from `git show`; use `^## Goal\r?\n`.
  - [check_task_route.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/qc/checks/check_task_route.py#L72) imports `from limitwatch.lease_dispatch import LeaseDispatcher`, matching none of [scope.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/qc/lib/scope.py#L100-L110) `_tight_needles` (`lease_dispatch.py` / `import lease_dispatch`), so `--changed` on `lease_dispatch.py` skips `check_task_route` and [ai-watch.md](file:///E:/final_proj/MICE/mice_system/.staging/task-route/docs/systems/ai-watch.md) omits it; add `check_task_route` under `ai-watch` in [systems.json](file:///E:/final_proj/MICE/mice_system/.staging/task-route/docs/systems.json) (or name `lease_dispatch.py`) and rebuild headers.
  - Missing tests in [check_task_route.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/qc/checks/check_task_route.py#L66-L69) and [check_gemini_guard.py](file:///E:/final_proj/MICE/mice_system/.staging/task-route/qc/checks/check_gemini_guard.py#L229-L250): test `gemini_guard.py route` in a friend repo (`APOE`), outside MICE (`D:/other`), and on a failing child script (exit 0, empty stdout), plus `MICE_DISPATCH_TASK`/`MICE_ADVISOR` suppression and `install_book` preserving existing `UserPromptSubmit` hooks.

Plan decision: claude - go on with every round 2 point fixed: workers, advisors and reviewers are not routed, a failed advice script stays silent, CRLF task files are read, check_task_route runs with ai-watch, tests added.
