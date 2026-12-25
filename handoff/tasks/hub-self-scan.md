# Stop the Hub scanning itself for boards

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:project-thread-biqtue
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 09:43 +0000
Branch: claude/project-thread-biqtue
Last commit: 987028e8
Plan: -

## Goal
User 2026-12-25: log repeats `[web] "GET /api/status HTTP/1.1" 404` many times, "why so often?"

## Requirements and decisions
- 2026-12-25 (project thread): explain in Thai and fix. Gacha notes in the same message belong to another thread.

## Doing now
One-line fix in main.py (MODULES skip_self=True), test, changelog, PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7e7ca12f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | QC --changed 891 pass | 987028e8 |
| `docs/changelog/entries/2026-12-25-hub-self-scan.md` | - | added | QC --changed 891 pass | 987028e8 |
| `main_python/main.py` | skip own IPs | modified | QC --changed 891 pass | 987028e8 |
| `qc/checks/check_scan_sticky.py` | - | modified | QC --changed 891 pass | 987028e8 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Read on the laptop 2026-12-25 (netstat + one request): MiceHub.exe sweeps its own 4 IPs; port 80 answers 302 to 8642; 8642 has no /api/status. /api/cameras 200 comes from faces and the Hub page and is normal.

## Done
- Fix and test written; PR #721. quick-qc first failed only because the PR body lacked a 'Not run:' line; added.

## Next
1. After merge: rebuild MiceHub.exe on the laptop and watch the log.

## Blocked
- nothing

