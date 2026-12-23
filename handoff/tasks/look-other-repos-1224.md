# Look at a changed page in Prasan and the friends' apps too

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 04:50 +0700
Branch: claude/look-other-repos-1224
Last commit:
Plan: claude 2026-12-24
Tier: normal
Kind: rules

## Goal
Every AI looks at a page after changing it, in every repo we work in. Today only MICE asks for it.

## Requirements and decisions
- User 2026-12-23 23:50: every AI that changes a web page or an app must open it and look, it can work and still look odd to a customer.
- User 2026-12-04/10/12: a friend's own rules come first and nothing of ours is forced into a friend's repo.

## Plan
1. `tools/web_look.py --repo <folder>`: the same shoot, review, answer and status for another repo. The app must already run (`--base`). Without `--repo` nothing changes.
2. The record goes to `tests/web_look.json` only when that repo already keeps one (Prasan). For a friend's repo it stays in `.local` on this PC.
3. That record holds a digest of every screen file, so Prasan's own test can compare without git or MICE. A private address after `#` is not written down.
4. The MICE test password is not sent to another app.
5. `docs/ai_rules/packs/ui_design.md`: one line that says how, and that no picture with a real face, name or chat goes to another AI.
6. `check_web_look`: a throwaway repo proves 1 to 3. Then one real run on Prasan with made-up chats, and Prasan's own test in its own PR.

Risk: a friend's repo is not blocked by a machine, only by the rule. A block would need a hook in the friend's clone, which would also stop the friend's owner; not done.
Undo: remove the `--repo` option and the rule line.

## Facts found
- Prasan shows real chats of this PC. `tests/demo_app.py` (Prasan) starts it with a temporary home and three made-up chats.
