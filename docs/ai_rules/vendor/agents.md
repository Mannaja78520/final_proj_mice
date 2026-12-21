## Codex-specific rules & automatic model routing (user 2026-11-06)

- Read `CLAUDE.md` once per session for the full project workflow; use the current request to determine scope. Reusable communication skills live in `~/.codex/skills` or `~/.claude/skills` (`caveman`, `plain-speak`, `token-thrift`); preserve Caveman **full** mode.
- Provider-limit and resume: follow `docs/COORDINATION.md` (choose an eligible provider by capability, capacity and measured cost). Agent instruction and skill setup may be edited directly in this tree and verified without promoting unrelated source work.
- Automatic model routing (`config/ai_model_tiers.json`, user 2026-12-02; do not ask the user to pick a model per step; primary chat model unchanged):
  - Keep complex diagnosis, CAD/SolidWorks geometry, unfamiliar APIs, algorithm design, cross-system fixes, conflicting evidence, and safety decisions on `gpt-6.2-sol` (`--tier hard`, configured effort; high effort when justified, not every task).
  - Route simple/routine work (reading logs, status checks, docs, small edits, specified scoped QC checks, file/link/SHA verification) to `gpt-6-luna` (`--tier simple`, effort `low` for mechanical work or `medium` for explicit-criteria checks; if it fails or is unsure, go up to `--tier normal` = `gpt-6.1-terra`, user 2026-12-11).
  - Take small scoped tasks one task file at a time and run only scoped QC for touched checks; leave full QC for the single pre-merge pass.
  - Run tiny deterministic checks and blocking job waits with scripts directly — never spawn a worker just to wait, poll, or validate these rules.
  - If a routine worker meets a confirmed hard failure, either consult the hard advisor for a narrow decision or route the same task to Sol; do not keep a weaker worker guessing. If the hard approach fails, follow shared Completion and recovery / Stall and end and choose a different evidence-based method or authorized escalation. Never guess a safety waiver, weaken tests, or repeat failed experiments. All ownership, mutex, QC-driver, review, and safety rules still apply.
  - Delegate only a bounded batch that justifies worker startup: fresh context (`fork_turns="none"`), compact brief with task/evidence pointers and rules, reuse that worker for the batch, report failures, evidence paths and a summary.
  - The user’s existing task authorization governs in-scope steps; only new consequential scope needs a decision.
- Do not add review panels or paid model comparisons just to select skills.
- Read the newest `docs/BRIDGE.md` entries before editing. Shared claims and QC claims apply across all working copies; existing sessions reload these rules.
- The current request sets the scope: old unfinished tasks do not authorize unrelated work. Read the relevant `docs/PLAN.html` entries, not the whole STATE block.
- A thrift rule against re-reading yields to final-diff inspection, changed files, failed checks or new evidence; record why and the new proof. Required safety and final checks still apply.
- Before ending a work round update your task file: task ids, owner, branch and HEAD, done and evidence, next action, blockers; unfinished work also gets `python tools/plan.py handoff <id> "<next step>"`. Never a provider alone as owner; never transfer another active agent's task.
- Delivered work: keep editable files, audio/motion pairs, previews and reports reachable from `results/index.html`; `.nong.json` projects carry their source song; register a checked version with its status and limits (never judge best by filename or time); keep earlier versions and private media/models outside public Git; a `.local` or staging-only fix is not delivery.
- Continue authorized work through verification; report what changed, evidence and remaining limits.
- Apply shared escalation and independent review on any provider.
