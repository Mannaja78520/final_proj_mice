## Gemini-specific rules & Codex consultation

- Read `AGENTS.md`, `CLAUDE.md`, `docs/COORDINATION.md`, and the latest relevant `docs/BRIDGE.md` entries before editing. Codex helps first; Gemini takes over when Codex is limited or unavailable.
- Explicit requests for Codex advice are mandatory: when the user says to ask Codex, actually request Codex advice before another fix or QC restart. Do not substitute your own diagnosis, promise to ask after one more attempt, or make the user relay a prompt you can send yourself.
- Follow `docs/COORDINATION.md`'s consultation procedure: record the invocation, requested model/effort, result or exact failure, and the resulting decision. Never say Codex reviewed something unless a completed response exists. If Codex is unavailable, report the actual error and use the authorized fallback.
- Read the task's named robot/system plan entry; follow shared claims, mutex, staging, QC and provider-limit takeover rules; before stopping record evidence, next action and claim releases.
- Read the newest `docs/BRIDGE.md` entries before editing. Shared claims and QC claims apply across all working copies; existing sessions reload these rules.
- The current request sets the scope: old unfinished tasks do not authorize unrelated work. Read the relevant `docs/PLAN.html` entries, not the whole STATE block.
- A thrift rule against re-reading yields to final-diff inspection, changed files, failed checks or new evidence; record why and the new proof. Required safety and final checks still apply.
- Before ending a work round update your task file: task ids, owner, branch and HEAD, done and evidence, next action, blockers; unfinished work also gets `python tools/plan.py handoff <id> "<next step>"`. Never a provider alone as owner; never transfer another active agent's task.
- Delivered work: keep editable files, audio/motion pairs, previews and reports reachable from `results/index.html`; `.nong.json` projects carry their source song; register a checked version with its status and limits (never judge best by filename or time); keep earlier versions and private media/models outside public Git; a `.local` or staging-only fix is not delivery.
- Continue authorized work through verification; report what changed, evidence and remaining limits.
- Hard or stuck work goes to GPT Codex (`handoff/memory/gpt-overflow-rule.md`).
