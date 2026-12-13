# Health cache: write the disk copy before the refresh counts as done

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 08:24 +0000
Branch: claude/device-cache-disk-race
Last commit: -
Plan: -

## Goal
User 2026-12-13 (project chat): PR #443 Full QC fails on Linux shard 3 with 2 `check_health_fast` tests around the disk copy after a new process starts; find the cause and fix it. Kept as its own PR because PR #443 is records only (one PR = one narrow change).

## Requirements and decisions
- 2026-12-13 (user): find the cause of the shard 3 failure and fix it.
- 2026-12-13 (Claude, per rules): fix lands in this separate PR, not in the records PR #443; merging stays with the user (merge or auto-merge not asked).

## Doing now
Nothing running. Draft PR open; waiting for GitHub CI and the user's review.

## File status
Baseline: 11d61cc (origin/main).

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/resource_hardware.py` | `DeviceCache._refresh`: clear `_busy` after the disk write (finally), temp file + `os.replace` | done | repro 0 of 300 (was 63 of 200); `check_health_fast` 5 of 5 pass | this checkpoint |
| `qc/checks/check_health_fast.py` | 40-round race check | done | fails 3 of 3 on old code, passes on fix | this checkpoint |
| `docs/experiments/experiment-records.md` | repro numbers | done | manual | this checkpoint |
| `docs/changelog/entries/2026-12-13-device-cache-disk-race.md` | change-log entry | done | `changelog.py check` ok | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt page | done | `changelog.py build` | this checkpoint |
| `handoff/tasks/device-cache-race-1213.md` | this task file | done | manual | this checkpoint |

## Facts found
- `main_python/resource_hardware.py:67-76` (before): `_refresh` set `_busy=False` inside the lock, then wrote the disk copy outside it. `check_health_fast.py:47-61` waits for `_busy` false and opens a new `DeviceCache` on the same file at once, so on a busy runner it found no file ([]) and started a second read (2 reads).
- Same code on main `11d61cc` (PR #464 did not change it); failures elsewhere are this race, not PR content.

## Done
- 2026-12-13: fix + regression check; checks listed in `docs/systems/hub-resources.md` run on the Linux cloud clone (see PR).

## Next
1. User reviews the draft PR; after it merges, merge main into PR #443 so its Full QC runs on the fix.

## Blocked
- nothing (merge is the user's call).
