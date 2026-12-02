## Codex-specific rules & automatic model routing (user 2026-11-06)

- Read `CLAUDE.md` once per session for the full project workflow; use the current request to determine scope. Reusable communication skills live in `~/.codex/skills` or `~/.claude/skills` (`caveman`, `plain-speak`, `token-thrift`); preserve Caveman **full** mode.
- Provider-limit and resume: follow `docs/COORDINATION.md` (Codex helps first; fallback only when unavailable). Agent instruction and skill setup may be edited directly in this tree and verified without promoting unrelated source work.
- Automatic model routing (do not ask the user to pick a model per step; primary chat model unchanged):
  - Keep complex diagnosis, algorithm design, cross-system fixes, conflicting evidence, and safety decisions with GPT-6.1 Sol (work directly if primary is already Sol).
  - Delegate a bounded batch of clear checks, specified QC commands, file/link/SHA verification, or report extraction to one GPT-6 Luna worker (`fork_turns="none"`, compact brief, exact paths, stop rules; low effort for mechanical extraction, medium for explicit-criteria checks; reuse for the same batch).
  - Run tiny deterministic checks and blocking job waits with scripts directly — never spawn a worker just to wait, poll, or validate these rules.
  - Escalate an ambiguous failure to Sol once; never have Luna guess a safety waiver, weaken tests, or repeat experiments. All ownership, mutex, QC-driver, review, and safety rules still apply.
