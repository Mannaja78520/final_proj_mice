# MICE AI rules — the ONE shared rule file (Claude, Codex, Gemini)

This file holds every rule that all AIs share. `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` are auto-loaded by their tool and carry the same shared text plus a few lines for that one AI; they are generated from the same parts (`docs/ai_rules/`, `python tools/build_ai_rules.py`). Never hand-edit them.

Shared memory is NOT live-linked between AIs. It is shared through files in git: this file, `HANDOFF.md` (+ `handoff/tasks/`) and `python tools/memory.py list` (`handoff/memory/`). Each AI keeps its own private memory too, so write every fact the others need with `tools/memory.py add`. A fact with private data (address, device id, personal path) goes to `tools/memory.py add --pc`, which stays on this PC; `list` shows those and Claude's own notes too.
