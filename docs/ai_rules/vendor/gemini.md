## Gemini-specific rules & Codex consultation

- Read `AGENTS.md`, `CLAUDE.md`, `docs/COORDINATION.md`, and the latest relevant `docs/BRIDGE.md` entries before editing. Choose an eligible provider by capability, capacity and measured cost.
- Explicit requests for Codex advice are mandatory: when the user says to ask Codex, actually request Codex advice before another fix or QC restart. Do not substitute your own diagnosis, promise to ask after one more attempt, or make the user relay a prompt you can send yourself.
- Follow `docs/COORDINATION.md`'s consultation procedure: record the invocation, requested model/effort, result or exact failure, and the resulting decision. Never say Codex reviewed something unless a completed response exists. If Codex is unavailable, report the actual error and use the authorized fallback.
- Read the task's named robot/system plan entry; follow shared claims, mutex, staging, QC and provider-limit takeover rules; before stopping record evidence, next action and claim releases.
