# overlap-pc-1203: overlap PR cleanup (2026-12-03)

## Doing now
Done. Nothing in flight.

## Done
- land9 ended: #342 merged. #333 #337 did not merge cleanly onto main; #335 failed QC (main was red on tools/face_ov_autotest.py owner); #334 held behind #342.
- Merged origin/main into #333 #334 #335 #337 #353 #346 in temp worktrees, regenerated CHANGELOG + docs/systems, pushed, label `batch-ready` (batch-failed removed on 333/334/335/337).
- #353: installer and app-faces both claimed tools/face_ov_autotest.py; removed it from installer (app-faces owns it).
- #352 was merged by the auto path while I worked (my later push re-created branch codex/photobooth-tag-010 on origin; safe to delete).
- #341 and #295 left as drafts.

## Facts found
- Branch pairs (git cherry vs origin/main, `+` = unmerged commits):
  - ai-model-tiers-hydrogen-1202: 0 unmerged (merged); ai-model-tiers-1202: 3 unmerged
  - hires-crop-pr: 0 unmerged (merged); hires-crop-1202: 8 unmerged
  - ai-rules-gen-1202: 0 unmerged (merged); ai-rules-single-source: 2 unmerged
- origin/feat/installer-photobooth and origin/photobooth-default-login: all commits already in main. origin/codex/photobooth-release-1203: 8+ commits NOT in main (not checked against #353 content).
- Local-only branches (last commit subject):
  - codex/cheer-rig-1026 (2026-10-26): Complete private cheer rig artifacts and verification handoff
  - codex/voice-speed-multilang (2026-10-21): Report a reused face watcher as running after a missed health poll
  - pc-merge-1121 (2026-11-21): handoff: add the Branch field the new template requires to the Come task files
  - pcspeed (2026-11-21): Record speed and reconnect sweep
  - pr316 (2026-12-02): Remove loose .local_plan.md and record final QC results
  - pr319 (2026-12-02): staged-pipeline-1202: PC bench results (16 cams @ 320, 8 @ 640), NPU bs=1, records, changelog
  - pr320 (2026-12-02): ai-rules-gen-1202: record QC results and mark done
  - pr338 (2026-12-02): health-fast-1202: task done
  - pr339 (2026-12-03): Nudge: refresh the PR head ref
  - backup-20261024-complete-upgrade, backup-20261024-help-infographics, backup-20261024-pre-decouple, backup-20261024-tv-remote-oop, backup-main-pre-squash-1121
- `git worktree prune --dry-run`: nothing prunable. 23 stashes kept. Nothing deleted.

## Next
Run `python tools/batch_land.py --apply` once for the batch-ready PRs (333 334 335 337 353 346); #346 last.
