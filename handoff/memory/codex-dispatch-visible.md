---
name: codex-dispatch-visible
description: Start Codex jobs with tools/codex_dispatch.py and Gemini jobs with tools/gemini_dispatch.py so they show up in each tool's own history under project mice
metadata:
  type: feedback
---

User wants every GPT Codex and Gemini job visible and resumable, not hidden headless runs.
**Codex:** `python tools/codex_dispatch.py --cwd <worktree> --log <logfile> "<prompt>"` (start detached). Model and effort come from `--tier` in config/ai_model_tiers.json (hard and architect start at high since 2026-12-23), `--approve-for-me` (approval requests go to Codex's automatic reviewer, workspace-write). The new thread row in ~/.codex/state_5.sqlite is flipped to source vscode, so the Codex app lists it under the project whose folder holds the cwd (project mice = the mice folder). Measured 2026-12-02: threads show model gpt-6.2-sol, effort medium, approval on-request + guardian reviewer. `--dangerously-bypass-approvals-and-sandbox` exists but was NOT made the default: Claude's own safety classifier refused to enable it without the user's direct permission rule; the user can add it themselves (edit the dispatcher or pass it).
**Gemini:** `python tools/gemini_dispatch.py --cwd <worktree> --log <logfile> "<prompt>"` runs `agy --project mice --add-dir <worktree> --model <tier model> --effort <tier effort> --output-format stream-json -p ...`; the log holds the plain answer and `<logfile>.usage.json` the model and tokens agy reported. Headless default mode edits files and runs commands (measured 2026-12-02: wrote a file, ran nvidia-smi); plan mode cannot run commands and `--mode auto` is not available for this account. The conversation is saved: `agy conversations list`, then `agy -r <id>` or `agy --continue` to resume it. Prompts may not contain a double quote.
Handoff flow is unchanged: each job keeps handoff/tasks/<task>.md current (Doing now / Done / Next / Last commit / File status), so saying 'continue' to any AI still resumes it. Why: user could not see or steer hidden exec jobs. Related: gpt-overflow-rule.
