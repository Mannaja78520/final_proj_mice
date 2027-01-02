# Before-delivery rule checker: 10-task trial

Started 2027-01-02. One row per delivery. `real` = a miss that was fixed and that QC had passed.

| Date | Task | Found | Real | What |
| --- | --- | --- | --- | --- |
| 2027-01-01 | rule-gates-0102 | 6 | 6 | QC results file committed by mistake; 3 wirings with no check; quoted git path not reminded; stale Next line. QC had passed these. Checker: Sonnet subagent |
| 2027-01-02 | rs485-two-hubs | 0 | 0 | claude sonnet read the diff: CLEAN |
| 2027-01-01 | face-signup-settings | 6 | 4 | look record overwritten, setup tabs untested, swallowed error, help full stop |
| 2027-01-02 | ai-watch-merge-reconciliation | 3 | 0 | Fixed identity and manual opt-out across repair, hardened the GitHub readiness read, added direct regression checks, and reconciled task rows. Earlier QC was red. |
