---
date: 2026-12-22
kind: fixed
prs: -
area: installer
title: Deploy test pre-install freeze logging and one-time reset recovery
---
Problem: VM deploy Runs 11 and 12 froze under VirtualBox 7.2 NEM during pre-install UAC elevation (`take_rights()`), where `_unfreeze()` pause/resume logged nothing, `take_rights()` masked the last guest-session error behind `asked`, and no `controlvm reset` fallback existed when an early freeze survived pause/resume.
Method: Log `_unfreeze()` pause/resume events, unify guest-session freeze detection (`SESSION_STUCK`), surface `last_err` in `take_rights()`, and reset the VM once before install while re-copying `C:\qc\{guest.ps1,settings.json}` when a pre-install freeze survives pause/resume.
Numbers: `check_deploy_qc` 37/37 pass + 3/3 `tools/sabotage.py` catches; quick VM probe `mice-deploy-1222-003922` passed in 11 min with 0 freezes (`docs/experiments/experiment-records.md`).
By: 2026-12-22 02:10 gemini - Deploy test pre-install freeze logging and one-time reset recovery
