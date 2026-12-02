# ai-rules-gen-1202 — ONE shared source for the rules every AI follows

Owner: gemini
Updated: 2026-12-02 14:44 +0700
Status: doing
Lease-until: 2026-12-02 15:29 +0700
Conversation: 1e2102be-7da2-4f84-8f14-44e696a6d554

User order (2026-12-02, 'every rule'): ALL project rules must apply to Codex and Gemini, not only token saving. Today CLAUDE.md (~159 lines), AGENTS.md (~161) and GEMINI.md (~66) drift apart. Build ONE shared source (docs/ai_rules/*.md parts, one topic per file) and a generator tools/build_ai_rules.py that writes CLAUDE.md, AGENTS.md, GEMINI.md and tools/ai_brief.txt; vendor-specific lines in small per-vendor parts (model ids, CLI flags, dispatch: tools/codex_dispatch.py, tools/gemini_dispatch.py, handoff/memory/codex-dispatch-visible.md). Include EVERY rule currently in the three files and in HANDOFF.md/CLAUDE.md that applies to all AIs: friend repo limits + APOE/Kittifirst untouched, public-repo hygiene, changelog, Help in 4 languages (Rule 11), QC/sabotage/auto-merge, perf/quality/real-time, Chrome 93+ floor, designer-first UI (docs/web_style.md), OOP/config-driven/no hardcoded lists, handoff + leases + board (PR #309: handoff.py check/claim/renew/release/board), token rules, hardware-lab rules, plus pointers to handoff/memory/*.md. Keep CLAUDE.md SHORT (it is sent on every turn; today's 'Start here' pointer style) - do not grow it; move detail into docs/ai_rules parts that the other files and the brief point to. Rule-file edits are allowed here: the user ordered it. Do not lose any existing rule: diff old vs new and list every rule's new home in the task file. QC: extend check_read_rules (or add check_ai_rules) so the generated files must equal the generator output; prove with tools/sabotage.py; also check_handoff_first limits (HANDOFF.md under 150 lines excluding the board; entry files have the per-file handoff pointer in their first lines) must stay green. Keep generated files LF/CRLF as they are today (check). Report a short summary in ## Result.

## Doing now
(not started)
## Done
## Next
## Last commit
## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
## Result
