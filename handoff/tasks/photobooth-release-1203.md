# Release Photobooth factory login

Owner: codex:photobooth-release-1203
Status: doing
Branch: codex/photobooth-release-1203
Last commit: this checkpoint

## Goal
Release verified Photobooth tag with factory login and update Mice installer.

## Doing now
Investigate Playwright editor scrolling failure in isolated Photobooth checkout. Do not tag until full verify passes.

## File status
Baseline: acb94d3047dead077fa10487b8c19c1fd06051b7. promt.md was already modified and is not ours.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-release-1203.md | Track release | doing | see .local/verify.log | this checkpoint |
| config/install.json | Update release tag | pending | not run | uncommitted |
| Photobooth backend/src/photobooth/modules/auth/domain.py | Fix lint for factory login | committed to Photobooth branch | ruff passed | c9ea89e |
| Photobooth scripts/guards/check_staged.py | Exact exception for factory login and packaged WebP help images | committed to Photobooth branch | 858 pytest passed | 463f2d6 |
| Photobooth scripts/tests/test_check_staged.py | Test exceptions | committed to Photobooth branch | 858 pytest passed | 463f2d6 |
| Photobooth backend/src/photobooth/cli.py | Export OpenAPI with LF | committed to Photobooth branch | OpenAPI check passed | 3a8b062 |

## Facts found
- Photobooth branch codex/factory-login-release-1203 at 3a8b062 was pushed; isolated checkout .local/photobooth-release/Dummy/app.
- 2026-12-03 full verify with PYTHONUTF8=1: 858 backend passed, database proof, OpenAPI, frontend lint/typecheck/Vitest/build passed; Chromium E2E 78 passed, 1 failed, 4 not run. Log .local/verify.log. Failure e2e/specs/booth.spec.ts:427 expected window.scrollY 0, got 49.
- Initial full verify at e044d0e failed lint E501/S105; subsequent verify 855 passed and 1 failed because guard rejected factory credential and help images. Next verify 858 passed but OpenAPI byte comparison failed due to Windows CRLF.
- install-main.ps1 requires annotated tag recording exact approved commit, manual test, and SHA256 of actual full passing verify record. No tag created.

## Done
- Prepared isolated checkout, installed dependencies, corrected above gate defects and pushed Photobooth branch.

## Next
1. Diagnose and fix or establish cause of Playwright editor scroll failure. Rerun full Photobooth verify with PYTHONUTF8=1 and get commit-bound record.
2. Create and push annotated milestone release tag with real verification evidence, then update config/install.json, docs, and appropriate QC; publish after applicable QC.

## Blocked
- Full Photobooth gate is not green; tag and Mice installer remain unchanged.
