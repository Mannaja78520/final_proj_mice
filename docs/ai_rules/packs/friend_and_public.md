# Department rule pack: Friend repos, public hygiene, and robot originals

Read when editing friend repos, secrets/configs, or hardware/URDF/SolidWorks areas.

- Friend repos (`Face_Regonize`, `All-Jao-Games`, `Photobooth`, `APOE`, `Photobooth-APOE`; user 2026-12-04/10/12): fixes and docs may be pushed to their `main` (standing approval): back up first (a branch), test in the browser first, `git pull --ff-only`, add files by name (never `git add -A`), keep their own rules first, never commit secrets or open their `.env` files. Problems not fixed go on the friend list (`.md`).
- Never delete outside your own files; never delete `E:\final_proj\mice\_to_delete_2026-10-10` unless the user writes "ลบ". Leave PC git stashes and friend backup branches/stashes alone.
- Never edit URDF or SolidWorks originals; never change rig axes, senses, zero, home, or servo numbers (`handoff/memory/robot-lab-rules.md`).
- Public repo (`handoff/memory/public-repo-rules.md`): never commit API keys (`main_python/voice_keys.json` stays gitignored), real passwords, thesis files, model files, audio/video/private data, or friend's code. Factory defaults in `*.default.json`; customer values gitignored. `tools/memory.py check` refuses secrets and emails.
- No manual steps for the user: log in, rebuild, start the friend's backend yourself. Run `python tools/pc_assistant_ensure.py` on task start; after a PC restart the user's first message means "continue".
- No service fixed to one provider: hear/think/speak each choose cloud or local per situation; fallback only when the chosen one fails. Thai first, main language changeable per event.
