# Trial design skills on ai-status page, then theme builder + linked themes

Owner: claude
Conversation: <the chat to open: codex resume <id> / agy -r <id> / claude session id>
Lease-until: <renewed each step: python tools/handoff.py renew <name> --agent <you>; empty = free>
Status: <doing | done (done counts only when the Last commit is on origin)>
Updated: 2026-12-10 09:13 +0000
Branch: <branch, or main>
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
<the user's ask, in their words if possible>

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

## File status
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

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


## Plan notes (user 2026-12-10, paused until split-apps PR 388 lands)
Part 1 (done, this PR): frontend-design/Design/Playwright plugins NOT available in the session (only Canva); design pass done by hand on apps/ai-status, before/after shots in /tmp (desktop+phone, light+midnight), load within noise; rule added to docs/ai_rules/architecture_and_ui.md. Next: apply to other pages in later PRs.
Part 2 (own PR, after 388): theme builder + linked themes.
- Always `git pull --ff-only` every repo (ours + friends) before editing.
- Builder: admin picks colours/fonts in a simple screen, previews, saves a named theme (existing themes.css tokens; installable packs already exist: main_python/theme_packs.py, hub_api_themes.py, home/parts/themes.js).
- Two kinds: (a) default theme, (b) session/event theme that applies for one event session then reverts.
- Linking OPTIONAL per app: "follow hub theme" switch in each app's admin; ours default ON, friends (APOE, All-Jao) default OFF; each app's admin can still edit its own theme. Same mechanism as linked language (shared/web/mice-lang.js). Shared theme code lives in the shared package from 388.
- Language stays always linked.
- Evaluate: if linking is not good, drop it and keep per-app themes.
