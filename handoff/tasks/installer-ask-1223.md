# Installer waits forever at the virtual camera question

Status: doing
Branch: claude/installer-ask-1223
Owner: claude
Updated: 2026-12-24 00:29 +0700
Last commit: 15ec2fa6
Plan: 
Tier: normal

## Goal
An install that nobody watches must finish. The full test PC run of 2026-12-23 stood still for 40 minutes at a y/N question.

## Doing now
- `tools/installer/virtual_cam_driver.py`: no `input()`; the caller passes the question function.
- `tools/installer/system.py`: `Chooser.confirm`, yes or no with a time limit (`optionalAskSeconds`, 30 s); no answer is no.
- `tools/installer/steps.py`: a driver nobody agreed to is a warning, not a failed install, and is asked again next time.
- `config/install_text.json`: the warning in Thai and English.
- Test: `qc/checks/check_virtual_cam.py` (typed keys, no answer, nothing downloaded without a yes, no `input(` left).

## Requirements and decisions
- 2026-12-23 man: the full install test must run to the end by itself. The administrator consent stays: silence is never a yes.

## Next step
Merge, then the next full test PC run must pass step 6 without a key press.
