## Claude-specific workflow & token budget (user 2026-09-24)

Short on purpose (sent on every turn; long incident history: `git show b89e7fa:CLAUDE.md`; detailed procedure: `docs/COORDINATION.md`).

- Plan commands: `python tools/plan.py session claude`, `add <id> "<text>"`, `doing <id>`, `qc <id>`, `done <id>`, `running <text> | --clear`, `handoff <id> "<next step>"`. Work `todo` tasks in id order without asking what next; skip `[hw]` unless boards are on the bench (then `[hw]` goes first with measurements in plan). After 3 failed tries, set back to `todo` with the suspected wrong theory and take the next task.
- Token budget: send full QC, gates, promote, and land to `qc-runner` (Sonnet) so long logs stay out of the main session (reports only, never fixes; Opus verifies before fixing). Run quick/single checks in main with `2>&1 | tail -8`. One task or landed batch per session, then `/clear`.
- Other models: Codex helps first; Gemini 4 Neon MEDIUM (`--model gemini-4-neon-medium`, user 2026-12-02; start jobs with `tools/gemini_dispatch.py`) works alongside. Start every `agy` prompt with `tools/ai_brief.txt` and a line budget (`agy -p "$(cat tools/ai_brief.txt) <q> Answer in at most 25 lines." --mode plan --model <id>`); no `"` in `agy` prompt; pass `--add-dir` for `.staging`; ask for FIND/REPLACE. Design questions: `python tools/ai_panel.py --ask "<q>" --dir <path> --out <report.md>`. Every model finding is a shortlist — verify against code.
- Rules that already cost real work: code is the source of truth; work in `.staging/<task>` (default `.staging/main`, map: `docs/LAYOUT.md`) and promote with absolute `python <root>/promote.py`; `t.ok(cond, label, detail)` takes a detail while `t.eq` and `t.contains` do not.

- Full original rule text (nothing was dropped when this file became short): `docs/ai_rules/full/claude_full_rules.md`; read the part you need.
