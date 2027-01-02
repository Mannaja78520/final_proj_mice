# Before-delivery rule checker: 10-task trial

Started 2027-01-02. One row per delivery. `real` = a miss that was fixed and that QC had passed.

| Date | Task | Found | Real | What |
| --- | --- | --- | --- | --- |
| 2027-01-01 | rule-gates-0102 | 6 | 6 | QC results file committed by mistake; 3 wirings with no check; quoted git path not reminded; stale Next line. QC had passed these. Checker: Sonnet subagent |
| 2027-01-02 | rs485-two-hubs | 0 | 0 | claude sonnet read the diff: CLEAN |
| 2027-01-02 | ai-watch-effort-by-phase | 1 | 1 | flash subagent caught stale File status Verification/Commit cells and Next step that QC had passed; synced and updated |
