## Safety, friend repos, and public-repo hygiene

- Work only in your worktree (`<root>` = `E:\final_proj\mice\mice_system`) and your own temp folders. Never edit anything else under `E:\final_proj\mice`.
- Friend repos (`Face_Regonize`, `All-Jao-Games`, `Photobooth`): read, `git pull --ff-only`, run their start scripts only; never edit beyond what the task file explicitly allows. List their problems for the friend.
- Never touch `APOE` or `Kittifirst`. Never delete outside your own files; never delete `E:\final_proj\mice\_to_delete_2026-10-10` unless the user writes "ลบ". Leave PC git stashes and friend backup branches/stashes alone.
- Never edit URDF or SolidWorks originals; never change rig axes, senses, zero, home, or servo numbers (`handoff/memory/robot-lab-rules.md`).
- Public repo (`handoff/memory/public-repo-rules.md`): never commit API keys (`main_python/voice_keys.json` stays gitignored), real passwords, thesis files (dropped), model files, audio/video/private data, or friend's code. Factory defaults live in tracked `*.default.json`; customer values stay gitignored. `tools/memory.py check` refuses secrets and emails.
- Rule files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt`, `docs/ai_rules/*`) change only when the user orders it (`handoff/memory/rule-files-need-user-order.md`). Edit `docs/ai_rules/` parts and run `python tools/build_ai_rules.py` — never hand-edit generated rule files.
- No manual steps for the user: log in, rebuild, start the friend's backend yourself. Run `python tools/pc_assistant_ensure.py` on task start (`handoff/memory/pc-assistant-ensure.md`); after a PC restart the user's first message means "continue".
- No service fixed to one provider: hear/think/speak each choose cloud or local per situation; fallback only when the chosen one fails. Thai first, main language changeable per event.
