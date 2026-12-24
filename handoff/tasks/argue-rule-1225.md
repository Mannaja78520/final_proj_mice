# AIs look for problems themselves and object before doing

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 03:13 +0700
Branch: claude/close-done-1225
Last commit: bd62ca74
Plan: -

## Goal
Every AI looks for real problems before each new task and says them unasked; nothing found means start. It argues again while the problem is still real.

## Requirements and decisions
- 2026-12-25 02:20 (user, project chat): "ทุกงานถ้านี่บอกไม่ดีก็โต้ได้นะไม่มีโต้นี่ถือว่าทำได้แล้วนะ". For every task: argue when the request is not good; no argument means the user takes it as possible.
- Merge it into the existing rule, no second rule. Send it to the related repos too.

- 2026-12-25 02:42 (user): the wish is that AIs always argue; so far they did not do it by themselves. The rule must say: look for problems before every task and say them unasked; nothing found = start, no made-up objection. "Silence = can be done" is only the result, not the name.

- 2026-12-25 02:49 (user, newest, replaces the line above where they differ): "มันต้องเป็นไม่โต้ไม่ให้ทำ... โต้อย่างน้อย 1 ครั้งแล้วก็ทำได้เลย ... ถ้าฟังไม่ขึ้นก็โต้อีกจนกว่านี้จะบอกว่าทำไปเลยหรือจนกว่าข้อโต้จะฟังขึ้น". At least one real downside before each new task, then start; not convinced = argue again until the user says do it or agrees.
- 2026-12-25 02:50 (coordinator's reading): counts per new task from the user, not per small step; no objection = name the biggest risk or what is not tested; a step that cannot be undone waits for the answer.

- 2026-12-25 02:54 (user, FINAL, replaces the 02:49 "at least one" and the 02:50 reading): "ถ้าหามาโต้ไม่ได้จริงๆ คือดีอยู่แล้วก็ทำงานไปเลยดิก็โต้แต่เรื่องจริงที่นี่คิดไม่ถึงหรือกำกวงหรือผิดอะไรก็ว่าไปสิ". No forced objection. Say only real things: not thought of, unclear, wrong. Wait first only when the step cannot be undone and the user did not order it.

- 2026-12-25 03:08 (user): "มันไม่จำเป็นต้องเป็นค่ายอื่นหนิ ... ถ้าไม่มีก็จะเสก Opus หรือตัวโหดๆของตัวที่เหลือ ... แล้วใส่ skill หรือทำตัวให้ไม่รู้เรื่องหรือเป็นผู้เชี่ยวชารมาโต้". The review need not be by another vendor: none free = the strongest AI left, a fresh chat with no context, with a skill, as an expert who argues. When it passes, merge and send to every repo.

## Doing now
Plan (one PR):
1. Widen the existing "Disagree honestly" rule in `docs/ai_rules/start_here.md` and `docs/ai_rules/brief_style.md`; `python tools/build_ai_rules.py` writes `AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `tools/ai_brief.txt`.
2. The friend and Prasan rule files have no such rule: add one line to `tools/shared_rules/friend_rules.md` and `tools/shared_rules/prasan_AGENTS.md`, then `python tools/share_rules.py confirm` writes `tools/shared_rules/checked.txt`.
3. Same PR closes three finished task files (PR 689, 693, 695): `docs/archive/tasks_done.md`.
4. Change log. After the merge the sender opens the pull requests in the other repos.
5. The merge rule and AI Watch (`tools/limitwatch/review_gate.py`, `config/ai_agents.json`) get the review fallback of 03:08; `qc/checks/check_review_gate.py` tests it. A task with `Role: reviewer` (a separate path in `lease_dispatch.py`) still waits for another vendor: not changed here.

Risk: AIs say "nothing found" without looking. A text rule cannot prove that they looked.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e8ebf5b8

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `config/ai_agents.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/brief_style.md` | - | modified | not run | fa9fa417 |
| `docs/ai_rules/start_here.md` | - | modified | not run | uncommitted |
| `docs/archive/tasks_done.md` | - | modified | not run | 6c4427c2 |
| `docs/changelog/entries/2026-12-25-argue-rule.md` | - | added | not run | uncommitted |
| `docs/systems/ai-watch.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `handoff/tasks/board-login-1224.md` | - | deleted | not run | 6c4427c2 |
| `handoff/tasks/qc-holiday-theme-1225.md` | - | deleted | not run | 6c4427c2 |
| `handoff/tasks/queue-own-branch-1224.md` | - | deleted | not run | 6c4427c2 |
| `qc/checks/check_review_gate.py` | - | modified | not run | uncommitted |
| `tools/ai_brief.txt` | - | modified | not run | fa9fa417 |
| `tools/limitwatch/review_gate.py` | - | modified | not run | uncommitted |
| `tools/shared_rules/checked.txt` | - | modified | not run | uncommitted |
| `tools/shared_rules/friend_rules.md` | - | modified | not run | fa9fa417 |
| `tools/shared_rules/prasan_AGENTS.md` | - | modified | not run | fa9fa417 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Plan review
- Round 1, claude: APPROVE
  - I checked the plan's claims in the code and found nothing I am over 80% sure is wrong.
  - Rule merged, not added twice:** `docs/ai_rules/start_here.md:9` widens the existing "Disagree honestly" rule. All four generated files (`AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) carry the same line. `brief_style.md:52` and `tools/ai_brief.txt:52` match.
  - Split app repos need no extra edit:** `split_app.rule_file` (`tools/split_app.py:98`) puts `tools/split_template/RULES.md` first, then appends the MICE `CLAUDE.md`/`AGENTS.md`/`GEMINI.md`. So split repos get the wider rule anyway.
  - Friend and Prasan repos are covered:** `config/shared_rules.json:20,25` sends `friend_rules.md` and `prasan_AGENTS.md`, and both now have the rule (`friend_rules.md:20`, `prasan_AGENTS.md:16`). `prasan_CLAUDE.md` and `prasan_GEMINI.md` are short files of 1–3 lines.
  - `checked.txt` is right to change:** `rules_digest` (`tools/share_rules.py:391`) hashes `docs/ai_rules/*.md`, so editing those files requires running `confirm` again.
  - The three task closures look safe:** each one has a merged PR or a change-log entry (`2026-12-24-queue-own-branch.md` exists). The `queue-own-branch-1224` row in `tasks_done.md:135` also cites PR 693, copied from the holiday row. That is harmless.
  - Not done yet:** every Verification cell says "not run". `python qc/run_qc.py --changed --quiet` must pass before the push.
  - (a fresh chat of the writer's own AI: no other one was free)

## Diff review
- Gemini 02:24 on the first wording: APPROVE.
- Gemini 02:44 on the second wording: CHANGES. Say how big a doubt must be, do not stop small work, cover doubts found later. All three are in the text now.
- Gemini on the third wording: not possible, its week limit is used up until 2026-12-28 11:30. Codex is limited until 2026-12-27 04:54.
- Claude (a fresh chat) 02:52: CHANGES. Say when to wait and when to keep working, and name other AIs' work in the short brief. Both are in the text now.
- Claude (a fresh chat) on the last wording: APPROVE. The user then changed the rule, so all reviews above are of older wordings.
- Claude (a fresh chat) 02:55 on the user's final version: CHANGES. "Wait only when" clashed with the ask-first rules (user rules, safety guards, AI switches), and one unclear clause in the short brief. Both fixed.
- Claude (a fresh chat) 03:00 after the fix: APPROVE. No AI of another vendor has read the final version.
- Claude (a fresh chat, top tier, the new expert-who-argues role) 03:14 on the whole change with the review fallback: APPROVE. Its notes showed that the smaller Claude pool would have been picked first: `own_vendor_order` now puts the strongest first. A wrong PR list in the archive is fixed too.
