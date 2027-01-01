# 0002. Any account or PC continues from the project folder

**Status:** Accepted on 2027-01-01.

## Context

The user switches Claude accounts and may move to another PC, and expects the work to go
on with no setup. Tasks and rules were already in git. Claude's notes, what each chat was
asked and was waiting on, and scheduled task prompts lived only in one account or PC.

## Decision

- `tools/continuity.py` copies them into `.local/continuity/` of the main checkout.
- It reads local files only, calls no model, and never deletes a copied note.
- It runs by itself: Claude session start and end, and `tools/memory.py list`.
- The copy is never committed: this repo is public and it holds the user's own words.
- No second task system: tasks stay in `handoff/tasks/` and `tools/handoff.py`.

## Consequences

- Same PC, other account: open the folder and continue.
- Other PC: copy the whole project folder. A `git clone` carries code and tasks only.
- Not carried: chat history, cloud-only chats, connectors, sign-ins, permissions and
  scheduled task timers. Those are set up again on the new account when asked.
- The page is built from Claude's transcript files. If their format changes, it gets
  thin: `qc/checks/check_continuity.py` tests our reading, not Claude's format.
