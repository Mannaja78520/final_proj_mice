# Before-delivery rule checker: 10-task trial

Started 2027-01-02. One row per delivery. `real` = a miss that was fixed and that QC had passed.

| Date | Task | Found | Real | What |
| --- | --- | --- | --- | --- |
| 2027-01-01 | rule-gates-0102 | 6 | 6 | QC results file committed by mistake; 3 wirings with no check; quoted git path not reminded; stale Next line. QC had passed these. Checker: Sonnet subagent |
| 2027-01-02 | local-ai-idle-0101 | 7 | 6 | local_ai/pc_free: service pauses itself, removed worktree, same name, full-card text, find leaves the model, half-written file; fixed with checks |
| 2027-01-02 | rs485-two-hubs | 0 | 0 | claude sonnet read the diff: CLEAN |
| 2027-01-01 | face-signup-settings | 6 | 4 | look record overwritten, setup tabs untested, swallowed error, help full stop |
| 2027-01-02 | agy-quota-observations | 0 | 0 | gemini flash_lite read full diff and task file: CLEAN |
| 2027-01-02 | signup-ready-questions | 0 | 0 | clean |
| 2027-01-02 | ai-watch-effort-by-phase | 1 | 1 | flash subagent caught stale File status Verification/Commit cells and Next step that QC had passed; synced and updated |
| 2027-01-02 | muse-web-cases | 5 | 3 | Caught pre-reload DOM race in check_gacha_first_kind, unfilled File status, and local PC paths in task file |
| 2027-01-02 | muse-web-tv-answers | 0 | 0 | flash_lite read check_tv_poll_failures.py, changelog, task file: CLEAN |
| 2027-01-02 | muse-reports-refused | 0 | 0 | flash_lite read complaints.js, check_reports_refused.py, changelog, task file: CLEAN |
| 2027-01-02 | muse-studio-views | 0 | 0 | flash_lite read check_studio_view_sides.py, changelog, task file: CLEAN |
| 2027-01-02 | ai-watch-merge-reconciliation | 9 | 6 | R1 (3/0, red QC): repair identity/opt-out, readiness read. R2 (flash, 4/4): added regression tests for merge_proof, MERGE UNVERIFIED, discover_tasks unsure, tidy listing, paused _follow_merge. R3 (flash on 5 review fixes, 2/2): caught 3 unrelated dirty rows and stale pre-repair verification in File status; code/workflow/tests clean. |
