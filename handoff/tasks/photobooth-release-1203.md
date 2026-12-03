# Release Photobooth factory login

Owner: codex:photobooth-release-1203
Status: doing
Branch: codex/photobooth-release-1203
Last commit: this checkpoint

## Goal
Release a verified Photobooth tag with factory login and update the Mice installer.

## Doing now
User authorizes making the tag work. In isolated .local checkout, fix Photobooth backend/src/photobooth/modules/auth/domain.py lint for intentional factory password, verify and publish the required new commit and tag. Then update installer in this branch.

## File status
Baseline: acb94d3047dead077fa10487b8c19c1fd06051b7; promt.md was already modified and is not ours.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-release-1203.md | Track release | doing | not run | this checkpoint |
| config/install.json | Update release tag | pending | not run | uncommitted |

## Facts found
- Photobooth e044d0e gate fails ruff E501 and S105 on intentional factory credential; isolated checkout at .local/photobooth-release/Dummy/app; log .local/verify.log.
- scripts/install-main.ps1 requires annotated milestone tag with approval, manual-test and SHA256 of a passing commit-bound verify record.

## Done
- Prepared isolated Photobooth checkout and installed dependencies; initial full gate failed.

## Next
1. Correct lint, commit and rerun full Photobooth gate.

## Blocked
- Nothing.
