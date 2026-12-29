# Photobooth APOE editable Start screen attention

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Late: missed 2026-12-28 20:15: APOE PR #34 is already merged on main (72a127e); only MICE task file PR remains (was left: Inspect Codex diff, fix 3 plan-review items, run pytest/vitest/browser check, update docs/Help, open & merge APOE PR)
ETA: 2026-12-29 17:15
Left: Mark task done, release lease, open & merge MICE task-record PR
ETA-why: APOE PR #34 is already merged on main (72a127e); only MICE task file PR remains
Queue-reason: resend
Priority: urgent
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20261229164952
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-29 16:52 +0700
Branch: claude/photobooth-apoe-start-attention
Last commit: b8c9cf7b
Plan: photobooth-apoe-start-attention

## Goal
Ship an editable small English research notice on the Photobooth APOE Start screen.

## Requirements and decisions
- User chat, 2026-12-28: implement Attention first. Put a small red notice in the upper right before Start. Admin can edit the words, change text color, resize, and drag the notice anywhere on the preview. Support different TV/display sizes and different events. Defer logo and other screens.
- Suggested editable default: "Research Data Notice" followed by "We collect data for research when you use this photo booth." Use simple text and preserve line breaks. This feature displays a notice only.
- Use per-event settings with a default layout and display-size overrides. Use an existing screen-size selector and preview where possible, and document how layouts match a guest display. Keep a keyboard-accessible way to set position and size.

## Doing now
1. Managed worker: implement in Kittifirst/Photobooth-APOE, using a new task branch/worktree from fetched origin/main. Preserve the dirty production checkout. Read the split repo rules/code map and matching UI skills. Confirm same-file ownership, then record exact files before modifying them. If the change meets the split repo review threshold, get another AI to challenge the plan before editing.
2. Reuse event profile settings and the shared StartScreen renderer. Trace admin editor, validation, saving, booth menu response, display-size selection, and live preview/guest rendering. Make older profiles and unmatched screen sizes pick a predictable default. Use bounded coordinates and wrap text in narrow layouts.
3. Check default, save/reload, profile isolation, two TV layouts, mobile/desktop, drag, resize, color and navigation in browser with fake camera and isolated data. Run split repo CI-equivalent checks, add native changelog and four-language Help, run applicable MICE QC for any MICE changes, open APOE PR and label auto-merge. Verify merged HEAD and record evidence in the managed task.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-apoe-start-attention.md | Managed task record + merged evidence | done | APOE PR #34 merged on `main` (`72a127e`) | this checkpoint |
| Kittifirst/Photobooth-APOE (34 files, PR #34) | Start screen notice backend, migration 0027, shared UI, 4K zoom parity, PUT preserve, Admin Test clearance, tests, CODE_MAP, CHANGELOG, 4-lang Help | done | GitHub `quick-qc` GREEN + squash-merged to `main`; local ruff, mypy, lint-imports (18/18), 299 unit + 9 notice integration tests, tsc, eslint, vitest, build, real-browser Chrome fake-camera E2E + 5 screenshots | `72a127e` (branch head `aebd5b8`) |

## Facts found
- Actual target is the Kittifirst/Photobooth-APOE repo. The main checkout has unrelated edits. Fetched origin/main was fabf51e. No open APOE PRs at discovery.
- frontend/src/shared/eventUi/StartScreen.tsx is shared between Admin preview and booth. frontend/src/features/booth/BoothStartPage.tsx reads start_screen from the participant menu. Existing Admin EventPreview supports portrait and landscape dimensions.
- MICE photobooth-apoe-guest-1203 concerns Hub integration and is separate.

## Next
Done. Merged in [Kittifirst/Photobooth-APOE#34](https://github.com/Kittifirst/Photobooth-APOE/pull/34) (`main` @ `72a127e`). Downstream task `main-app-loading-recovery` is now unblocked.

## Blocked
Nothing discovered at intake. ETA unknown until existing profile and CI paths are checked.

## Implementation checkpoint
- User authorized direct work on 2026-12-28 if managed capacity is unavailable. Codex claimed and pushed the coordinator lease. APOE worktree: `codex/start-attention`, baseline fabf51e.
- Persistence: event_profiles domain/repository/schemas, one additive Alembic migration, shared core notice model, booth domain/schemas/service and container, regenerated OpenAPI and frontend schema. Tests cover existing profile migration and cross-event/cross-screen persistence.
- UI: shared StartScreen component/CSS, EventPreview component/CSS and ProfileEditorPage, BoothStartPage and shared API types. Existing preview size controls drive optional per-size overrides. Normalize drag coordinates to travel space within canvas. Resize text with a slider, retain keyboard access through separate position controls. Live booth resolves its display size and shares the same fallback as preview. Use screen logical CSS pixels and document the match. No change to camera or tracking.
- Delivery: update CODE_MAP, CHANGELOG and help/{en,th,zh,ja}.html. Verify existing API/browser contracts, stable layout, drag and resize after reload, and merged GitHub result.

## Plan review
- Round 1, codex: CHANGES
  - Reviewed the pushed task and APOE baseline `fabf51e`. The local file reader was unavailable.
  - The preview lays out a 2160 px portrait preset at full logical width, while the live booth lays it out at about 600 px and zooms it. Share the sizing calculation and test that the same saved notice lands in the same place at 4K. [Preview](https://github.com/Kittifirst/Photobooth-APOE/blob/fabf51e/frontend/src/features/admin/components/EventPreview.tsx#L75-L110) · [Booth zoom](https://github.com/Kittifirst/Photobooth-APOE/blob/fabf51e/frontend/src/features/booth/boothZoom.ts#L8-L22)
  - Profile PUT replaces settings. Defaulting an omitted notice on update would erase saved text and layouts when an older client saves another field. Preserve the notice on omission and test that update. [Update route](https://github.com/Kittifirst/Photobooth-APOE/blob/fabf51e/backend/src/photobooth/modules/event_profiles/api.py#L93-L101) · [Repository](https://github.com/Kittifirst/Photobooth-APOE/blob/fabf51e/backend/src/photobooth/modules/event_profiles/repository.py#L417-L444)
  - Admin Test booth already overlays TEST and Exit test in the upper right. Include that caller and verify the default notice stays readable and Exit test stays usable. [Overlay CSS](https://github.com/Kittifirst/Photobooth-APOE/blob/fabf51e/frontend/src/features/admin/pages/BoothTestPage.module.css#L62-L72)
