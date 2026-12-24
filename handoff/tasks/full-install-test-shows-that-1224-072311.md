# Full install test shows that a long step is still alive

Owner: claude_agy
Conversation: auto-202612240023
Lease-until: 2026-12-24 08:08 +0700
Status: doing
Queue: auto
Priority: urgent
Queue-reason: explicit queue
Kind: project
Tier: normal
Topic: Install test
Updated: 2026-12-24 07:23 +0700
Branch: claude/full-install-test-shows-that-1224-072311
Last commit: -
Plan: -

## Goal
A full install test (tools/deploy_qc.py, tools/deploy_vm/) prints "1/8 install ..." and then nothing for 30 minutes or more, so nobody can tell a slow download from a stopped test.
While a step runs, print one plain line about every 5 minutes: the step, how long it has run, and how much the test PC's disk file on the host has grown since the last line. The line is information only: it must never stop, reset or slow the step, and it must not open a guest session.
Limits: change only tools/deploy_vm/, tools/deploy_qc.py if needed, and the existing check for them in qc/checks/. Test with a fake clock and a fake disk file. NEVER start, stop or touch a real virtual machine: a real test is running on this PC now.
Done when: the check proves the line appears on time, stays quiet for a short step, and a missing disk file does not break the step.

## Requirements and decisions
- 2026-12-24 (user, from the app): the goal above.

## Next
1. Write the plan.
