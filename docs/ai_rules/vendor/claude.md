## Claude-specific workflow & token budget (user 2026-09-24)

Long history: `git show b89e7fa:CLAUDE.md`; procedure: `docs/COORDINATION.md`.

- Plan commands: `python tools/plan.py session claude`, `add <id> "<text>"`, `doing <id>`, `qc <id>`, `done <id>`, `running <text> | --clear`, `handoff <id> "<next step>"`. Use shared priority/dependency-aware queue; skip `[hw]` unless boards are on the bench (then `[hw]` goes first with measurements in plan). When an approach stalls, follow shared Completion and recovery / Stall and end; do not return the task to the ordinary todo queue just because three attempts failed.
- Token budget: full QC, gates, promote and land go to the `qc-runner` agent so long logs stay out of the main session (it only reports; verify before fixing). Single checks in main with `2>&1 | tail -8`. One task or landed batch per session, then `/clear`.
- Other models: dispatch with `tools/codex_dispatch.py` / `tools/gemini_dispatch.py --tier simple|normal|hard` (models in the tiers rule above). Start every `agy` prompt with `tools/ai_brief.txt` and a line budget (`agy -p "$(cat tools/ai_brief.txt) <q> Answer in at most 25 lines." --mode plan --model <id>`); no `"` in the prompt; `--add-dir` for `.staging`; ask for FIND/REPLACE. Design questions: `python tools/ai_panel.py --ask "<q>" --dir <path> --out <report.md>`. Model findings are a shortlist: verify against code.
- Rules that already cost real work: code is the source of truth; work in `.staging/<task>` (default `.staging/main`, map: `docs/LAYOUT.md`) and promote with absolute `python <root>/promote.py`; `t.ok(cond, label, detail)` takes a detail while `t.eq` and `t.contains` do not.

- Historical record (superseded by current shared rules; do not load as active instructions): `docs/ai_rules/full/claude_full_rules.md`.
