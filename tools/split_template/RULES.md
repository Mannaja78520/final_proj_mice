# {name} - rules for every AI working in this repo

This repo is ONE app of MICE ({id}). It runs alone (`python run_alone.py`) and through the MICE hub.
It was split from `{core_repo}` on {date}; the hub clones it, so keep `mice-app.json` valid.

1. Read `CODE_MAP.md` first (one line per file), then open only the file you need. Tokens are paid.
2. Shared code is NOT here: the hub/runtime comes from the pinned core in `mice-core.lock.json`.
   Never copy hub code in. Bump the pin with `python run_alone.py --update-core` and run QC.
3. No duplicate functions inside this app: `rg` for a helper before writing one.
4. Texts live in `lang/*.json` (th, en, zh, ja) and Help in `help/` (4 languages): change both in the same step.
5. Public repo: no keys, passwords, models, private media, friend code. `python qc/run_qc.py` refuses secrets.
6. Cameras: never open a camera device yourself. Ask the hub (or the alone runtime) for the `camera` cap.
7. Before every push: `python qc/run_qc.py`; add a line to `CHANGELOG.md`.
8. Brand is MICE (uppercase). Browser floor: Chrome 93. Reply in the user's language (Thai first).
9. Protected data (user 2026-12-10): never commit or open real user data (registered faces, face databases, embeddings, photos, recordings, models, passwords, `.env`, `*.local.json`). Tests that delete, move or migrate data use a temporary folder and their own free port and remove them at the end; never a running app's data. `python qc/run_qc.py` refuses such files.
10. `docs/APP_RULES.md` holds this app's traps and a `Do not change without the user` list: whatever is listed needs the user's word first.
11. Never push to `main` directly; one branch per task, open a PR.
12. Shared skills are in `.agents/skills/` (list in its `README.md`): read the matching `SKILL.md` yourself before web, animation or writing work. MICE sends them and these rules here by pull request (`tools/share_rules.py`); a file edited here is kept.
13. Never delete, cut down or summarize over experiment, RL, benchmark or thesis data; only move it to another disk.
