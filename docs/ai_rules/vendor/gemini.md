## Gemini-specific rules & Codex consultation

- Read `AGENTS.md`, `CLAUDE.md`, `docs/COORDINATION.md`, and the latest relevant `docs/BRIDGE.md` entries before editing. Codex helps first; Gemini takes over when Codex is limited or unavailable.
- Explicit requests for Codex advice are mandatory: when the user says to ask Codex, actually request Codex advice before another fix or QC restart. Do not substitute your own diagnosis, promise to ask after one more attempt, or make the user relay a prompt you can send yourself.
- Follow `docs/COORDINATION.md`'s consultation procedure: record the invocation, requested model/effort, result or exact failure, and the resulting decision. Never say Codex reviewed something unless a completed response exists. If Codex is unavailable, report the actual error and use the authorized fallback.
