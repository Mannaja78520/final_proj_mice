# Before-delivery rule checker: 10-task trial

Started 2027-01-02. One row per delivery. `real` = a miss that was fixed and that QC had passed.

| Date | Task | Found | Real | What |
| --- | --- | --- | --- | --- |
| 2027-01-01 | rule-gates-0102 | 6 | 6 | QC results file committed by mistake; 3 wirings with no check; quoted git path not reminded; stale Next line. QC had passed these. Checker: Sonnet subagent |
| 2027-01-02 | local-ai-idle-0101 | 7 | 6 | local_ai/pc_free: service pauses itself, removed worktree, same name, full-card text, find leaves the model, half-written file; fixed with checks |
| 2027-01-02 | rs485-two-hubs | 0 | 0 | claude sonnet read the diff: CLEAN |
| 2027-01-01 | face-signup-settings | 6 | 4 | look record overwritten, setup tabs untested, swallowed error, help full stop |
| 2027-01-02 | main-app-loading-recovery | 0 | 0 | GPT-6 Luna read the task and PR diff c9713f9ad: CLEAN. AI Watch hard review remains pending. |
| 2027-01-02 | main-app-loading-recovery | 0 | 0 | GPT-6 Luna returned CLEAN on the seven review repairs at eff5ae146; separate Gemini visual review flagged visitor button contrast and the missing visible progress count. |
| 2027-01-02 | main-app-loading-recovery | 3 | 0 | claude haiku on f5a7c4089: 150 s tab and Voice/Faces loaders are listed follow-ups; run counts are in the task file, changed QC was still running |
| 2027-01-02 | agy-quota-observations | 0 | 0 | gemini flash_lite read full diff and task file: CLEAN |
| 2027-01-02 | main-app-loading-recovery | 0 | 0 | gemini flash_lite subagent checked full diff and review fix d4ac400bd: CLEAN |
