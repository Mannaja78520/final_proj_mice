# Latest results entry and Nong Studio motion+audio library
Owner: codex:results-1105-01a1891f
Status: done
Updated: 2026-12-11 17:28 +0700
Branch: isolated .staging/latest-results-1105; live bookkeeping only
Last commit: 45a02da0
Plan: A57-1

## Notes (header lines moved here by the 2026-12-11 sweep)
Old status: complete
Old Updated: 2026-11-05T04:27:39.176691+07:00
Old Last commit: this checkpoint

## Goal
User2026-11-05: expose latest/best results on a simple front page across tasks; open current6cheer outputs in Nong Studio WITH matching originalaudio and motion. Modify Studio as needed; no new RL training or autonomous robot motion. Stable results catalog/Home app; user steering Nov5: NO Desktop shortcut, single organized results/ folder inside mice_system; Studio library/project+audio load/playback/save with unsaved-work protection. Isolated staging latest-results-1105; preserve unrelated dirty source and other owners.

## Doing now
COMPLETE. Latest user scope delivered: one organized root/results entry; no Desktop shortcut or loose parent entry. Studio library imports editable motion+original song with preview clock/save/draft/recovery;6portablefiles verified. Source f7ad803 promoted, EXE rebuilt/installed with exact old backup; actual Hub Home/app+Studio current/stale:false and6bundleSHA/embeddedMP3 verified. Two actualUI screenshots viewed. No newtraining/NN/hardwaremotion. Normal Hub Home is supported; initial --open dynamicextension failed before starting, recorded, then normal launch succeeded. Only normal user Hub remains running; no QC/build worker; all own source/QC/browser/build leases released.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| AGENTS.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| tools/web_build.json | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| main_python/web/help/parts/studio.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| main_python/web/help.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| qc/checks/check_studio_library_audio.py | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/project_library.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/project_audio_digest.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/sequence_audio.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/project_save_load.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/timeline.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/main_loop.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/boot.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/sliders.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app_parts/checked_motion.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/html_parts/header.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/html_parts/timeline.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/html_parts/project_library.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/app.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/index.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/index.template.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/web/style.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/systems/agents.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/systems/app-voice.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/systems/hub-studio.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/systems/qc.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/systems/studio.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0117_latest-results-library-opens-editable-motion-and/app.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0117_latest-results-library-opens-editable-motion-and/index.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0117_latest-results-library-opens-editable-motion-and/patch.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0117_latest-results-library-opens-editable-motion-and/shared/mice.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0117_latest-results-library-opens-editable-motion-and/shared/themes.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0117_latest-results-library-opens-editable-motion-and/style.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0118_latest-results-motion-audio-recovery-verified/app.js | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0118_latest-results-motion-audio-recovery-verified/index.html | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0118_latest-results-motion-audio-recovery-verified/patch.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0118_latest-results-motion-audio-recovery-verified/shared/mice.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0118_latest-results-motion-audio-recovery-verified/shared/themes.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/patches/0118_latest-results-motion-audio-recovery-verified/style.css | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| .gitignore | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| README.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| config/layout.json | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/LAYOUT.md | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| docs/systems.json | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| promote.py | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| qc/run_qc.py | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| qc/checks/check_promote_pipeline.py | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| qc/checks/check_qc_receipt.py | Studio/results or generated/snapshot | promoted | finalfull9391/0; reviewR4+organization approved; exact SHA | f7ad803 tree |
| nong/main_python_set_nong/PATCHES.md | append snapshots0117/0118 | committed | original history preserved | 89ab070 |
| handoff/tasks/latest-results-studio-1105.md | scope/evidence | current | exact source paths reconciled | this checkpoint |

| dist/MiceHub.exe | rebuild current UI bundle | installed | guarded build success; actualstale:false; previous exactbackup | machine artifact |

| docs/BRIDGE.md | A57 progress/release; prior edits preserved | shared update | plan done; own leases released | uncommitted shared bookkeeping |
| docs/PLAN.html | A57 progress/release; prior edits preserved | shared update | plan done; own leases released | uncommitted shared bookkeeping |
| docs/plan_state.js | A57 progress/release; prior edits preserved | shared update | plan done; own leases released | uncommitted shared bookkeeping |

Patch snapshots0117/0118 are intentionally Git-ignored machine history; retained with exact SHA, not forced into Git. Source commit excludes these12files.

## Facts found
--open resolves shipped app ids only. Dynamic latest-results opens from Hub Home or /app/latest-results/; actual API confirms order0 and6items. Rebuilt EXE contains new Studio/Help and serves identical live assets here. Public results are machine-local, ignored/pruned from source copying/receipt; fresh stages keep empty dist/results. Original R4 motion/rig/song unchanged; pose/reference/group/beat limitations remain reported. Other-owner weights/friend-asks/shared docs preserved.

## Done
UI R4, organization and guarded-spec reviews APPROVED (same provider); focused136/0; mutations3UI+2data caught/restoredgreen; firstfull9383/0 (two parallel flakes green alone), finalfull9391/0 791.9s no flakes reported. Actual6x2width imports exact keys/clock/audio/zerohelpers; readonly rebuilt-EXE verification6bundles;2actualUIimages. Source f7ad803. OldEXE exactbackup and installedSHA6355c7e838125ba74574a103c37a104f179ad0e581792e1f20a70f7d50de59e0 private. Original assets/reports/checkpoints preserved. Own Desktop creation reversed; root/results move hashes identical.

## Evidence
.local/latest-results-1105/delivery_receipt.json; file_status.csv (source), delivered_files.csv (all selectedfiles), full_gate_final.log+receipt, promotion.log+promoted_source.json, integration_actual6.json, live_entry_verification.json, screenshots/receipt.json, final_review_r4.md, organization_review.md, build_spec_review.md, exe_installed.json. Failed first CLI launch and harness/path/CP1252 metadata setup failures retained; no failed call counted as approval. Shared PLAN/BRIDGE changes contain prior-owner edits and remain unswept into own code commit.

## Next
None in requested scope. Better separated-dancer sources are needed before any new motion/reference work; do not resume old RL trials or automation. Future PR merge may remove this completed handoff per repository policy.

## Blocked
None.

## Closed (task sweep 2026-12-11)
- Evidence on main: PR #147 (45a02da0).
- The file itself said complete; its work reached main with the PC merge.
