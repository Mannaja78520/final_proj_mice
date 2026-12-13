## Safety, pulling latest, and rule packs

- Protected data (user 2026-12-11, all AIs and scripts): experiment records/results, RL data/checkpoints, per-machine benchmarks and thesis data are never deleted, cut down or overwritten (only MOVE to D:/E: with checksums). Thesis files and models stay out of the public repo.
- Work only in your worktree (`<root>` = `E:\final_proj\mice\mice_system`) and your own temp folders. Never edit anything else under `E:\final_proj\mice`.
- Always pull latest first (user 2026-12-12, all AIs): before editing any app or repo (MICE, split apps, Prasan, and friend repos), run `git pull --ff-only` or branch from fetched `origin/main` so you never edit stale code.
- Rule files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt`, `docs/ai_rules/*`) change only when the user orders it (`handoff/memory/rule-files-need-user-order.md`). Edit `docs/ai_rules/` parts and run `python tools/build_ai_rules.py`.
- Friend repos, secrets/public-repo hygiene, URDF/SolidWorks, and provider/language rules: read `docs/ai_rules/packs/friend_and_public.md` when working in those areas.
