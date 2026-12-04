# Use verified Photobooth release

Owner: codex:photobooth-tag-010
Updated: 2026-12-03 18:50 +0000
Status: doing
Branch: codex/photobooth-tag-010
Last commit: this checkpoint
Plan: none (PLAN.html is a hot file; this task file is the record)

## Goal
Use the Photobooth release that installs factory admin credentials.

## Doing now
Verify and deliver installer tag change without touching other worktrees.

## File status
Baseline: 97b0dc5a.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| config/install.json | Point at verified dummy-patch-010-factory-login | done | scoped QC pending | uncommitted |
| docs/friend/photobooth_tag_request_2026-12-03.md | Record release delivered | done | review pending | uncommitted |
| docs/changelog/entries/2026-12-03-photobooth-factory-tag.md | Release note | done | check_changelog pending | uncommitted |
| docs/CHANGELOG.md | Generated changelog | done | check_changelog pending | uncommitted |
| handoff/tasks/photobooth-tag-010.md | Track work | doing | not run | this checkpoint |

## Facts found
- Photobooth main and annotated tag dummy-patch-010-factory-login point to 43d405d42d37ec55ad46c863424b04137266d556.
- Photobooth full verify passed: 858 backend tests; Playwright passes, including previously failing preview; actual record in .local/photobooth-release/Dummy/data/verify/.
- Scoped QC queued behind batch_root_342 lock. Other worktree has concurrent unrelated config changes; do not overwrite.

## Done
- Corrected editor viewport, ran full verify, pushed main and annotated tag; updated installer.

## Next
1. Finish scoped QC, push PR; full QC batch and merge per project rules.

## Blocked
- QC queue.
