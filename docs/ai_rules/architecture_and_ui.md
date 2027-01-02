## Every screen is for a designer, not a programmer

Load ONLY the rule pack and `config/skills_packs.json` profile for your current task/department (never load all packs on every turn). In any checkout, read `.agents/skills/README.md` and the relevant `.agents/skills/<name>/SKILL.md` plus needed references. When a named skill or CLI is unavailable, report it and use the applicable repository rules and checks; never claim it was loaded:

- **UI, web, Help, Chrome 93+, design pass**: read `docs/ai_rules/packs/ui_design.md` + `web-ui` / `motion` profiles (`impeccable`, `frontend-design`, `animation-performance`, `fix-layout-shift`, `review-animations`, `agent-browser`). Making, changing or checking a web page: run the web skills listed in that pack every time, without being asked (user 2026-12-18).
- **QC, batch landing, model tiers, packaging, hardware-lab**: read `docs/ai_rules/packs/qc_and_merge.md`.
- **Friend repos, public hygiene, URDF/SolidWorks**: read `docs/ai_rules/packs/friend_and_public.md`.
- **RL, `nong-sim`, `rl-compare`, `vram-plan`, benchmarks**: read `docs/ai_rules/packs/rl_experiments.md` + `rl` profile.

**Decision records** (user 2027-01-01, all AIs): before you decide or change how apps, boards, settings or friends' programs fit together, read `docs/decisions/README.md` in the MICE repo (also from a split app) and the records that match, and follow them. To change a decision, ask the user, then add a new record.
