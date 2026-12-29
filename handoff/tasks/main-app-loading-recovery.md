# Recover Main app launches and share animated loading UI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20261229205525
Lease-until: 2026-12-29 21:40 +0700
Status: doing
Waiting-for:
After:
Updated: 2026-12-29 20:55 +0700
Branch: claude/main-app-loading-recovery
Last commit: -
Plan: main-app-loading-recovery

## Goal
Keep Main usable during app launch, fix the verified cause of blank screens, and reuse a friendly animated loading state in related apps.

## Requirements and decisions
- User chat, 2026-12-28: begin only after Photobooth APOE warning is delivered. Keep Main visible until the target app is ready. A repeated click must reuse the in-flight attempt and its elapsed time.
- Respond immediately with the app or operation name and a small looping animation. Use true progress when measurable. Support reduced motion and accessible status updates.
- On prolonged wait or failure, show Try again and Back to Main. A deliberate retry starts a new attempt. Cancel or ignore stale results after leaving or retrying.
- Share the loading UI with Main waits and relevant related apps. Identify compatible existing entry points and shared assets before selecting consumers. Keep readiness and retry behavior under the owning operation.

## Doing now
1. 2026-12-29: verified Photobooth APOE delivery via Kittifirst/Photobooth-APOE#34, merged to main at 72a127eded3b9a7c53ecd0231311011f1adfa4b4. The cross-repo After gate has been cleared so AI Watch can dispatch this task.
2. Once eligible, fetch main and trace click, launch response, readiness, navigation, and first render. Compare successful and blank launches, capture timings and browser/server errors, and verify the cause before changing behavior. Check overlap with app-switcher-1223 without taking its branch.
3. Plan file ownership from the subsystem map and existing shared UI. Review readiness and recovery semantics before implementation. Keep rollout scoped to relevant shared consumers and split independent changes only where that reduces risk.
4. Verify slow, failed, successful, repeated-click, retry, stale-response, and return-to-Main cases. Verify related consumers, mobile/desktop, keyboard and reduced motion. Use fake camera if applicable. Complete four-language UI and Help, changelog, changed QC, independent review, and merged delivery.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/main-app-loading-recovery.md | Task requirements and dispatch dependency | recorded | live board | uncommitted |
| docs/system_integral.html | Local plan row | recorded | plan tool | uncommitted |
| docs/system_integral_state.js | Generated plan row | recorded | plan tool | uncommitted |

## Next
After verified delivery of photobooth-apoe-start-attention, reproduce the Main blank-screen symptom and identify the first failing step in the launch and render path.

## Blocked
ETA unknown until a managed worker is available and reproduces the issue.
