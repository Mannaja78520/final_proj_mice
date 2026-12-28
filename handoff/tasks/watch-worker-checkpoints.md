# Track AI worker activity and resume from compact checkpoints

Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Updated: 2026-12-28 13:37 +0700
Queue: auto
Conversation: auto-20261228133742
Lease-until: 2026-12-28 14:22 +0700
Status: doing
Waiting-for:
Branch: claude/watch-worker-checkpoints
Plan: AI-WORKER-CHECKPOINT
Kind: project
Tier: architect

## Goal
Make AI Watch show what Gemini, Codex and Claude workers are doing and prevent retries from spending tokens on the same investigation. Prove the token savings before delivery.

## Requirements and decisions
- User chat 2026-12-28: detect what Gemini is doing, resume from checkpoints after stalls without rereading files repeatedly, cover Codex and Claude too, and measure actual token savings.
- Scope is this failure mode only. Coordinate overlapping files with stall-cases and PR 744, keep other live workers and provider switches unchanged, and use fresh origin/main and one task worktree.
- Report safe telemetry only: observable activity type, elapsed time and counts. Never persist private reasoning, prompts, tool arguments or secrets in telemetry or public records. Keep activity, progress and quota separate. Read-only loops must still stop; meaningful long-running tests must not be killed just for quiet output.
- Treat shared task evidence and the verified branch/checkpoint SHA as authoritative, including when provider changes. Profile current provider resume behavior before choosing native same-session resume versus a fresh bounded prompt. Make retries consume previous findings and require a different next action. Do not introduce an unbounded resume loop.

## Doing now
Trace real CLI event schemas and handoff state through tools/gemini_dispatch.py, tools/limitwatch/completion.py and tools/limitwatch/lease_dispatch.py. Locate existing Codex and Claude collectors and dispatch contracts, then pin actual owned paths and ask an independent advisor to challenge routing, privacy, and progress classification before code. Use one coherent PR if provider adapters share a contract. Preserve existing pending/retry/review gating.
Reproduce the incident with sanitized event fixtures and verify old versus new behavior. Measure measured input/output/cache per provider for identical small work and fixed retry trigger. Budget one paired trial per provider with a small prompt and hard ceiling; stop on quota limits or inconclusive evidence instead of burning real work quota. Report replay savings separately from measured live tokens. Add targeted regression checks, experiment record, changelog, changed QC and independent review. Follow PR to merge and verify active AI Watch uses the delivered behavior.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/watch-worker-checkpoints.md | Requirements and test plan | pending | not run | uncommitted |
| tools/gemini_dispatch.py | Surface safe activity events | pending investigation | not run | uncommitted |
| tools/limitwatch/completion.py | Observe activity and classify progress | pending investigation | not run | uncommitted |
| tools/limitwatch/lease_dispatch.py | Resume from validated evidence | pending investigation | not run | uncommitted |
| docs/experiments/experiment-records.md | Record matched baseline and result | pending | not run | uncommitted |

## Facts found
- FaceReg incident on 2026-12-28: three managed Gemini attempts used 804174 new input, 60823 output and 8776568 cache-read tokens, with 222 read_file calls across 90 unique file paths and no Gemini code commit. Based on summed local transcript counters, not billing.
- AgyStream forwards model answer deltas and terminal result, but suppresses other structured events. Watch progress used work signature and log size, so internal activity was invisible. Local agy transcript has step and usage metadata even when final usage is unreported.
- Gemini workers also repeated the same files across fresh retries. Example service.py 13 reads across three attempts; enroll.py and enroll.html six each. The third attempt had the Codex WIP checkpoint but still read broadly.
- Current board has stall-cases queued with explicit dependency on quota-early-reset. This task is narrowly scoped to telemetry and evidence reuse across three providers.

## Acceptance
Prove safe observable activity for three CLI formats, detection of repeated reads without treating them as progress, checkpoint preservation on quiet/stalled/limited workers, and evidence-led restart on both same and different providers. Demonstrate reduced repeated reads and actual measured tokens in a matched comparison, report each provider independently, verify QC, review, merge, and deployed watcher.

## Next
1. Compare launch and resume contracts for all three provider adapters, replay the FaceReg read-heavy/stall trace as metadata-only fixtures, and record the exact signal lost at each boundary.
2. Independently review the scoped approach, then implement and measure with matched low-budget inputs before running changed QC and review.
